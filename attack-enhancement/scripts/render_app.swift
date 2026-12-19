// Created by Zehui Wu (吴泽荟) on 2026/12/18.

// Render the App's current measured modal model (PipaKitSynth) to stereo WAV.
// Engine string index: 0 = fourth/110Hz, 1 = third/146.83, 2 = second/164.81, 3 = first/220.
import Foundation

func writeStereo24(left: [Float], right: [Float], sampleRate: Int, to url: URL) throws {
    let frames = left.count
    let bytesPerFrame = 6
    let dataSize = frames * bytesPerFrame
    var header = Data()
    func appendLE<T: FixedWidthInteger>(_ v: T) { var x = v; withUnsafeBytes(of: &x) { header.append(contentsOf: $0) } }
    header.append(contentsOf: Array("RIFF".utf8)); appendLE(UInt32(36 + dataSize))
    header.append(contentsOf: Array("WAVE".utf8)); header.append(contentsOf: Array("fmt ".utf8))
    appendLE(UInt32(16)); appendLE(UInt16(1)); appendLE(UInt16(2))
    appendLE(UInt32(sampleRate)); appendLE(UInt32(sampleRate * bytesPerFrame))
    appendLE(UInt16(bytesPerFrame)); appendLE(UInt16(24))
    header.append(contentsOf: Array("data".utf8)); appendLE(UInt32(dataSize))
    var body = Data(); body.reserveCapacity(dataSize)
    for i in 0..<frames {
        for s in [left[i], right[i]] {
            let clamped = max(-1, min(1, s))
            let v = Int32(clamped * 8388607)
            let b = v & 0xFFFFFF
            body.append(UInt8(truncatingIfNeeded: b))
            body.append(UInt8(truncatingIfNeeded: b >> 8))
            body.append(UInt8(truncatingIfNeeded: b >> 16))
        }
    }
    try (header + body).write(to: url)
}

@main
struct RenderApp {
    static let sampleRate = 48_000.0
    static let seconds = 6.0

    static func main() throws {
        let count = Int(seconds * sampleRate)
        let args = CommandLine.arguments
        let outDir = URL(fileURLWithPath: args.count > 1 ? args[1] : "data/app", isDirectory: true)
        try FileManager.default.createDirectory(at: outDir, withIntermediateDirectories: true)
        let kitRes = args.count > 2 ? args[2] : ProcessInfo.processInfo.environment["ARP_KIT_RES"] ?? "../ElectricPipa/Core/KitResources"
        let model = try PipaKitModel.load(from: URL(fileURLWithPath: kitRes),
                                          sampleRate: sampleRate)
        let strings = [(0, "s4_A2_110"), (1, "s3_d3_147"), (2, "s2_e3_165"), (3, "s1_a3_220")]
        for (idx, tag) in strings {
            let synth = PipaKitSynth(model: model, sampleRate: sampleRate)
            synth.pluck(string: idx, fret: 0, velocity: 0.62, position: 0.5)
            var left = [Float](repeating: 0, count: count)
            var right = [Float](repeating: 0, count: count)
            for i in 0..<count {
                let frame = synth.renderFrame()
                left[i] = frame.left
                right[i] = frame.right
            }
            let url = outDir.appendingPathComponent("\(tag).wav")
            try writeStereo24(left: left, right: right, sampleRate: Int(sampleRate), to: url)
            print("wrote \(tag) peakL=\(left.max() ?? 0) peakR=\(right.max() ?? 0)")
        }
    }
}
