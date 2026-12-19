# ElectricPipaKit 2.0.0 · Clear-Attack B Version

> This README is in English first, then Chinese.
> 本 README 英文在前、中文在后。

---

# ElectricPipaKit 2.0.0 · Clear-Attack B Version

iOS 17+, macOS 13+, Swift 5.9. After unzipping, in Xcode choose **File → Add Package Dependencies → Add Local**, select the directory containing `Package.swift`, and add `ElectricPipaKit` to your app target. When upgrading, remove the old dependency of the same name but keep this directory's `Sources` and `Resources`.

Hold the player on the main thread and initialise it once. Call `prepare` when the page is ready, and `pluck` when the user plucks a string.

```swift
import ElectricPipaKit

@MainActor
final class Instrument {
    let player: PipaPlayer
    init() throws { player = try PipaPlayer(voiceCount: 8) }
    func prepare() async throws {
        try await player.prepare()
        try player.start()
    }
    func play() throws {
        try player.pluck(.fourth, fret: 24, velocity: 1)
    }
    func stop() { player.stop() }
}
```

String numbers: `first` is the thinnest, `fourth` the thickest. `fret` counts semitones above the open string: 0 is open, 1–6 are xiang positions, 7–31 correspond to frets 1–25; add 6 to get the physical fret number. The old `low`/`mid`/`high` labels map to 5/12/24. When the host manages the audio session, call `start(configureAudioSession: false)`. After an interruption ends, the host calls `start` again. The player applies a fixed decay scaled by voice count; `velocity` 0–1 controls gain. Voices rotate when the count is exceeded.

If you already have an audio engine, call `let model = try PipaModel.load()` and `var voice = try model.makeVoice(string: .first, fret: 0)` outside the audio callback, then call `voice.renderSample()` frame by frame inside the 48 kHz callback until `voice.isFinished`. For offline use, call `try model.render(string: .first, fret: 0, seconds: 8)`. The output is the same mono signal used for audition; `StereoPCM` has identical left and right channels. Fade-out for offline extracts shorter than eight seconds is the caller's responsibility.

Four strings: 44 measured positions, 80 interpolated positions, 4 fret-25 extrapolations. The parameter pack fixes the B version's clear attack, amplitude envelope, the fourth string's fret-18 dual-mode vibration, and the tail fade, omitting the 20 ms alignment silence at the start of the audition files. Each note lasts at most 8 seconds. Version 2.0 synthesises with real-time oscillators; the old recording bank, dynamics samples, and experimental transposition APIs are removed. On upgrade, delete calls to `prepareRecordedFrettedPositions` and `prepareExperimentalFrets` and select positions directly by `fret`. External model files are bundled automatically by SwiftPM.

---

# ElectricPipaKit 2.0.0 · 清晰起音 B 版

iOS 17+、macOS 13+，Swift 5.9。解压后在 Xcode 的 File → Add Package Dependencies → Add Local 选择包含 Package.swift 的目录，把 ElectricPipaKit 加到 App target。升级时移除旧版同名依赖，保留本目录的 Sources 和 Resources。

在主线程持有播放器，初始化一次。页面准备时调用 prepare，用户拨弦时调用 pluck。

```swift
import ElectricPipaKit

@MainActor
final class Instrument {
    let player: PipaPlayer
    init() throws { player = try PipaPlayer(voiceCount: 8) }
    func prepare() async throws {
        try await player.prepare()
        try player.start()
    }
    func play() throws {
        try player.pluck(.fourth, fret: 24, velocity: 1)
    }
    func stop() { player.stop() }
}
```

弦号 first 最细，fourth 最粗。fret 按空弦以上半音计，0 空弦，1–6 相，7–31 对应品1–25。实体品号加 6。旧标签 low/mid/high 映射到 5/12/24。宿主管理音频会话时使用 start(configureAudioSession: false)。中断结束后由宿主重新 start。播放器按复音数倒数固定衰减，velocity 0–1 控制增益。超过复音数时轮换替换。

已有音频引擎可以在音频回调外调用 let model = try PipaModel.load() 和 var voice = try model.makeVoice(string: .first, fret: 0)，在 48 kHz 回调内逐帧调用 voice.renderSample() 直到 voice.isFinished。离线使用 try model.render(string: .first, fret: 0, seconds: 8)。输出与试听相同的单声道信号，StereoPCM 左右相同。短于八秒的离线截取由调用方处理末尾淡出。

四弦共 44 个实测位置、80 个插值位置、4 个品25外推位置。参数包固定了 B 版的清晰起音、振幅包络、第四弦品18的双频振动和末尾淡出，省略试听开头20毫秒对齐静音。每音最长8秒。2.0 使用实时振荡器合成，旧版录音库、力度样本和实验移调接口已移除。升级时删除 prepareRecordedFrettedPositions 和 prepareExperimentalFrets 调用，直接通过 fret 选位。外部模型文件由 SwiftPM 自动打包。
