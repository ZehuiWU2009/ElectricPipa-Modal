// Created by Zehui Wu (吴泽荟) on 2026/11/18.

import ElectricPipaKit
import Foundation

// Diagnostic CLI: pipa-render <string 1...4> <seconds> <output.f32> [experimental semitones]
let args = CommandLine.arguments
if args.count != 4 && args.count != 5 { fatalError("Usage: pipa-render <string 1...4> <seconds 0...30> <output.f32> [semitones 0...31]") }
guard let n = Int(args[1]), let string = PipaStringNumber(rawValue: n), let seconds = Double(args[2]) else { fatalError("Invalid arguments") }
guard let semitones = args.count == 5 ? Double(args[4]) : 0 else { fatalError("Invalid semitone shift") }
let model = try PipaModel.load()
let pcm = try model.render(string: string, seconds: seconds, experimentalSemitones: semitones)
var interleaved = [Float](repeating: 0, count: pcm.frameCount*2)
for i in 0..<pcm.frameCount { interleaved[i*2] = pcm.left[i]; interleaved[i*2+1] = pcm.right[i] }
try interleaved.withUnsafeBytes { try Data($0).write(to: URL(fileURLWithPath: args[3])) }
