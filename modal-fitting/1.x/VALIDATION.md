# Validation Record — 2026-11-18

> This document is in English first, then Chinese.
> 本文档英文在前、中文在后。

---

# Validation Record — 2026-11-18

The first half records validation of the 1.0.0 open-string model; the 1.1.0 additions are at the end.

## Executed

- Swift Package release build and macOS XCTest: 3 tests all passed, 0 failures.
- iOS ARM64 library cross-compilation passed: deployment target iOS 17, iPhoneOS 26.5 SDK.
- `Examples/PipaDemoView.swift` type-checked for iOS ARM64 / iOS 17.
- Four strings, 6 seconds each, 288,000 samples per channel, compared in full against the final accepted 24-bit WAV.
- Per-string independent Python golden-sample checks passed; 12-second decay stable, output finite; voice independence and dynamics gain relationship passed.
- Buffer conversion, tail fade-out and invalid-parameter checks passed.

## Full numerical comparison

| String | Max absolute error | RMS error | Output peak |
| --- | ---: | ---: | ---: |
| 1 | 5.960e-08 | 3.442e-08 | 0.770425 |
| 2 | 5.960e-08 | 3.448e-08 | 0.695364 |
| 3 | 6.030e-08 | 3.444e-08 | 0.787043 |
| 4 | 6.147e-08 | 3.442e-08 | 0.807610 |

The error includes the 24-bit quantisation of the accepted WAV and is on the order of half a PCM least significant bit. No refitting or change to the accepted timbre was made. The player's default mixing headroom lowers the overall playback level without changing the individual voice timbre.

## Device-level validation not completed

I have not yet measured speaker/headphone playback, latency, continuous tremolo, background behaviour, audio interruptions or route changes on a real iPhone/iPad. The code handles pausing and restarting on the next pluck, but that is not device-level acceptance. Experimental transposition and multi-dynamics timbres have not been validated against new instrument recordings.

## 2026-12-09 dynamics candidate layer

Of the 12 string-and-dynamics combinations in `Recordings/fit-v3-dynamics/report.json`, 8 lowered the normalised spectral distance on the third take of the same recording session; 4 reverted to V3. The 8 accepted candidate WAVs were packaged as optional resources for `PipaPlayer(experimentalDynamics: true)`; the default playback path is unchanged. Resource-loading tests passed; the original-model golden tests also passed. This comparison covers only the same session — there is no independent-session test or subjective listening conclusion, so it is not a formal timbre acceptance.

## Resources

The modal part is computed by Swift recursion. The synthetic residual layer is a deterministic generation from the same accepted model, saved as the first 1.5 seconds in stereo Float32; the truncated part is below the numerical validation threshold. This resource is not a raw recording I made. Its source, gain and SHA-256 are in `Sources/ElectricPipaKit/Resources/provenance.json`.

## 1.1.0: twelve fretted-position long tails

- Four strings × low/mid/high × take01/03, 24 recorded long-tail WAVs; the packaged resources are byte-identical to the source files in `Recordings/fit-fretted-tails-20261209/bank` and `Recordings/fit-s3-s4-long-tails-20261209/bank`.
- All resources are 48 kHz, stereo; SwiftPM tests read all 24 files and verify their frame counts; all 5 XCTests passed.
- Xcode iOS Simulator Debug build passed. I have not yet run listening, latency, memory-pressure or interruption tests on a real iPhone/iPad.
- `fretted-provenance.json` records per-file SHA-256. The recordings are labelled only low/mid/high; the exact fret cannot be confirmed. The corresponding +5/+12/+24 semitones are for listening comparison only, not the app's fret mapping.

---

# 验证记录 — 2026-11-18

本文件前半部分记录 1.0.0 空弦模型验证；1.1.0 的新增验证见末尾。

## 已执行

- Swift Package release 构建及 macOS XCTest：3 个测试全部通过，0 失败。
- iOS ARM64 library 交叉编译通过：deployment target iOS 17，iPhoneOS 26.5 SDK。
- `Examples/PipaDemoView.swift` 以 iOS ARM64 / iOS 17 目标类型检查通过。
- 四弦各 6 秒、每声道 288000 点，与最终验收 24-bit WAV 全量对比通过。
- 逐弦独立 Python golden sample 检验通过；12 秒衰减稳定、输出有限；声部独立和力度增益关系通过。
- 缓冲区转换、结尾淡出和非法参数检查通过。

## 全量数值对比

| 弦 | 最大绝对误差 | RMS 误差 | 输出峰值 |
| --- | --- | --- | ---: |
| 1 | 5.960e-08 | 3.442e-08 | 0.770425 |
| 2 | 5.960e-08 | 3.448e-08 | 0.695364 |
| 3 | 6.030e-08 | 3.444e-08 | 0.787043 |
| 4 | 6.147e-08 | 3.442e-08 | 0.807610 |

误差包含验收 WAV 的 24-bit 量化，与约半个 PCM 最低有效位同量级。未重新拟合或改变已验收音色。播放器默认混音余量会整体降低播放电平，不改变单声部音色。

## 未完成的设备级验证

尚未在真实 iPhone/iPad 上实测扬声器／耳机播放、延迟、连续轮指、后台、音频中断或路由切换；代码中包含暂停及下次拨弦重启处理，但这不等于设备端验收。实验移调和多力度音色未经新的实琴录音验证。

## 2026-12-09 力度候选层

`Recordings/fit-v3-dynamics/report.json` 中 12 个弦与力度组合，有 8 个在同一录音场次的第三次弹奏上降低了归一化频谱距离；4 个回退 V3。通过的 8 段候选 WAV 已作为 `PipaPlayer(experimentalDynamics: true)` 的可选资源打包，默认播放路径不变。资源读取测试通过；原版模型 golden 测试也通过。此比较只覆盖同场次录音，尚无独立场次测试和主观试听结论，不作为正式音色验收。

## 资源说明

模态部分为 Swift 递推计算。合成残余层取自同一验收模型的确定性生成结果，以双声道 Float32 保存前 1.5 秒；截去的部分低于数值验证阈值。该资源不是我录的原始录音。资源来源、增益和 SHA-256 位于 `Sources/ElectricPipaKit/Resources/provenance.json`。

## 1.1.0：十二个按弦把位长尾

- 四根弦 × 低／中／高三个把位 × take01/03，共 24 个实录长尾 WAV；打包资源与 `Recordings/fit-fretted-tails-20261209/bank`、`Recordings/fit-s3-s4-long-tails-20261209/bank` 的源文件逐字节一致。
- 全部资源为 48 kHz、双声道，SwiftPM 测试读取全部 24 个文件并验证帧数；5 项 XCTest 全部通过。
- Xcode iOS Simulator Debug 目标构建通过。尚未在真实 iPhone/iPad 上进行听感、延迟、内存压力及中断测试。
- `fretted-provenance.json` 记录逐文件 SHA-256。录音只标低／中／高，不能确认具体品号；对应约 +5／+12／+24 半音仅用于试听对照，不作为 App 的品号映射。
