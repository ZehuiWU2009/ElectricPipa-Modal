// Created by Zehui Wu (吴泽荟) on 2026/11/18.

import AVFoundation
import Combine
import Foundation

/// Ready-to-use player. All public control is main-actor isolated.
/// Synthesis happens during prepare(), off the audio thread; AVAudioPlayerNode handles playback/resampling.
@MainActor
public final class PipaPlayer: ObservableObject {
    private struct PreparedAudio: Sendable {
        let accepted: [StereoPCM]
        let candidates: [String: StereoPCM]
    }
    @Published public private(set) var isPrepared = false
    @Published public private(set) var isRunning = false
    private let engine = AVAudioEngine()
    private let model: PipaModel
    private var nodes: [AVAudioPlayerNode] = []
    private var buffers: [AVAudioPCMBuffer] = []
    private var candidateBuffers: [String: AVAudioPCMBuffer] = [:]
    private var frettedBuffers: [Int: AVAudioPCMBuffer] = [:]
    private var recordedFrettedBuffers: [String: AVAudioPCMBuffer] = [:]
    private var nextRecordedTake: [String: Int] = [:]
    public private(set) var recordedFrettedPositionsReady = false
    public private(set) var preparedMaxFret = 0
    private let experimentalDynamics: Bool
    private var nextVoice = 0
    private var preparation: Task<PreparedAudio, Error>?
    private var observers: [NSObjectProtocol] = []
    private var configuresSession = true

    /// Fixed polyphony and 1/voiceCount mixer gain leave headroom for simultaneous accepted open strings.
    /// Oldest voice is replaced on overflow. No limiter/AGC is inserted.
    public init(voiceCount: Int = 8, experimentalDynamics: Bool = false) throws {
        guard (1...32).contains(voiceCount) else { throw PipaError.invalidParameter("Voice count must be 1...32") }
        model = try PipaModel.load()
        self.experimentalDynamics = experimentalDynamics
        let format = AVAudioFormat(standardFormatWithSampleRate: 48000, channels: 2)!
        for _ in 0..<voiceCount {
            let node = AVAudioPlayerNode()
            engine.attach(node); engine.connect(node, to: engine.mainMixerNode, format: format)
            nodes.append(node)
        }
        engine.mainMixerNode.outputVolume = 1 / Float(voiceCount)
        observers.append(NotificationCenter.default.addObserver(forName: .AVAudioEngineConfigurationChange, object: engine, queue: .main) { [weak self] _ in
            Task { @MainActor [weak self] in self?.stop() }
        })
        #if os(iOS)
        observers.append(NotificationCenter.default.addObserver(forName: AVAudioSession.interruptionNotification, object: nil, queue: .main) { [weak self] notification in
            guard (notification.userInfo?[AVAudioSessionInterruptionTypeKey] as? UInt) == AVAudioSession.InterruptionType.began.rawValue else { return }
            Task { @MainActor [weak self] in self?.stop() }
        })
        #endif
    }

    deinit {
        for observer in observers { NotificationCenter.default.removeObserver(observer) }
        preparation?.cancel()
    }

    /// Prepare once before interaction (~15MB for 4 stereo ten-second buffers).
    /// Multiple callers share one background preparation task. No microphone permission is needed.
    public func prepare() async throws {
        if isPrepared { return }
        let task: Task<PreparedAudio, Error>
        if let existing = preparation { task = existing }
        else {
            let model = self.model
            let useCandidates = experimentalDynamics
            task = Task.detached(priority: .userInitiated) {
                let accepted = try PipaStringNumber.allCases.map { string in
                    try Task.checkCancellation()
                    return try model.render(string: string, seconds: 10)
                }
                var candidates: [String: StereoPCM] = [:]
                if useCandidates {
                    for (string, dynamics) in [(1, ["soft"]), (2, ["soft", "medium", "loud"]),
                                               (3, ["loud"]), (4, ["soft", "medium", "loud"])] {
                        for dynamic in dynamics {
                            try Task.checkCancellation()
                            let name = "s\(string)_\(dynamic)_v3_candidate"
                            guard let url = PipaModel.experimentalCandidateURL(named: name) else {
                                throw PipaError.invalidResource("Missing experimental sample \(name).wav")
                            }
                            let file = try AVAudioFile(forReading: url)
                            guard file.fileFormat.sampleRate == Double(PipaModel.sampleRate),
                                  file.fileFormat.channelCount == 2,
                                  file.processingFormat.commonFormat == .pcmFormatFloat32,
                                  !file.processingFormat.isInterleaved,
                                  file.length > 0, file.length <= Int64(UInt32.max),
                                  let pcm = AVAudioPCMBuffer(pcmFormat: file.processingFormat,
                                                             frameCapacity: AVAudioFrameCount(file.length)) else {
                                throw PipaError.invalidResource("Invalid experimental sample \(name).wav")
                            }
                            try file.read(into: pcm)
                            guard let channels = pcm.floatChannelData, pcm.frameLength > 0 else {
                                throw PipaError.invalidResource("Unreadable experimental sample \(name).wav")
                            }
                            let count = Int(pcm.frameLength)
                            candidates[name] = StereoPCM(left: Array(UnsafeBufferPointer(start: channels[0], count: count)),
                                                         right: Array(UnsafeBufferPointer(start: channels[1], count: count)))
                        }
                    }
                }
                return PreparedAudio(accepted: accepted, candidates: candidates)
            }
            preparation = task
        }
        do {
            let samples = try await task.value
            if !isPrepared {
                buffers = try samples.accepted.map { try $0.makeAudioBuffer(endFadeSeconds: 0.02) }
                candidateBuffers = try samples.candidates.mapValues { try $0.makeAudioBuffer(endFadeSeconds: 0.02) }
                isPrepared = true
            }
            preparation = nil
        } catch {
            preparation = nil
            throw error
        }
    }

