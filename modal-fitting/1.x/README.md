# ElectricPipaKit 1.1.0

> This README is in English first, then Chinese.
> 本 README 英文在前、中文在后。

---

# ElectricPipaKit 1.1.0

## New in this version: twelve fretted-position long tails

Each of the four strings has three recorded positions — low, mid, high — and each position holds two long-tail samples (take01 and take03) that rotate automatically on repeated plucks. Call it like this:

```swift
let player = try PipaPlayer(voiceCount: 8)
try await player.prepare()                         // four open strings
try await player.prepareRecordedFrettedPositions() // twelve fretted positions
try player.start()                                  // start inside a user gesture
try player.pluck(.first)                            // open string
try player.pluck(.first, position: .low)            // low-position long tail
try player.pluck(.fourth, position: .high, velocity: 0.8)
```

`low` / `mid` / `high` are recording labels — **the exact fret number has not been confirmed**; do not bind them directly to frets 5/12/24. The resources are recorded take01/03 single-note samples with about 0.65 s of fade-out at the end; together with the open-string Swift synthesis model they form this version's timbre pack. `prepareRecordedFrettedPositions()` loads about 100 MB of decoded stereo PCM, so call it ahead of entering the playing page. Sources and SHA-256 are in `Resources/fretted-provenance.json`.

The original `PipaPlayer.pluck(_:fret:)` remains an experimental transposition of the open-string model and does not automatically use the recorded position samples; the new interface takes `position:`.

An iOS Pipa timbre pack integrable directly through Swift Package Manager. Open-string parameters are V3 for strings 1–3 and the V3.1 tail-corrected version for string 4; this version adds twelve fretted-position long-tail samples.

The open-string model is released within its original accepted scope. The fretted positions use the latest long-tail audition samples, but the exact fret number is unconfirmed; the default volume change is still linear gain. The dynamics candidate layer remains for audition comparison only; tremolo, string-bending and the full range have not been validated against recordings.

- iOS 17+ / macOS 13+; Swift tools 5.9+; no third-party dependencies, no network requests, no microphone permission.
- 48 kHz floating-point stereo synthesis; the player adapts to the device output sample rate via AVFoundation.
- Includes modal parameters, near-frequency beating, two-stage decay, first-string attack softening, stereo calibration and the fourth-string tail correction.
- Open strings come with a 1.5 s **programmatically synthesised residual layer** (one per string); fretted positions add recorded long-tail single-note samples. Raw capture files are not packaged directly.
- The eight optional dynamics candidate WAVs are the result of spectral shaping on the V3 synthesised sound, not raw recordings or a released timbre.

## Adding it in Xcode

1. Unzip the package and place the whole `ElectricPipaKit` folder near your project.
2. In Xcode choose **File → Add Package Dependencies… → Add Local…** and select that folder.
3. Add the `ElectricPipaKit` library product to your iOS app target (do not pick the command-line product `pipa-render`).
4. `import ElectricPipaKit` and call the APIs below.

Resources are bundled automatically by SwiftPM — **do not copy only the two `.swift` files and leave out Resources**. No Core ML or `.mlmodel` file is needed: this is a Swift DSP model.

## Shortest playable snippet

Hold the player on MainActor, prepare first, then start and pluck on a user tap:

```swift
import ElectricPipaKit

@MainActor
final class InstrumentController {
    private var player: PipaPlayer?

    func prepare() async throws {
        let player = try PipaPlayer(voiceCount: 8)
        try await player.prepare()  // synthesise and cache four open strings in the background
        self.player = player
    }

    func pluckFirstString() throws {
        guard let player else { return }
        if !player.isRunning { try player.start() }
        try player.pluck(.first, velocity: 1)
    }

    func stop() { player?.stop() }
}
```

The full SwiftUI example for open strings and long-tail positions is `Examples/PipaRecordedPositionsView.swift`; add it to your app target and present `PipaRecordedPositionsView()`. The old experimental scale view remains at `Examples/PipaDemoView.swift`.
To audition the candidate dynamics layer, use `PipaDemoView(experimentalDynamics: true)`.

`PipaPlayer.prepare()` synthesises and caches four 10-second stereo segments, about 15.4 MB of PCM, on a background task. The player has 8 voices by default and replaces the oldest on overflow; the mix gain is `1 / voiceCount`, leaving headroom for stacking. The playback cache fades out over its last 20 ms to avoid an end-of-cache jump, which does not affect the first 6 seconds of accepted audio. It pauses on interruption or audio-engine reconfiguration; the next explicit pluck restarts it, and old notes are not restored automatically.

