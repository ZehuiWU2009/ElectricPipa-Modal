// Created by Zehui Wu (吴泽荟) on 2026/11/18.

import SwiftUI
import ElectricPipaKit

/// Add this file to your iOS App target, then show PipaDemoView().
@MainActor
struct PipaDemoView: View {
    @State private var experimentalDynamics: Bool
    @State private var velocity: Double = 0.85
    @State private var player: PipaPlayer?
    @State private var scaleReady = false
    @State private var errorMessage: String?

    init(experimentalDynamics: Bool = false) {
        _experimentalDynamics = State(initialValue: experimentalDynamics)
    }

    var body: some View {
        VStack(spacing: 24) {
            Text("琵琶实验音阶").font(.title)
            Toggle("实验力度音色", isOn: $experimentalDynamics)
            HStack {
                Text("拨弦力度")
                Slider(value: $velocity, in: 0.1...1)
                Text(velocity.formatted(.number.precision(.fractionLength(2))))
                    .monospacedDigit().frame(width: 42)
            }
            Text("弱 < 0.40｜中 0.40–0.74｜强 ≥ 0.75")
                .font(.caption).foregroundStyle(.secondary)
            Text("品位 0–12 · 每品升高半音")
                .font(.subheadline).foregroundStyle(.secondary)
            ScrollView(.horizontal) {
                VStack(alignment: .leading, spacing: 10) {
                    HStack(spacing: 8) {
                        Text("弦 / 品").frame(width: 56)
                        ForEach(0...12, id: \.self) { fret in
                            Text("\(fret)").frame(width: 42)
                        }
                    }.font(.caption).foregroundStyle(.secondary)
                    ForEach(PipaStringNumber.allCases, id: \.rawValue) { string in
                        HStack(spacing: 8) {
                            Text("\(string.rawValue)弦").frame(width: 56)
                            ForEach(0...12, id: \.self) { fret in
                                Button("\(fret)") { play(string: string, fret: fret) }
                                    .buttonStyle(.borderedProminent)
                                    .frame(width: 42)
                                    .disabled(player == nil || (fret > 0 && !scaleReady))
                                    .accessibilityLabel("第\(string.rawValue)弦第\(fret)品")
                            }
                        }
                    }
                }
            }
            Text("按品音由空弦模型移调，尚未经实琴按品录音校准")
                .font(.caption).foregroundStyle(.secondary)
            if let errorMessage { Text(errorMessage).foregroundStyle(.red) }
            else if player == nil { ProgressView("正在准备音色…") }
            else if !scaleReady { ProgressView("正在预生成 1–12 品，空弦已可试听…") }
        }
        .padding()
        .task {
            guard player == nil else { return }
            do {
                let ready = try PipaPlayer(experimentalDynamics: true)
                try await ready.prepare()
                try Task.checkCancellation()
                player = ready
                try await ready.prepareExperimentalFrets(maxFret: 12, seconds: 3)
                try Task.checkCancellation()
                scaleReady = true
            } catch is CancellationError { }
            catch { errorMessage = error.localizedDescription }
        }
        .onDisappear { player?.stop() }
    }

    private func play(string: PipaStringNumber, fret: Int) {
        guard let player else { return }
        do {
            try player.pluck(string, fret: fret, velocity: Float(velocity),
                             useExperimentalDynamics: experimentalDynamics)
        } catch { errorMessage = error.localizedDescription }
    }
}