    /// Pre-render semitone-shifted open-string models for frets 1...maxFret.
    /// These pitches are experimental: their attacks and decay have not been fitted to fretted recordings.
    public func prepareExperimentalFrets(maxFret: Int = 12, seconds: Double = 3) async throws {
        guard isPrepared else { throw PipaError.notPrepared }
        guard (1...12).contains(maxFret), seconds.isFinite, (0.5...10).contains(seconds) else {
            throw PipaError.invalidParameter("Experimental fret range must be 1...12 and duration 0.5...10 seconds")
        }
        guard maxFret > preparedMaxFret else { return }
        let model = self.model
        let firstUnprepared = preparedMaxFret + 1
        let rendered = try await Task.detached(priority: .userInitiated) { () throws -> [Int: StereoPCM] in
            var result: [Int: StereoPCM] = [:]
            for fret in firstUnprepared...maxFret {
                for string in PipaStringNumber.allCases {
                    try Task.checkCancellation()
                    let key = string.rawValue * 100 + fret
                    result[key] = try model.render(string: string, seconds: seconds,
                                                   experimentalSemitones: Double(fret))
                }
            }
            return result
        }.value
        try Task.checkCancellation()
        for (key, pcm) in rendered {
            frettedBuffers[key] = try pcm.makeAudioBuffer(endFadeSeconds: 0.02)
        }
        preparedMaxFret = maxFret
    }

    /// Load the 12 recorded low/mid/high positions, with two alternating takes each.
    /// These position labels do not identify exact fret numbers.
    public func prepareRecordedFrettedPositions() async throws {
        guard isPrepared else { throw PipaError.notPrepared }
        if recordedFrettedPositionsReady { return }
        let samples = try await Task.detached(priority: .userInitiated) { () throws -> [String: StereoPCM] in
            var result: [String: StereoPCM] = [:]
            for string in PipaStringNumber.allCases {
                for position in PipaFrettedPosition.allCases {
                    for take in [1, 3] {
                        try Task.checkCancellation()
                        let key = "s\(string.rawValue)_\(position.rawValue)_take\(take)"
                        guard let url = PipaModel.frettedSampleURL(string: string, position: position, take: take) else {
                            throw PipaError.invalidResource("Missing recorded position \(key)")
                        }
                        let file = try AVAudioFile(forReading: url)
                        guard file.fileFormat.sampleRate == Double(PipaModel.sampleRate),
                              file.fileFormat.channelCount == 2, file.length > 0,
                              file.length <= Int64(UInt32.max),
                              let pcm = AVAudioPCMBuffer(pcmFormat: file.processingFormat,
                                                         frameCapacity: AVAudioFrameCount(file.length)) else {
                            throw PipaError.invalidResource("Invalid recorded position \(key)")
                        }
                        try file.read(into: pcm)
                        guard let channels = pcm.floatChannelData, pcm.frameLength > 0 else {
                            throw PipaError.invalidResource("Unreadable recorded position \(key)")
                        }
                        let count = Int(pcm.frameLength)
                        result[key] = StereoPCM(left: Array(UnsafeBufferPointer(start: channels[0], count: count)),
                                                right: Array(UnsafeBufferPointer(start: channels[1], count: count)))
                    }
                }
            }
            return result
        }.value
        try Task.checkCancellation()
        recordedFrettedBuffers = try samples.mapValues { try $0.makeAudioBuffer() }
        recordedFrettedPositionsReady = true
    }