To audition the dynamics candidates use `PipaPlayer(voiceCount: 8, experimentalDynamics: true)`. Velocity below 0.4 selects soft, 0.4 to below 0.75 medium, the rest loud; for each string only the layer that passed the third-take comparison uses a 5-second candidate WAV, the others fall back to V3. Velocity still controls final volume. The candidate audio fades out at the 5-second end, and there is no continuous interpolation between dynamics layers. This mode uses about 15 MB more PCM; decide whether to adopt it formally only after listening on real-device headphones and speakers.

The experimental scale example calls `try await player.prepareExperimentalFrets(maxFret: 12, seconds: 3)` after open-string preparation to pre-generate frets 1–12 for all four strings, then `try player.pluck(.first, fret: 7, velocity: 0.8)`. Fret 0 still uses the accepted open string and optional dynamics layer. Each fret buffer is 3 seconds, and 48 buffers take about 55 MB of PCM; the first open has extra waiting. The example page can audition open strings while preparing. Fretted notes are only transpositions of the open-string model and have not been calibrated against real fretted recordings.

The default `start()` sets `.playback` / `.mixWithOthers` and activates the AVAudioSession. If the host already has an audio session, configure it yourself and call `start(configureAudioSession: false)`. `stop()` does not deactivate a session shared with the host.

## String mapping: do not reverse it

| This pack | Actual string | Fitted pitch |
|---|---|---|
| `.first` / 1 | String 1, thinnest | about 221.44 Hz |
| `.second` / 2 | String 2 | 165.255 Hz |
| `.third` / 3 | String 3 | 147.19 Hz |
| `.fourth` / 4 | String 4, thickest | 110.585 Hz |

Get exact values from `model.openFrequency(for:)`. In the old `PipaSynth` in this repository, index `0` is the thickest string, mapped as:

```swift
let string = PipaStringNumber(rawValue: 4 - oldStringIndex)!
try player.pluck(string)
```

Check the old index is in `0...3` first. The old engine's open-string table is about an octave above this recording batch; this pack uses the actually fitted frequencies and does not automatically modify the host's note/position table. Stop the old engine from sounding when integrating this player, to avoid two engines overlapping.

## Host already has an audio engine

You can use the offline-render API to produce an `AVAudioPCMBuffer` and hand it to your own AVAudioPlayerNode:

```swift
let model = try PipaModel.load()
let pcm = try await Task.detached {
    try model.render(string: .fourth, seconds: 6)
}.value
let buffer = try pcm.makeAudioBuffer()
// Schedule buffer onto a connected AVAudioPlayerNode from the host's control thread.
```

To explore fretted notes:

```swift
let pcm = try model.render(
    string: .first,
    seconds: 4,
    velocity: 0.8,
    experimentalSemitones: 7
)
```

Transposition only scales modal frequencies and drops modes past Nyquist; decay and the residual layer still come from the open string. **It is not the fitted timbre of a real fret 7.** `PipaPlayer` caches only the four accepted open strings by default; requested fretted notes are cached after `prepareExperimentalFrets`. Do not pre-render the whole range at once.

`makeVoice(...)` / `PipaVoice.renderSample()` are also provided for a custom renderer. A Voice is fixed at 48 kHz and its mutable state must be owned by a single thread; do not copy shared state while playing. **Resource loading, makeVoice, render and makeAudioBuffer must not run inside the real-time callback.** Build instances outside the callback and schedule via a host-safe event mechanism; if the hardware is not 48 kHz, use AVFoundation conversion or host resampling rather than pulling this kernel at another rate.

## Validation and limits

`Tests/` checks Swift numerical consistency against sample points exported from an independent Python acceptance model, and checks voice independence, dynamics gain, decay stability, parameter validation and audio buffers. Full comparison results are in `VALIDATION.md`.

Model output in the pack uses the gain calibration from accepted audition; single notes are neither clipped nor AGC'd, so a custom mixer must leave headroom for polyphony and experimental transposition. The supplied player has voice headroom, but this pack has not been accepted on a real iPhone for interruption/route changes, latency or performance. In the current Xcode project the Debug entry is this pack's experimental audition page; the Release entry is still the original playing view using `Core/PipaSynth.swift`.

Development validation repeatedly reused take 3; the model is not a final generalisation claim on an independent new recording. The bundled provenance.json records the acceptance files and parameter hashes for later version tracking.

## Local tests

Use the full Xcode toolchain (a standalone Command Line Tools install may lack XCTest):

```sh
swift test -c release
swift run -c release pipa-render 4 6 /tmp/pipa4.f32
```

The second command outputs raw audio — 48 kHz, little-endian Float32, interleaved left/right — for numerical checks, not a WAV file.

