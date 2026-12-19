// Created by Zehui Wu (吴泽荟) on 2026/12/18.

import XCTest
import ElectricPipaKit

final class RenderTests: XCTestCase {
    func testBank() throws {
        let model = try PipaModel.load()
        var worst = 0.0
        var maximum = 0.0
        for s in PipaStringNumber.allCases {
            for n in 0...31 {
                let pcm = try model.render(string: s, fret: n)
                XCTAssertEqual(pcm.frameCount,384000)
                XCTAssertTrue(pcm.left.allSatisfy { $0.isFinite && abs($0) < 1 })
                XCTAssertTrue(pcm.left.contains { abs($0) > 0.001 })
                if let path = ProcessInfo.processInfo.environment["PIPA_REFERENCES"] {
                    let data = try Data(contentsOf: URL(fileURLWithPath: path+"/\(s.rawValue)-\(n).f32"))
                    XCTAssertEqual(data.count,pcm.frameCount*4)
                    var error = 0.0
                    data.withUnsafeBytes { raw in
                        let ref = raw.bindMemory(to: Float.self)
                        for i in pcm.left.indices {
                            let delta = Double(pcm.left[i]-ref[i])
                            error += delta*delta
                            maximum = max(maximum,abs(delta))
                        }
                    }
                    let rms = sqrt(error/Double(pcm.frameCount))
                    worst = max(worst,rms)
                    XCTAssertLessThan(rms,0.00001,"string \(s) fret \(n)")
                }
            }
        }
        print("Worst RMS",worst,"peak error",maximum)
    }
}