    /// Play a recorded position; take01/take03 alternate on repeated notes.
    public func pluck(_ string: PipaStringNumber, position: PipaFrettedPosition, velocity: Float = 1) throws {
        guard recordedFrettedPositionsReady else { throw PipaError.notPrepared }
        guard velocity.isFinite, (0...1).contains(velocity) else {
            throw PipaError.invalidParameter("Velocity must be 0...1")
        }
        if !engine.isRunning { try start(configureAudioSession: configuresSession) }
        let key = "s\(string.rawValue)_\(position.rawValue)"
        let take = nextRecordedTake[key] ?? 1
        guard let buffer = recordedFrettedBuffers["\(key)_take\(take)"] else {
            throw PipaError.invalidResource("Missing recorded position \(key), take \(take)")
        }
        nextRecordedTake[key] = take == 1 ? 3 : 1
        let node = nodes[nextVoice]; nextVoice = (nextVoice + 1) % nodes.count
        node.stop(); node.volume = velocity
        node.scheduleBuffer(buffer, at: nil, options: [])
        node.play()
    }

    /// Call from a user gesture. Set false if the host app owns AVAudioSession configuration.
    public func start(configureAudioSession: Bool = true) throws {
        guard isPrepared else { throw PipaError.notPrepared }
        configuresSession = configureAudioSession
        #if os(iOS)
        if configureAudioSession {
            let session = AVAudioSession.sharedInstance()
            try session.setCategory(.playback, mode: .default, options: [.mixWithOthers])
            try session.setActive(true)
        }
        #endif
        if !engine.isRunning { engine.prepare(); try engine.start() }
        isRunning = true
    }

    /// String 1 = first/thinnest; string 4 = fourth/thickest.
    /// With experimentalDynamics, velocity selects a same-session sample layer where validated.
    /// Other layers retain the accepted V3 sound; velocity always controls playback gain.
    public func pluck(_ string: PipaStringNumber, fret: Int = 0, velocity: Float = 1,
                      useExperimentalDynamics: Bool? = nil) throws {
        guard isPrepared else { throw PipaError.notPrepared }
        guard velocity.isFinite, (0...1).contains(velocity) else { throw PipaError.invalidParameter("Velocity must be 0...1") }
        guard (0...preparedMaxFret).contains(fret) else {
            throw PipaError.invalidParameter("Fret \(fret) has not been prepared")
        }
        if !engine.isRunning { try start(configureAudioSession: configuresSession) }
        let node = nodes[nextVoice]; nextVoice = (nextVoice + 1) % nodes.count
        node.stop(); node.volume = velocity
        let buffer: AVAudioPCMBuffer
        if fret == 0 {
            let dynamic = velocity < 0.4 ? "soft" : (velocity < 0.75 ? "medium" : "loud")
            let name = "s\(string.rawValue)_\(dynamic)_v3_candidate"
            buffer = (useExperimentalDynamics ?? experimentalDynamics)
                ? (candidateBuffers[name] ?? buffers[string.rawValue-1])
                : buffers[string.rawValue-1]
        } else {
            guard let prepared = frettedBuffers[string.rawValue * 100 + fret] else {
                throw PipaError.invalidResource("Missing prepared fret \(fret) for string \(string.rawValue)")
            }
            buffer = prepared
        }
        node.scheduleBuffer(buffer, at: nil, options: [])
        node.play()
    }

    /// Stops voices/engine; does not deactivate a potentially shared host audio session.
    public func stop() {
        for node in nodes { node.stop() }
        engine.stop(); isRunning = false
    }
}

public extension StereoPCM {
    /// Convert outside an audio callback. A fade is optional and only affects the end of the buffer.
    func makeAudioBuffer(endFadeSeconds: Double = 0) throws -> AVAudioPCMBuffer {
        guard left.count == right.count, !left.isEmpty, left.count <= Int(UInt32.max),
              endFadeSeconds.isFinite, endFadeSeconds >= 0 else { throw PipaError.invalidParameter("Invalid PCM buffer") }
        let format = AVAudioFormat(standardFormatWithSampleRate: Double(Self.sampleRate), channels: 2)!
        guard let buffer = AVAudioPCMBuffer(pcmFormat: format, frameCapacity: AVAudioFrameCount(frameCount)),
              let channels = buffer.floatChannelData else { throw PipaError.invalidParameter("Audio buffer allocation failed") }
        buffer.frameLength = AVAudioFrameCount(frameCount)
        let fade = min(frameCount, Int(min(endFadeSeconds,30)*Double(Self.sampleRate)))
        for i in 0..<frameCount {
            let gain: Float = fade > 0 && i >= frameCount-fade ? Float(frameCount-1-i)/Float(max(fade-1,1)) : 1
            channels[0][i] = left[i]*gain; channels[1][i] = right[i]*gain
        }
        return buffer
    }
}