---

# ElectricPipaKit 1.1.0

## 本版新增：十二个按弦把位长尾

四根弦各有低／中／高三个实录把位，每个把位包含 take01、take03 两个长尾样本，重复拨弦时自动轮替。调用方式：

```swift
let player = try PipaPlayer(voiceCount: 8)
try await player.prepare()                         // 四根空弦
try await player.prepareRecordedFrettedPositions() // 十二个按弦把位
try player.start()                                  // 用户手势内启动
try player.pluck(.first)                            // 空弦
try player.pluck(.first, position: .low)            // 低把位长尾
try player.pluck(.fourth, position: .high, velocity: 0.8)
```

`low`／`mid`／`high` 是录音标签，**没有确认具体品号**；请勿把它们直接绑定为第 5／12／24 品。资源为实录 take01/03 单音样本，末尾有约 0.65 秒淡出；它们与空弦 Swift 合成模型共同组成此版音色包。`prepareRecordedFrettedPositions()` 会额外加载约 100 MB 的解码后立体声 PCM，应在进入演奏页时提前调用。来源和 SHA-256 见 `Resources/fretted-provenance.json`。

原有 `PipaPlayer.pluck(_:fret:)` 仍是实验性的空弦模型移调，不会自动使用实录把位样本；新接口按 `position:` 调用。

可直接通过 Swift Package Manager 集成的 iOS 琵琶音色包。空弦参数为第一至第三弦 V3、第四弦 V3.1 尾音修正版；本版增加十二个按弦把位长尾样本。

空弦模型仍按原验收范围发布。按弦把位采用最新长尾试听样本，但未确认精确品号；默认音量变化仍为线性增益。力度候选层仍仅供试听比较；轮指、推拉弦及完整音域未经过录音验收。

- iOS 17+ / macOS 13+；Swift tools 5.9+；无第三方依赖、无网络请求、无需麦克风权限。
- 48 kHz 浮点双声道合成；播放器由 AVFoundation 适配设备输出采样率。
- 包含模态参数、近邻频率拍频、双阶段衰减、第一弦起音柔化、双声道校准、第四弦长尾修正。
- 空弦附带 1.5 秒的**程序合成残余层**（每弦一份）；按弦把位另附实录长尾单音样本。原始采集文件未直接打包。
- 可选的八段力度候选 WAV 是对 V3 合成音做频谱塑形后的实验结果，并非原始录音或已发布音色。

## Xcode 接入

1. 解压本包，将整个 `ElectricPipaKit` 文件夹放在项目附近。
2. 在 Xcode 的 **File → Add Package Dependencies… → Add Local…** 中选中这个文件夹。
3. 将 `ElectricPipaKit` library 产品添加到 iOS App target（不要选择命令行产品 `pipa-render`）。
4. `import ElectricPipaKit`，调用下面的接口。

资源通过 SwiftPM 自动打包，**不要只复制两个 .swift 文件而漏掉 Resources**。不需要 Core ML 或 `.mlmodel` 文件：这是 Swift DSP 模型。

## 最短播放代码

在 MainActor 上持有播放器，先准备，再由用户点击启动并拨弦：

```swift
import ElectricPipaKit

@MainActor
final class InstrumentController {
    private var player: PipaPlayer?

    func prepare() async throws {
        let player = try PipaPlayer(voiceCount: 8)
        try await player.prepare()  // 后台合成四根空弦并缓存
        self.player = player
    }

    func pluckFirstString() throws {
        guard let player else { return }
        if !player.isRunning { try player.start() }
        try player.pluck(.first, velocity: 1)
    }

    func stop() { player?.stop() }
}
```

新版空弦与长尾把位的完整 SwiftUI 示例在 `Examples/PipaRecordedPositionsView.swift`；将它加入 App target 并显示 `PipaRecordedPositionsView()`。旧实验音阶界面仍在 `Examples/PipaDemoView.swift`。
试听候选层可改为 `PipaDemoView(experimentalDynamics: true)`。

`PipaPlayer.prepare()` 合成并缓存四段 10 秒立体声，约 15.4 MB PCM，运行在后台任务中。播放器默认 8 个复音节点，溢出时替换最早的节点；混音总增益为 `1 / voiceCount`，预留叠奏余量。播放缓存最后 20 ms 淡出以避免缓存结束的跳变，不影响前 6 秒验收音频。中断或音频引擎重配置后暂停，下次显式拨弦可重新启动；不自动恢复旧音符。

