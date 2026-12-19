// Created by Zehui Wu (吴泽荟) on 2026/11/18.

import Foundation

/// Physical string order: first is thinnest/highest; fourth is thickest/lowest.
public enum PipaStringNumber: Int, CaseIterable, Sendable { case first = 1, second, third, fourth }

/// Recorded position labels. Exact fret numbers were not captured.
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

struct ModelFile: Decodable, Sendable {
    let version: String
    let sampleRate: Int
    let presets: [Preset]
}

struct Preset: Decodable, Sendable {
    struct Pair: Decodable, Sendable {
        let splitHz: Double, ratio: Double, relativePhase: Double
        let rightSecondaryGain: Double, rightSecondaryPhase: Double
    }
    struct Mode: Decodable, Sendable {
        let amplitude: Double, fastFraction: Double, fastTau: Double, slowTau: Double
        let frequencyRatio: Double, phase: Double, rightGain: Double, rightPhase: Double
        let pair: Pair?
    }
    struct Calibration: Decodable, Sendable {
        let rightMultiplier: Double, leftFeed: Double
    }
    let string: Int
    let frequencyHz: Double, attackSeconds: Double, attackSoftening: Double, outputGain: Double
    let modes: [Mode]
    let stereoCalibration: Calibration
    let residualFile: String
}

/// Immutable, shareable model. Resource decoding and render() belong off the audio callback.
public struct PipaModel: Sendable {
    public static let version = "1.1.0"
    public static let sampleRate = 48_000
    private let presets: [Preset]
    private let residuals: [[StereoSample]]

    static func experimentalCandidateURL(named name: String) -> URL? {
        Bundle.module.url(forResource: name, withExtension: "wav")
    }

    static func frettedSampleURL(string: PipaStringNumber, position: PipaFrettedPosition, take: Int) -> URL? {
        Bundle.module.url(forResource: "s\(string.rawValue)_\(position.rawValue)_take\(String(format: "%02d", take))_long", withExtension: "wav")
    }

    public static func load() throws -> PipaModel {
        guard let url = Bundle.module.url(forResource: "model", withExtension: "json") else {
            throw PipaError.invalidResource("Missing packaged model.json")
        }
        let decoder = JSONDecoder()
        decoder.keyDecodingStrategy = .convertFromSnakeCase
        let file = try decoder.decode(ModelFile.self, from: Data(contentsOf: url))
        guard file.sampleRate == sampleRate, file.presets.map(\.string) == [1,2,3,4] else {
            throw PipaError.invalidResource("Invalid model sample rate or string order")
        }
        var residuals: [[StereoSample]] = []
        for p in file.presets {
            let values = [p.frequencyHz,p.attackSeconds,p.attackSoftening,p.outputGain,p.stereoCalibration.rightMultiplier,p.stereoCalibration.leftFeed]
            guard values.allSatisfy({ $0.isFinite }), p.frequencyHz > 0, p.attackSeconds > 0,
                  (0...1).contains(p.attackSoftening), p.outputGain > 0, !p.modes.isEmpty else {
                throw PipaError.invalidResource("Invalid preset")
            }
            for m in p.modes {
                guard [m.amplitude,m.fastFraction,m.fastTau,m.slowTau,m.frequencyRatio,m.phase,m.rightGain,m.rightPhase].allSatisfy({ $0.isFinite }),
                      m.amplitude >= 0, (0...1).contains(m.fastFraction), m.fastTau > 0, m.slowTau > 0,
                      m.frequencyRatio > 0, m.rightGain >= 0 else { throw PipaError.invalidResource("Invalid mode") }
                if let pair = m.pair {
                    guard [pair.splitHz,pair.ratio,pair.relativePhase,pair.rightSecondaryGain,pair.rightSecondaryPhase].allSatisfy({ $0.isFinite }), pair.ratio >= 0 else {
                        throw PipaError.invalidResource("Invalid split mode")
                    }
                }
            }
            guard let residualURL = Bundle.module.url(forResource: p.residualFile, withExtension: nil) else {
                throw PipaError.invalidResource("Missing residual \(p.residualFile)")
            }
            let data = try Data(contentsOf: residualURL)
            guard data.count % 8 == 0, !data.isEmpty else { throw PipaError.invalidResource("Invalid residual byte count") }
            var samples: [StereoSample] = []
            samples.reserveCapacity(data.count / 8)
            func readFloat(_ offset: Int) -> Float {
                let bits = UInt32(data[offset]) | (UInt32(data[offset+1]) << 8) | (UInt32(data[offset+2]) << 16) | (UInt32(data[offset+3]) << 24)
                return Float(bitPattern: bits)
            }
            for i in stride(from: 0, to: data.count, by: 8) {
                let left = readFloat(i), right = readFloat(i+4)
                guard left.isFinite, right.isFinite else { throw PipaError.invalidResource("Nonfinite residual") }
                samples.append(StereoSample(left: left, right: right))
            }
            residuals.append(samples)
        }
        return PipaModel(presets: file.presets, residuals: residuals)
    }

    public func openFrequency(for string: PipaStringNumber) -> Double { presets[string.rawValue - 1].frequencyHz }

    /// Construct outside a real-time callback. Velocity is gain-only; no trained velocity layers.
    /// Nonzero experimentalSemitones shifts modal frequencies only and is NOT validated against fretted recordings.
    public func makeVoice(string: PipaStringNumber, velocity: Float = 1, experimentalSemitones: Double = 0) throws -> PipaVoice {
        guard velocity.isFinite, (0...1).contains(velocity), experimentalSemitones.isFinite,
              (0...31).contains(experimentalSemitones) else { throw PipaError.invalidParameter("Velocity must be 0...1; experimental semitones must be 0...31") }
        let i = string.rawValue - 1
        return PipaVoice(preset: presets[i], residual: residuals[i], velocity: velocity, semitones: experimentalSemitones)
    }

