# ElectricPipa-Modal

> This README is in English first, then Chinese.
> 本 README 英文在前、中文在后。

---

# ElectricPipa-Modal

A collection of my work on **reproducing the Pipa sound from measured modal data**: two fitted SwiftPM kits (generations 1.x and 2.0.0), the follow-up attack-enhancement experiments built on the 2.0.0 kit, and the diagnostic refinement of the 44-anchor recorded playback bank. All audio work — recording, splitting, fitting and improvement — was done by me. This repository holds the **kits, the fitting scripts, the method, the criteria, the experiment artefacts and the negative results**. It does not contain the iOS app code or the raw recordings.

## How the repositories fit together

| Repository | Role | Boundary |
|---|---|---|
| [ElectricPipa](https://github.com/ZehuiWU2009/ElectricPipa) | The iOS app, its real-time waveguide and modal engines, and the 3DGS viewer | Since v2.25 (2026-12-20) it ships the 2.0.0 kit (`clean.json`) and the fixed-parameter `final6` layers; since v2.33 all 128 positions carry a `final6` attack layer, 44 measured plus 84 interpolated from adjacent anchors. The 44 cleaned stage-3 takes stayed on by default from v2.26 to v2.33, stretched onto every fret between v2.28 and v2.31 and then restricted to the 44 measured anchors at v2.32; since v2.34 the recorded switch is off by default so all 128 positions play one continuous fitted voice, with the takes bundled for A/B listening. The waveguide model is the separate sound-picker option. The 1.x kit stays here as the method record |
| [ElectricPipa-Recordings](https://github.com/ZehuiWU2009/ElectricPipa-Recordings) | The measurement source: 265 cut wav files in three stages, CC BY 4.0 | Stage 3 (ZOOM0041–0046) is the shared input for the 2.0.0 fit and the experiments here; the dataset is not modified |
| [ElectricPipa-Scan](https://github.com/ZehuiWU2009/ElectricPipa-Scan) | The 3D Gaussian splat and its capture material for the app's viewing page | Visual only, unrelated to the sound work in this repository |
| ElectricPipa-Modal (this repository) | My two fitted kits plus the attack experiments | Research and reference artefacts only; no app code, no raw recordings |

Since v2.25 (2026-12-20) the app ships the 2.0.0 kit — `clean.json` is bundled unchanged (SHA-256 18d42c83…) — together with the fixed-parameter `final6` result, which covers all 128 notes since v2.33. The 1.x kit and the rejected experiments remain here as the method record, and this repository is not modified by the app.

## What is in here

```
README.md                          this file
modal-fitting/
  1.x/                             ElectricPipaKit 1.1.0 — open strings + 12 recorded fretted long tails
    README.md / VALIDATION.md      integration guide and validation record
  2.0.0/                           ElectricPipaKit 2.0.0 — clear-attack B version, 128 positions from clean.json
    README.md                      integration guide
    ElectricPipaKit-Fitting-Report-20261219.md   both generations: data, method, results, V2.1 experiments
    ElectricPipaKit-2.0.0-FitScripts/           14 fitting scripts, Fitting-Methods.md, reproduce.py
attack-enhancement/                attack enhancement built on the 2.0.0 kit
  README.md / docs/method.md       overview and full method
  scripts/ data/ params/ results/  prototype chain and artefacts
  audio/                           shipped listening comparisons (10 wav)
recorded-playback-refinement/       the 44-anchor recorded bank shipped by the app
  method.md                        v2.27–v2.31 diagnosis, criteria, corrections, negative results and the §7 full-range v2.31/v2.34 comparison
```

- **modal-fitting/1.x** — the first generation. Four open strings fitted from the November pilot, plus twelve recorded fretted long tails in 1.1.0. Uses recorded samples and experimental transposition; stereo.
- **modal-fitting/2.0.0** — the second generation. 44 measured anchors, 80 interpolated and 4 extrapolated positions drive 128 real-time oscillators from a single ~3.5 MB `clean.json`. No audio files, no dependence on a recording bank; mono. This is the subject of the experiments below.
- **attack-enhancement/** — an offline post-processing chain that extracts the residual (recording minus sine reconstruction) from stage-3 takes, aligns its pitch and overlays it back onto the V2.0 output. The fixed-parameter prototype is `final6`; a 9 KB parameterised route is also evaluated. Includes the 44-note anchor-quality criteria, the parameterisation study and the negative results.
- **recorded-playback-refinement/** — the path where real stage-3 takes are played directly in the app, at the nearest anchor between v2.28 and v2.31 and only at the 44 measured anchors from v2.32. Records the v2.27–v2.31 diagnosis and fixes (hum, sample-rate compensation, levelling, take selection, neighbour substitution and zero-phase harmonic seam unification), the rejected alternatives, the evidence limits, and §7's full 128-position comparison against the fitted voice that became the default at v2.34.

### Chronological progression and two runtime signal paths

`modal-fitting/` came first: the 1.x kit used recorded samples with experimental transposition, and the 2.0.0 kit fitted the 44 stage-3 anchors into `clean.json` covering all 128 positions. `attack-enhancement/` followed on the 2.0.0 kit, extracting a measured pick-transient residual from the same stage-3 takes and shipping the fixed-parameter `final6` layers in the app at v2.25; at v2.33 the 84 positions without a measured residual were filled by pitch-aligned interpolation of adjacent anchor residuals, so all 128 notes now carry a pick transient. `recorded-playback-refinement/` came last: from v2.26 the app's 2.0 modal voice played cleaned takes by default. Between v2.28 and v2.31 the 44-take stage-3 bank covered every fret by nearest-anchor extrapolation; v2.32 restored recorded playback to the 44 measured anchors only, with the other 84 positions using their own fitted 2.0.0 recipe, and v2.34 turned the recorded switch off by default so all 128 positions share the fitted voice while the 44 takes stay bundled as an optional A/B switch. v2.27–v2.31 is the diagnostic cycle for that recorded branch. It was built on the earlier work rather than beside it: `Scripts/export_stage3_notes.py` levels every recorded anchor against `MODEL_RMS`, the per-anchor RMS measured from `PipaKitSynth` at default velocity and masterGain, so switching between the model and the recordings produces no loudness step; and the 44-anchor quality criteria established during the attack experiments (which anchors lose their fundamental, which takes are clean) carried over into take selection and neighbour substitution. The three directories therefore form one chronological line of work on the same ZOOM0041–0046 recordings.

Inside `PipaKitSynth`, the recorded player and the fitted model share one render loop and one master gain. Since v2.34 the recorded switch is off by default, so all 128 positions play the fitted voice with its `final6` layer, which is measured on the 44 anchors and interpolated on the other 84. With the switch on, the 44 measured anchors play their cleaned takes and the other 84 positions play their own fitted 2.0.0 recipe plus the interpolated `final6` layer; if the recordings have not finished loading, the fitted voice answers. The choice was checked on both complete 128-position paths rendered through the real Swift kernels: nearest-anchor extrapolation stretches 84 positions by 5.61% median up to 12.25% and raises the harmonic-shape distance between adjacent frets to 0.422 median at the 40 anchor switches, while the fitted voice keeps all 124 adjacent pairs at 0.141 median and 0.330 p95, with 0 ms onset latency and 0.01 cents median pitch error. The waveguide model is the other option in the sound picker. Recorded and fitted notes are chosen by position inside the same engine rather than cascaded. The v2.27–v2.31 work did not change the fitted kit or the attack layer. Full diagnostics and the metric table: `recorded-playback-refinement/method.md` §7; attack experiments: `attack-enhancement/docs/method.md`.

### Playback paths and shared foundation

Both voices draw on the same stage-3 recordings and the same engine loop. At runtime they are alternatives selected by position inside `PipaKitSynth`, not cascaded stages.

```mermaid
flowchart TB
    subgraph SHARED ["Shared foundation"]
        SRC["stage3 recordings ZOOM0041–0046<br/>4 strings × 11 frets = 44 measured anchors"]
        CAL["MODEL_RMS per-anchor level table<br/>44-anchor quality criteria"]
        ENG["PipaKitSynth render loop<br/>sympathetic resonators · masterGain = 0.5<br/>AVAudioSourceNode → 48 kHz output"]
    end
    subgraph A ["A · Recorded takes + nearest-anchor extrapolation (v2.31, switch on)"]
        A1["export_stage3_notes.py<br/>high-pass, levelling, take swap, seam unification"]
        A2["44 cleaned WAV files<br/>11 frets × 4 strings, bundled"]
        A3["nearestFret + pitch stretch<br/>128 positions take the nearest anchor"]
        A4["PipaRecordedPlayer<br/>Catmull-Rom, 8 voices"]
    end
    subgraph B ["B · Fitted modes + final6 attack (v2.33 / v2.34 default)"]
        B1["modal-fitting/2.0.0<br/>clean.json, 128 positions"]
        B2["final6 measured residuals<br/>take − sine reconstruction, 44 anchors"]
        B3["extend_attack_layer_128.py<br/>84 interpolated → 128 layers"]
        B4["PipaKitVoice per note<br/>17–30 sines + attack residual"]
    end
    SRC --> A1
    SRC --> B1
    SRC --> B2
    CAL --> A1
    CAL --> B2
    A1 --> A2
    A2 --> A3
    A3 --> A4
    B1 --> B4
    B2 --> B3
    B3 --> B4
    A4 -->|"A active: B silent"| ENG
    B4 -->|"B active: A silent"| ENG
```

| Path | Stage | Key file |
| --- | --- | --- |
| A | Offline cleaning and levelling | `Scripts/export_stage3_notes.py` in ElectricPipa |
| A | Bundled takes | `Core/RecordedNotes/` and `stage3-notes-manifest.json` |
| A | Runtime playback | `Core/PipaRecordedNotes.swift`, `Core/PipaRecordedPlayer.swift` |
| B | Fitted mode pack | `modal-fitting/2.0.0/` here, `Core/KitResources/clean.json` in ElectricPipa |
| B | Measured and interpolated attack layers | `attack-enhancement/` here, `Core/KitResources/attack.json` and `attack-residuals.bin` |
| B | Runtime synthesis | `Core/PipaKitVoice.swift`, `Core/PipaKitSynth.swift` |
| Shared | Render loop, sympathetic resonators, master gain | `Core/PipaKitSynth.swift` |

## Reproduction and resource notes

The fitting side is reproducible: `reproduce.py` under `modal-fitting/2.0.0/ElectricPipaKit-2.0.0-FitScripts/` regenerates `clean.json` byte-for-byte from the archived parameters (128/128, SHA-256 18d42c83…). Recomputing from the recordings requires the stage-3 split files from `ElectricPipa-Recordings`.

The audio resources of kit 1.x (32 wav, the `Dynamics/` and `Fretted/` folders) are **not shipped** here because they are derived from the recordings in `ElectricPipa-Recordings`; the sources and SHA-256 are recorded in `modal-fitting/1.x/Sources/ElectricPipaKit/Resources/fretted-provenance.json` and `provenance.json`. In `attack-enhancement/`, only the two three-way comparison folders are shipped; `notes_AB` and `clean_substitute` can be regenerated from stage 3 with the scripts.

## Status and limits

- The 1.x kit is not in the app. Since v2.25 the app ships the 2.0.0 kit and the fixed-parameter `final6` attack layers; since v2.33 all 128 positions carry a `final6` layer, 44 measured plus 84 interpolated from adjacent anchors. The 44 cleaned WAV files went through the v2.27–v2.31 refinement and stay bundled as an optional recorded switch, off by default since v2.34; at v2.32 recorded playback was narrowed from nearest-anchor extrapolation to the 44 measured anchors only. The parameterised route is not shipped.
- All listening judgements come from a single listener with no blind ABX test — the main methodological limitation.
- The 84 interpolated notes have no recordings of their own; metrics on the 44 measured positions cannot be extrapolated to them, and their `final6` layers are adjacent-anchor interpolations rather than measured residuals.
- This repository is saved as the methodological basis for a paper; the paper is not written.

---

# ElectricPipa-Modal

我用**实测模态复现琵琶声**的工作集合：两代拟合出来的 SwiftPM 套件（1.x 与 2.0.0）、基于 2.0.0 套件做的起音增强实验，以及 44 锚点实录音色的诊断与修正。录音、切分、拟合、改进这些音频工作都是我一个人做的。本库保存的是**套件、拟合脚本、方法、判据、实验产物与负面结果**，不含 iOS App 工程代码，也不含原始录音。

## 各仓库之间的关系

| 仓库 | 定位 | 边界 |
|---|---|---|
| [ElectricPipa](https://github.com/ZehuiWU2009/ElectricPipa) | iOS App、实时波导与模态内核、三维泼溅观琴页 | 自 v2.25（2026-12-20）起随包携带 2.0.0 套件（`clean.json`）与固定参数的 final6 层；自 v2.33 起全部 128 个音位都有 final6 起音层，其中 44 个实测、84 个由相邻锚点插值；44 段清洗后的阶段三录音从 v2.26 到 v2.33 默认打开，v2.28 至 v2.31 曾就近拉伸覆盖所有品位，v2.32 收回到 44 个实测锚点；自 v2.34 起录音开关默认关闭，128 个音位统一走拟合音色，44 段录音仍随包用于 A/B 对比；音色选择器里的另一项是波导模型。1.x 套件留在本库作为方法记录 |
| [ElectricPipa-Recordings](https://github.com/ZehuiWU2009/ElectricPipa-Recordings) | 实测来源：265 个切分 wav、三个阶段，CC BY 4.0 | 阶段三（ZOOM0041–0046）是 2.0.0 拟合与本库实验的共同输入；不改动数据集 |
| [ElectricPipa-Scan](https://github.com/ZehuiWU2009/ElectricPipa-Scan) | App 观琴页用的三维高斯泼溅及其拍摄素材 | 纯视觉，与本库的声音工作无关 |
| ElectricPipa-Modal（本仓库） | 我的两代拟合套件加上起音实验 | 只放研究与参考资料；不含 App 代码、不含原始录音 |

自 v2.25（2026-12-20）起，App 随包携带 2.0.0 套件——`clean.json` 原样打包（SHA-256 18d42c83…）——以及固定参数的 `final6` 层，该层自 v2.33 起覆盖全部 128 个音位。1.x 套件与被否掉的实验留在本库作为方法记录，本库不因 App 而改动。

## 目录内容

```
README.md                          本文件
modal-fitting/
  1.x/                             ElectricPipaKit 1.1.0 —— 空弦 + 12 组实录按弦长尾
    README.md / VALIDATION.md      接入说明与验证记录
  2.0.0/                           ElectricPipaKit 2.0.0 —— 清晰起音 B 版，clean.json 驱动 128 音位
    README.md                      接入说明
    ElectricPipaKit-Fitting-Report-20261219.md  两代的数据、方法、结果与 V2.1 实验
    ElectricPipaKit-2.0.0-FitScripts/           14 份拟合脚本、Fitting-Methods.md、reproduce.py
attack-enhancement/                基于 2.0.0 套件的起音增强
  README.md / docs/method.md       总览与完整方法
  scripts/ data/ params/ results/  原型链路与产物
  audio/                           随库发布的试听对比（10 个 wav）
recorded-playback-refinement/      App 随包发布的 44 锚点实录音色
  method.md                        v2.27–v2.31 的诊断、判据、修正、负面结果，以及第 7 节 v2.31/v2.34 全音域对照
```

- **modal-fitting/1.x** —— 第一代。四根空弦由 11 月试录拟合，1.1.0 增加十二组实录按弦长尾。使用实录样本与实验性移调；立体声。
- **modal-fitting/2.0.0** —— 第二代。44 个实测锚点、80 个插值、4 个外推音位，由一个约 3.5 MB 的 `clean.json` 驱动 128 个实时振荡器。无音频文件、不依赖录音库；单声道。这是下面实验的研究对象。
- **attack-enhancement/** —— 一条离线后处理链路：从阶段三录音提取"录音 − 正弦重建"的残差，经音高对齐后叠加回 V2.0 输出。固定参数的原型为 `final6`；另评估了一条 9 KB 的参数化路线。包含 44 音锚点质量判据、参数化研究与负面结果。
- **recorded-playback-refinement/** —— App 内直接播放阶段三真琴录音的分支：v2.28 至 v2.31 取就近锚点，v2.32 起只在 44 个实测锚点播实录。记录 v2.27–v2.31 的诊断与修正（嗡声、采样率补偿、电平校平、take 选择、相邻锚点替代、零相位谐波接缝统一）、被否方案、证据边界，以及第 7 节与 v2.34 默认拟合音色的全 128 音位对照。

### 研究演进的先后与运行时的两条信号路径

`modal-fitting/` 在前：1.x 套件使用实录样本与实验性移调，2.0.0 套件则由 44 个阶段三锚点拟合出覆盖全部 128 音位的 `clean.json`。随后是 `attack-enhancement/`：以 2.0.0 套件为对象，从同一批阶段三录音提取拨片瞬态残差，v2.25 把固定参数的 `final6` 层放进 App；v2.33 对没有实测残差的 84 个音位用相邻锚点残差做音高对齐插值，使 128 个音位都有拨片起音。最后是 `recorded-playback-refinement/`：自 v2.26 起，App 的 2.0 模态音色默认播放清洗后的阶段三录音；v2.28 至 v2.31 期间，44 段阶段三录音按最近锚点外推覆盖全部品位；v2.32 改回只在这 44 个锚点播实录，其余 84 个音位走各自的 2.0.0 拟合配方；v2.34 又默认关掉录音开关，让 128 个音位统一走拟合音色，44 段录音留作可选的 A/B 对比。v2.27–v2.31 就是这条实录分支的诊断修正周期。它不是在前人成果之外另起一条线，而是建立在前面的工作之上：`Scripts/export_stage3_notes.py` 用 `MODEL_RMS` 给每段录音校平，这张表是 `PipaKitSynth` 在默认力度与 masterGain 下逐锚点实测的 RMS，为的是切换模型与实录时音量不断层；起音实验阶段建立的 44 锚点质量判据，也就是哪些锚点丢基频、哪些 take 干净，也直接沿用到 take 选择与相邻锚点替代。三个目录因此是一条先后承接的研究线，共用同一批 ZOOM0041–0046 录音。

运行时，实录播放器与拟合模型挂在 `PipaKitSynth` 的同一渲染循环和 masterGain 内：自 v2.34 起「按弦用实测录音」默认关闭，全部 128 个音位走拟合音色与 `final6` 层，其中 44 个为实测残差、84 个为相邻锚点插值。打开开关时，44 个实测锚点播清洗后的录音，其余 84 个音位播各自的 2.0.0 拟合配方并叠加插值得到的 `final6` 起音层；录音尚未读完时仍由拟合音色作答。用真实 Swift 内核把两条完整 128 音位路径都渲染出来比较：就近锚点外推把 84 个音位拉伸了中位 5.61%、最大 12.25%，40 处换锚点的相邻品位谐波形状距离中位 0.422；拟合音色在全部 124 对相邻品位上是中位 0.141、p95 0.330，起音延迟 0 ms、音高误差中位 0.01 音分。音色选择器里的另一项是波导模型。实录与拟合按音位择一，并不级联。v2.27–v2.31 的工作没有改动拟合套件与起音层。完整诊断与指标表见 `recorded-playback-refinement/method.md` 第 7 节，起音实验见 `attack-enhancement/docs/method.md`。

### 两条发音路径与共用底座

两条路径取自同一批阶段三录音，挂在同一个引擎渲染循环里。运行时按音位择一发声，不是级联。

```mermaid
flowchart TB
    subgraph SHARED ["共用底座"]
        SRC["阶段三录音 ZOOM0041–0046<br/>4 弦 × 11 品位 = 44 个实测锚点"]
        CAL["MODEL_RMS 逐锚点电平表<br/>44 锚点质量判据"]
        ENG["PipaKitSynth 渲染循环<br/>同情共振器 · masterGain = 0.5<br/>AVAudioSourceNode → 48 kHz 输出"]
    end
    subgraph A ["A · 实录 + 就近外推（v2.31，开关开）"]
        A1["export_stage3_notes.py<br/>高通、校平、换 take、接缝统一"]
        A2["44 段清洗 WAV<br/>11 品位 × 4 弦，随包"]
        A3["nearestFret + 音高拉伸<br/>128 音位取最近锚点"]
        A4["PipaRecordedPlayer<br/>Catmull-Rom，8 复音"]
    end
    subgraph B ["B · 拟合 + final6（v2.33 / v2.34 默认）"]
        B1["modal-fitting/2.0.0<br/>clean.json，128 音位"]
        B2["final6 实测残差<br/>录音 − 正弦重建，44 锚点"]
        B3["extend_attack_layer_128.py<br/>84 条插值补齐 128 条"]
        B4["PipaKitVoice 每音位<br/>17–30 路正弦 + 起音残差"]
    end
    SRC --> A1
    SRC --> B1
    SRC --> B2
    CAL --> A1
    CAL --> B2
    A1 --> A2
    A2 --> A3
    A3 --> A4
    B1 --> B4
    B2 --> B3
    B3 --> B4
    A4 -->|"A 生效：B 不响"| ENG
    B4 -->|"B 生效：A 不响"| ENG
```

| 路径 | 阶段 | 关键文件 |
| --- | --- | --- |
| A | 离线清洗与校平 | ElectricPipa 的 `Scripts/export_stage3_notes.py` |
| A | 随包录音 | `Core/RecordedNotes/` 与 `stage3-notes-manifest.json` |
| A | 运行时播放 | `Core/PipaRecordedNotes.swift`、`Core/PipaRecordedPlayer.swift` |
| B | 拟合模态参数包 | 本库 `modal-fitting/2.0.0/`，ElectricPipa 的 `Core/KitResources/clean.json` |
| B | 实测与插值起音层 | 本库 `attack-enhancement/`，ElectricPipa 的 `Core/KitResources/attack.json` 与 `attack-residuals.bin` |
| B | 运行时合成 | `Core/PipaKitVoice.swift`、`Core/PipaKitSynth.swift` |
| 共用 | 渲染循环、同情共振器、masterGain | `Core/PipaKitSynth.swift` |

## 复现与资源说明

拟合侧可复现：`modal-fitting/2.0.0/ElectricPipaKit-2.0.0-FitScripts/` 下的 `reproduce.py` 能从归档参数逐字节重建 `clean.json`（128/128，SHA-256 18d42c83…）。从录音重算需要 `ElectricPipa-Recordings` 的阶段三切分文件。

1.x 套件的音频资源（32 个 wav，`Dynamics/` 与 `Fretted/` 目录）**不随库发布**，因为它们来自 `ElectricPipa-Recordings` 的录音；来源与 SHA-256 记录在 `modal-fitting/1.x/Sources/ElectricPipaKit/Resources/fretted-provenance.json` 与 `provenance.json`。`attack-enhancement/` 只发布两个三方对比目录；`notes_AB` 与 `clean_substitute` 可用脚本从阶段三重生成。

## 状态与限制

- 1.x 套件未进入 App。v2.25 起 App 随包携带 2.0.0 套件与固定参数的 final6 起音层；v2.33 起全部 128 个音位都有 final6 起音层，44 个实测、84 个由相邻锚点插值；经过 v2.27–v2.31 修正的 44 段 WAV 仍随包作为可选实录开关，自 v2.34 起默认关闭，v2.32 已把实录覆盖从就近锚点外推收回到 44 个实测锚点；参数化路线未发布。
- 全部听感判断来自单一听者、无双盲 ABX——这是方法学的主要局限。
- 84 个插值音无对应实测录音；44 个实测位置的指标不可外推到它们，其 final6 起音层也来自相邻锚点插值而非本音位实测。
- 本库作为论文方法学基础保存，论文尚未撰写。
