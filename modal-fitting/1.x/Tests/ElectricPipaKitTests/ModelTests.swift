// Created by Zehui Wu (吴泽荟) on 2026/11/18.

import XCTest
import AVFoundation
@testable import ElectricPipaKit

final class ModelTests: XCTestCase {
    func testRecordedFrettedResources() throws {
        for string in PipaStringNumber.allCases {
            for position in PipaFrettedPosition.allCases {
                for take in [1, 3] {
                    let url = try XCTUnwrap(PipaModel.frettedSampleURL(string: string, position: position, take: take))
                    let file = try AVAudioFile(forReading: url)
                    XCTAssertEqual(file.fileFormat.sampleRate, 48_000)
                    XCTAssertEqual(file.fileFormat.channelCount, 2)
                    XCTAssertGreaterThan(file.length, 48_000 * 5)
                    let buffer = try XCTUnwrap(AVAudioPCMBuffer(pcmFormat: file.processingFormat,
                                                                frameCapacity: AVAudioFrameCount(file.length)))
                    try file.read(into: buffer)
                    XCTAssertEqual(Int64(buffer.frameLength), file.length)
                }
            }
        }
    }
    func testExperimentalDynamicResources() throws {
        for (string, dynamics) in [(1, ["soft"]), (2, ["soft", "medium", "loud"]),
                                   (3, ["loud"]), (4, ["soft", "medium", "loud"])] {
            for dynamic in dynamics {
                let name = "s\(string)_\(dynamic)_v3_candidate"
                let url = try XCTUnwrap(PipaModel.experimentalCandidateURL(named: name))
                let file = try AVAudioFile(forReading: url)
                XCTAssertEqual(file.fileFormat.sampleRate, 48_000)
                XCTAssertEqual(file.fileFormat.channelCount, 2)
                XCTAssertEqual(file.processingFormat.commonFormat, .pcmFormatFloat32)
                XCTAssertFalse(file.processingFormat.isInterleaved)
                XCTAssertEqual(file.length, 240_000)
                let buffer = try XCTUnwrap(AVAudioPCMBuffer(pcmFormat: file.processingFormat,
                                                            frameCapacity: AVAudioFrameCount(file.length)))
                try file.read(into: buffer)
                XCTAssertEqual(buffer.frameLength, 240_000)
            }
        }
    }
    struct Golden: Decodable {
        struct Frame: Decodable { let index: Int; let left: Float; let right: Float }
        let string: Int; let frames: [Frame]
    }

    func testIndependentPythonGoldenAndStableDecay() throws {
        let url = try XCTUnwrap(Bundle.module.url(forResource: "golden", withExtension: "json"))
        let golden = try JSONDecoder().decode([Golden].self, from: Data(contentsOf: url))
        let model = try PipaModel.load()
        for fixture in golden {
            let string = try XCTUnwrap(PipaStringNumber(rawValue: fixture.string))
            let pcm = try model.render(string: string, seconds: 12)
            XCTAssertEqual(pcm.frameCount, 576000)
            for frame in fixture.frames {
                XCTAssertEqual(pcm.left[frame.index], frame.left, accuracy: 0.000002, "string \(fixture.string), sample \(frame.index)")
                XCTAssertEqual(pcm.right[frame.index], frame.right, accuracy: 0.000002)
            }
            XCTAssertTrue(pcm.left.allSatisfy(\.isFinite)); XCTAssertTrue(pcm.right.allSatisfy(\.isFinite))
            let early = pcm.left.prefix(48000).reduce(0.0) { $0+Double($1*$1) }
            let late = pcm.left.suffix(48000).reduce(0.0) { $0+Double($1*$1) }
            XCTAssertLessThan(late, early*0.0001)
        }
    }

    func testIndependentVoicesAndVelocity() throws {
        let model = try PipaModel.load()
        var a = try model.makeVoice(string: .fourth)
        var b = try model.makeVoice(string: .fourth)
        var quiet = try model.makeVoice(string: .fourth, velocity: 0.5)
        for _ in 0..<96000 {
            let x = a.renderSample(), y = b.renderSample(), q = quiet.renderSample()
            XCTAssertEqual(x.left, y.left); XCTAssertEqual(x.right, y.right)
            XCTAssertEqual(q.left, x.left*0.5, accuracy: 1e-7)
        }
    }

    func testValidationAndExperimentalHighPitch() throws {
        let model = try PipaModel.load()
        XCTAssertThrowsError(try model.render(string: .first, seconds: .nan))
        XCTAssertThrowsError(try model.render(string: .first, seconds: 31))
        XCTAssertThrowsError(try model.makeVoice(string: .first, velocity: -1))
        XCTAssertThrowsError(try model.makeVoice(string: .first, experimentalSemitones: .infinity))
        let pcm = try model.render(string: .first, seconds: 0.1, experimentalSemitones: 31)
        XCTAssertTrue(pcm.left.allSatisfy(\.isFinite))
        let buffer = try pcm.makeAudioBuffer(endFadeSeconds: 0.02)
        XCTAssertEqual(buffer.frameLength, 4800)
        XCTAssertEqual(buffer.floatChannelData![0][4799], 0)
    }
}