试听力度候选时使用 `PipaPlayer(voiceCount: 8, experimentalDynamics: true)`。力度低于 0.4 选弱、0.4 至低于 0.75 选中、其余选强；每弦只对通过同批第三次录音比较的层使用 5 秒候选 WAV，其他层回退 V3。力度仍控制最终音量。候选音频在 5 秒末端淡出，目前没有力度层之间的连续插值。此模式额外占用约 15 MB PCM，需在真机耳机和扬声器上试听后决定是否正式采用。

实验音阶示例在空弦准备后调用 `try await player.prepareExperimentalFrets(maxFret: 12, seconds: 3)`，预生成四根弦的第 1–12 品；随后可调用 `try player.pluck(.first, fret: 7, velocity: 0.8)`。第 0 品仍走已验收空弦及可选力度候选层。每个按品缓冲区是 3 秒，48 个按品缓冲区约占 55 MB PCM；首次打开会有额外等待。示例页可在准备时先试听空弦。按品音只是空弦模型移调，尚未用实琴按品录音校准。

默认 `start()` 设置 `.playback` / `.mixWithOthers` 并激活 AVAudioSession。宿主已有音频会话时先自行配置，再调用 `start(configureAudioSession: false)`。`stop()` 不停用宿主共享的 AVAudioSession。

## 弦号映射：不要反接

| 本包 | 实际弦 | 拟合音高 |
| --- | --- | --- |
| `.first` / 1 | 第一弦，最细 | 约 221.44 Hz |
| `.second` / 2 | 第二弦 | 165.255 Hz |
| `.third` / 3 | 第三弦 | 147.19 Hz |
| `.fourth` / 4 | 第四弦，最粗 | 110.585 Hz |

精确值通过 `model.openFrequency(for:)` 获取。本仓库旧 `PipaSynth` 的索引 `0` 是最粗弦，映射为：

```swift
let string = PipaStringNumber(rawValue: 4 - oldStringIndex)!
try player.pluck(string)
```

旧索引需先检查在 `0...3`。旧引擎的空弦表比这批录音约高一个八度；本包使用实际拟合频率，不会自动修改宿主的音名／音位表。接入本包播放器时停止旧引擎发声，避免两个引擎叠音。

## 宿主已有音频引擎

可以使用离线渲染接口生成 `AVAudioPCMBuffer`，交给自己的 AVAudioPlayerNode：

```swift
let model = try PipaModel.load()
let pcm = try await Task.detached {
    try model.render(string: .fourth, seconds: 6)
}.value
let buffer = try pcm.makeAudioBuffer()
// 在宿主控制线程调度 buffer 到连接好的 AVAudioPlayerNode。
```

如需探索按弦音：

```swift
let pcm = try model.render(
    string: .first,
    seconds: 4,
    velocity: 0.8,
    experimentalSemitones: 7
)
```

移调只缩放模态频率、丢弃越过 Nyquist 的模态，衰减和残余层仍来自空弦。**不等于已拟合的第七品实琴音色**。`PipaPlayer` 默认只缓存四根已验收空弦，调用 `prepareExperimentalFrets` 后才会缓存所请求的按品音；不宜一次预渲染全音域。

也提供 `makeVoice(...)` / `PipaVoice.renderSample()` 用于自建渲染器。Voice 固定 48 kHz、可变状态须由单一线程持有；不要边播放边复制共享。**资源加载、makeVoice、render、makeAudioBuffer 都不能放进实时回调**。应在回调之外预建实例，通过宿主安全事件机制调度；如果硬件不是 48 kHz，使用 AVFoundation 转换或宿主重采样，不要直接以另一采样率拉取本内核。

## 验证与限制

`Tests/` 使用从独立 Python 验收模型导出的采样点检验 Swift 数值一致性，并检查声部独立、力度增益、衰减稳定性、参数校验和音频缓冲区。完整对比结果见 `VALIDATION.md`。

包内的模型输出使用验收试听的增益标定，单音输出不做削波或 AGC；自建混音器须为多声部和实验移调预留余量。现成播放器有复音余量，但此包尚未经过实际 iPhone 的中断／路由切换、延迟及性能验收。当前 Xcode 工程的 Debug 入口是本包的实验试听页；Release 入口仍是使用 `Core/PipaSynth.swift` 的原演奏界面。

开发验证曾重复使用第三段录音；模型不是独立新录音上的最终泛化结论。包内 provenance.json 记录验收文件和参数哈希，便于后续版本追踪。

## 本地测试

使用完整 Xcode 工具链（Command Line Tools 单独安装可能缺少 XCTest）：

```sh
swift test -c release
swift run -c release pipa-render 4 6 /tmp/pipa4.f32
```

第二条输出 48 kHz、Float32 小端、左右交错的原始音频，用于数值检查，不是 WAV 文件。