    /// Allocates output buffers. Use off the main/audio threads for long renders.
    public func render(string: PipaStringNumber, seconds: Double = 6, velocity: Float = 1, experimentalSemitones: Double = 0) throws -> StereoPCM {
        guard seconds.isFinite, seconds > 0, seconds <= 30 else { throw PipaError.invalidParameter("Duration must be >0 and <=30 seconds") }
        var voice = try makeVoice(string: string, velocity: velocity, experimentalSemitones: experimentalSemitones)
        let count = Int(seconds * Double(Self.sampleRate))
        var left = [Float](repeating: 0, count: count), right = left
        for i in 0..<count {
            let sample = voice.renderSample()
            left[i] = sample.left; right[i] = sample.right
        }
        return StereoPCM(left: left, right: right)
    }
}

/// Single-owner mutable voice, fixed 48kHz. Construct outside callback; do not copy/share while rendering.
/// No per-sample allocation, locks, random generator or trigonometric function.
public struct PipaVoice {
    private struct Oscillator {
        var real: Double, imaginary: Double
        let cosStep: Double, sinStep: Double
        init(frequency: Double, phase: Double) {
            real = cos(phase); imaginary = sin(phase)
            let omega = 2 * Double.pi * frequency / 48000
            cosStep = cos(omega); sinStep = sin(omega)
        }
        mutating func advance() {
            let old = real
            real = real * cosStep - imaginary * sinStep
            imaginary = old * sinStep + imaginary * cosStep
        }
    }
    private struct Mode {
        var primary: Oscillator
        var secondary: Oscillator?
        var fast: Double, slow: Double
        let fastMultiplier: Double, slowMultiplier: Double, softening: Double
        let normalizer: Double, pairRatio: Double
        let rightGain: Double, rightCos: Double, rightSin: Double
        let secondaryRightGain: Double, secondaryRightCos: Double, secondaryRightSin: Double
    }
    private var modes: [Mode]
    private let residual: [StereoSample]
    private let gain: Double, rightMultiplier: Double, leftFeed: Double, attackMultiplier: Double
    private var attack = 1.0, shelf = 1.0, sampleIndex = 0
    private let shelfMultiplier = exp(-1 / (48000 * 0.04))

    init(preset p: Preset, residual: [StereoSample], velocity: Float, semitones: Double) {
        let shift = pow(2, semitones / 12)
        modes = p.modes.compactMap { m in
            let originalFrequency = p.frequencyHz * m.frequencyRatio
            let frequency = originalFrequency * shift
            guard frequency < 24000 else { return nil }
            let pair = m.pair.flatMap { pair -> Preset.Pair? in
                let second = (originalFrequency + pair.splitHz) * shift
                return second > 0 && second < 24000 ? pair : nil
            }
            let ratio = pair?.ratio ?? 0
            let q = pow(originalFrequency / 2500, 2)
            return Mode(primary: Oscillator(frequency: frequency, phase: m.phase),
                secondary: pair.map { Oscillator(frequency: (originalFrequency + $0.splitHz) * shift, phase: m.phase + $0.relativePhase) },
                fast: m.amplitude * m.fastFraction, slow: m.amplitude * (1-m.fastFraction),
                fastMultiplier: exp(-1/(48000*m.fastTau)), slowMultiplier: exp(-1/(48000*m.slowTau)),
                softening: p.attackSoftening*q/(1+q), normalizer: 1/sqrt(1+ratio*ratio), pairRatio: ratio,
                rightGain: m.rightGain, rightCos: cos(m.rightPhase), rightSin: sin(m.rightPhase),
                secondaryRightGain: pair?.rightSecondaryGain ?? 0,
                secondaryRightCos: cos(pair?.rightSecondaryPhase ?? 0), secondaryRightSin: sin(pair?.rightSecondaryPhase ?? 0))
        }
        self.residual = residual
        gain = p.outputGain * Double(velocity)
        rightMultiplier = p.stereoCalibration.rightMultiplier; leftFeed = p.stereoCalibration.leftFeed
        attackMultiplier = exp(-1/(48000*p.attackSeconds))
    }

    public mutating func renderSample() -> StereoSample {
        var left = 0.0, right = 0.0
        for i in modes.indices {
            let m = modes[i]
            let envelope = (m.fast+m.slow)*(1-m.softening*shelf)*m.normalizer
            var l = m.primary.real
            var r = m.rightGain*(m.primary.real*m.rightCos-m.primary.imaginary*m.rightSin)
            if let secondary = m.secondary {
                l += m.pairRatio*secondary.real
                r += m.pairRatio*m.secondaryRightGain*(secondary.real*m.secondaryRightCos-secondary.imaginary*m.secondaryRightSin)
            }
            left += envelope*l; right += envelope*r
            modes[i].primary.advance(); modes[i].secondary?.advance()
            modes[i].fast *= m.fastMultiplier; modes[i].slow *= m.slowMultiplier
        }
        left *= 1-attack; right *= 1-attack
        if sampleIndex < residual.count {
            left += Double(residual[sampleIndex].left); right += Double(residual[sampleIndex].right)
        }
        right = rightMultiplier*right+leftFeed*left
        attack *= attackMultiplier; shelf *= shelfMultiplier; sampleIndex += 1
        return StereoSample(left: Float(left*gain), right: Float(right*gain))
    }
}
