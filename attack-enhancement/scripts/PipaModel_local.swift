// Created by Zehui Wu (吴泽荟) on 2026/12/18.

import Foundation

/// Physical string order: first is thinnest/highest; fourth is thickest/lowest.
public enum PipaStringNumber: Int, CaseIterable, Sendable { case first = 1, second, third, fourth }

/// Legacy labels map to semitones 5, 12, 24.
public enum PipaFrettedPosition: String, CaseIterable, Sendable { case low, mid, high }

public enum PipaError: Error, LocalizedError {
    case invalidParameter(String), invalidResource(String), notPrepared
    public var errorDescription: String? {
        switch self {
        case .invalidParameter(let message), .invalidResource(let message): return message
        case .notPrepared: return "Call await player.prepare() before starting playback."
        }
    }
}

public struct StereoSample: Sendable {
    public let left: Float
    public let right: Float
}

/// Planar stereo float audio. Values are not clipped by the model.
public struct StereoPCM: Sendable {
    public static let sampleRate = 48_000
    public let left: [Float]
    public let right: [Float]
    public var frameCount: Int { left.count }
}

private struct Mode: Decodable, Sendable {
    let hz, phase: Double
    let frames: [Int]
    let levels: [Double]
}
private struct Note: Decodable, Sendable {
    let gain: Double
    let modes: [Mode]
}

public struct PipaModel: Sendable {
    public static let version = "2.0.0"
    public static let sampleRate = 48000
    private let bank: [Note]

    /// Load from an explicit clean.json path (portable). Env ARP_KIT_CLEAN is the default.
    public static func load(from cleanPath: String? = nil) throws -> Self {
        let resolved = cleanPath
            ?? ProcessInfo.processInfo.environment["ARP_KIT_CLEAN"]
            ?? "data/clean.json"
        let url = URL(fileURLWithPath: resolved)
        guard FileManager.default.fileExists(atPath: url.path) else {
            throw PipaError.invalidResource("Missing clean.json")
        }
        let notes = try JSONDecoder().decode([Note].self, from: Data(contentsOf: url))
        guard notes.count == 128, notes.allSatisfy({ !$0.modes.isEmpty && $0.gain > 0 }) else {
            throw PipaError.invalidResource("Expected 128 fitted notes")
        }
        for m in notes.flatMap(\.modes) {
            guard m.hz > 0, m.hz < 24000, m.frames.first == 0,
                  m.frames.count == m.levels.count, zip(m.frames,m.frames.dropFirst()).allSatisfy(<) else {
                throw PipaError.invalidResource("Invalid oscillator envelope")
            }
        }
        return Self(bank: notes)
    }

    public func openFrequency(for string: PipaStringNumber) -> Double {
        bank[(string.rawValue-1)*32].modes[0].hz
    }

    public func makeVoice(string: PipaStringNumber, fret: Int = 0, velocity: Float = 1) throws -> PipaVoice {
        guard (0...31).contains(fret), (0...1).contains(velocity) else {
            throw PipaError.invalidParameter("Use fret 0...31 and velocity 0...1")
        }
        return PipaVoice(bank[(string.rawValue-1)*32+fret], velocity)
    }

    public func render(string: PipaStringNumber, fret: Int = 0, seconds: Double = 8,
                       velocity: Float = 1) throws -> StereoPCM {
        guard (1.0/48000...8).contains(seconds) else { throw PipaError.invalidParameter("Duration up to 8 seconds") }
        var voice = try makeVoice(string: string, fret: fret, velocity: velocity)
        let mono = (0..<Int(seconds*48000)).map { _ in voice.renderSample().left }
        return StereoPCM(left: mono, right: mono)
    }
}

private struct Oscillator {
    let mode: Mode
    var x, y: Double
    let cosine, sine: Double
    var index = 0
    var amplitude = 0.0
    var slope = 0.0
    var next = 0

    init(_ m: Mode) {
        mode = m
        x = cos(m.phase)
        y = sin(m.phase)
        cosine = cos(2*Double.pi*m.hz/48000)
        sine = sin(2*Double.pi*m.hz/48000)
    }

    mutating func sample(_ frame: Int) -> Double {
        if frame == next {
            amplitude = mode.levels[index]
            index += 1
            if index < mode.frames.count {
                next = mode.frames[index]
                slope = (mode.levels[index]-amplitude)/Double(next-frame)
            } else {
                slope = 0
            }
        }
        let value = x*amplitude
        amplitude += slope
        (x,y) = (x*cosine-y*sine, y*cosine+x*sine)
        return value
    }
}

public struct PipaVoice {
    private var oscillators: [Oscillator]
    private let gain: Double
    private var frame = 0
    public var isFinished: Bool { frame >= 384000 }

    fileprivate init(_ note: Note, _ velocity: Float) {
        oscillators = note.modes.map(Oscillator.init)
        gain = note.gain * Double(velocity)
    }

    public mutating func renderSample() -> StereoSample {
        guard !isFinished else { return StereoSample(left: 0, right: 0) }
        var sum = 0.0
        for i in oscillators.indices { sum += oscillators[i].sample(frame) }
        if frame < 96 { sum *= Double(frame)/95 }
        if frame < 192 {
            let ramp = sin(Double(frame)*Double.pi/382)
            sum *= ramp*ramp
        }
        if frame >= 381600 { sum *= Double(383999-frame)/2399 }
        frame += 1
        let value = Float(sum*gain)
        return StereoSample(left: value, right: value)
    }
}
