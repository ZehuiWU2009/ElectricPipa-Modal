// Created by Zehui Wu (吴泽荟) on 2026/11/18.

import SwiftUI
import ElectricPipaKit

/// Add to the host App target and display PipaRecordedPositionsView().
@MainActor
struct PipaRecordedPositionsView: View {
    @State private var player: PipaPlayer?
    @State private var errorMessage: String?

    var body: some View {
        VStack(spacing: 16) {
            Text("琵琶长尾音色").font(.title)
            Text("低／中／高为录音把位标签，未确认具体品号")
                .font(.caption).foregroundStyle(.secondary)
            ForEach(PipaStringNumber.allCases, id: \.rawValue) { string in
                HStack {
                    Text("第\(string.rawValue)弦")
                    Button("空弦") { play(string) }
                    ForEach(PipaFrettedPosition.allCases, id: \.rawValue) { position in
                        Button(label(for: position)) { play(string, position: position) }
                    }
                }
                .buttonStyle(.borderedProminent)
                .disabled(player == nil)
            }
            if let errorMessage { Text(errorMessage).foregroundStyle(.red) }
            else if player == nil { ProgressView("正在加载音色…") }
        }
        .padding()
        .task {
            guard player == nil else { return }
            do {
                let ready = try PipaPlayer()
                try await ready.prepare()
                try await ready.prepareRecordedFrettedPositions()
                player = ready
            } catch is CancellationError { }
            catch { errorMessage = error.localizedDescription }
        }
        .onDisappear { player?.stop() }
    }

    private func label(for position: PipaFrettedPosition) -> String {
        switch position {
        case .low: return "低"
        case .mid: return "中"
        case .high: return "高"
        }
    }

    private func play(_ string: PipaStringNumber, position: PipaFrettedPosition? = nil) {
        guard let player else { return }
        do {
            if let position { try player.pluck(string, position: position) }
            else { try player.pluck(string) }
        } catch { errorMessage = error.localizedDescription }
    }
}
