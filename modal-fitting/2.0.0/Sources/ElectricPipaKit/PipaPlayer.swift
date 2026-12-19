// Created by Zehui Wu (吴泽荟) on 2026/12/18.

import AVFoundation
import Combine

// Main thread publishes prepared voices. Audio swaps retired voices back
// into the mailbox so their storage is released on the next main-thread write.
private final class Mixer: @unchecked Sendable {
    private let lock = NSLock()
    private var pending: [PipaVoice?]
    private var active: [PipaVoice?]
    private var changed: [Bool]
    private var cursor = 0
    private let gain: Float

    init(_ count: Int) {
        pending = Array(repeating: nil, count: count)
        active = Array(repeating: nil, count: count)
        changed = Array(repeating: false, count: count)
        gain = 1 / Float(count)
    }

    func enqueue(_ voice: PipaVoice) {
        lock.lock()
        defer { lock.unlock() }
        pending[cursor] = voice
        changed[cursor] = true
        cursor = (cursor+1) % pending.count
    }

    func clear() {
        lock.lock()
        defer { lock.unlock() }
        for i in pending.indices {
            pending[i] = nil
            changed[i] = true
        }
    }

    func fill(_ output: UnsafeMutablePointer<Float>, _ count: Int) {
        if lock.try() {
            for i in changed.indices where changed[i] {
                swap(&pending[i], &active[i])
                changed[i] = false
            }
            lock.unlock()
        }
        output.update(repeating: 0, count: count)
        for i in active.indices where active[i]?.isFinished == false {
            for frame in 0..<count {
                output[frame] += active[i]!.renderSample().left * gain
            }
        }
    }
}

@MainActor
public final class PipaPlayer: ObservableObject {
    @Published public private(set) var isPrepared = false
    @Published public private(set) var isRunning = false
    private let engine = AVAudioEngine()
    private let mixer: Mixer
    private let model: PipaModel
    private var ownsSession = true

    public init(voiceCount: Int = 8) throws {
        guard (1...32).contains(voiceCount) else { throw PipaError.invalidParameter("Use 1...32 voices") }
        model = try PipaModel.load()
        let bus = Mixer(voiceCount)
        mixer = bus
        let format = AVAudioFormat(standardFormatWithSampleRate: 48000, channels: 1)!
        let node = AVAudioSourceNode(format: format) { _, _, frames, buffers in
            guard let data = buffers.pointee.mBuffers.mData else { return -50 }
            bus.fill(data.assumingMemoryBound(to: Float.self), Int(frames))
            return noErr
        }
        engine.attach(node)
        engine.connect(node, to: engine.mainMixerNode, format: format)
    }

    public func prepare() async throws {
        engine.prepare()
        isPrepared = true
    }

    public func start(configureAudioSession: Bool = true) throws {
        guard isPrepared else { throw PipaError.notPrepared }
        ownsSession = configureAudioSession
        #if os(iOS)
        if configureAudioSession {
            let session = AVAudioSession.sharedInstance()
            try session.setCategory(.playback, mode: .default, options: [.mixWithOthers])
            try session.setActive(true)
        }
        #endif
        if !engine.isRunning { try engine.start() }
        isRunning = true
    }

    public func pluck(_ string: PipaStringNumber, fret: Int = 0, velocity: Float = 1) throws {
        guard isPrepared else { throw PipaError.notPrepared }
        let voice = try model.makeVoice(string: string, fret: fret, velocity: velocity)
        if !engine.isRunning { try start(configureAudioSession: ownsSession) }
        mixer.enqueue(voice)
    }

    public func pluck(_ string: PipaStringNumber, position: PipaFrettedPosition, velocity: Float = 1) throws {
        let step = position == .low ? 5 : (position == .mid ? 12 : 24)
        try pluck(string, fret: step, velocity: velocity)
    }

    public func stop() {
        engine.stop()
        mixer.clear()
        isRunning = false
    }
}
