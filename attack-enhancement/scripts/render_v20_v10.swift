// Created by Zehui Wu (吴泽荟) on 2026/12/19.

import Foundation

func writeMono24(_ s: [Float], rate: Int, to url: URL) throws {
    let frames = s.count, bpf = 3, dataSize = frames * bpf
    var h = Data()
    func le<T: FixedWidthInteger>(_ v: T) { var x = v; withUnsafeBytes(of: &x) { h.append(contentsOf: $0) } }
    h.append(contentsOf: Array("RIFF".utf8)); le(UInt32(36 + dataSize))
    h.append(contentsOf: Array("WAVE".utf8)); h.append(contentsOf: Array("fmt ".utf8))
    le(UInt32(16)); le(UInt16(1)); le(UInt16(1)); le(UInt32(rate)); le(UInt32(rate * bpf)); le(UInt16(bpf)); le(UInt16(24))
    h.append(contentsOf: Array("data".utf8)); le(UInt32(dataSize))
    var b = Data(); b.reserveCapacity(dataSize)
    for v in s {
        let c = max(-1, min(1, v)); let q = Int32(c * 8388607) & 0xFFFFFF
        b.append(UInt8(truncatingIfNeeded: q)); b.append(UInt8(truncatingIfNeeded: q >> 8)); b.append(UInt8(truncatingIfNeeded: q >> 16))
    }
    try (h + b).write(to: url)
}

@main
struct RunV20 {
    static func main() throws {
        let args = CommandLine.arguments
        let cleanPath = args.count > 2 ? args[2] : ProcessInfo.processInfo.environment["ARP_KIT_CLEAN"]
        let model = try PipaModel.load(from: cleanPath)
        let out = URL(fileURLWithPath: args.count > 1 ? args[1] : "data/v20_v10", isDirectory: true)
        try FileManager.default.createDirectory(at: out, withIntermediateDirectories: true)
        let list: [(PipaStringNumber, String)] = [(.fourth,"s4_A2_110"),(.third,"s3_d3_147"),(.second,"s2_e3_165"),(.first,"s1_a3_220")]
        for (str, tag) in list {
            let pcm = try model.render(string: str, fret: 0, seconds: 6, velocity: 1.0)
            let url = out.appendingPathComponent("\(tag).wav")
            try writeMono24(Array(pcm.left[0..<288000]), rate: 48000, to: url)
            print("wrote \(tag) peak=\(pcm.left.prefix(288000).max() ?? 0)")
        }
    }
}
