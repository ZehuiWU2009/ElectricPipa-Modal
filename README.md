# ElectricPipa-Modal

> This README is in English first, then Chinese.
> 本 README 英文在前、中文在后。

---

# ElectricPipa-Modal

A collection of my work on **reproducing the Pipa sound from measured modal data**: two fitted SwiftPM kits (generations 1.x and 2.0.0), the follow-up attack-enhancement experiments built on the 2.0.0 kit, and the diagnostic refinement of the 44-anchor recorded playback bank. All audio work — recording, splitting, fitting and improvement — was done by me. This repository holds the **kits, the fitting scripts, the method, the criteria, the experiment artefacts and the negative results**. It does not contain the iOS app code or the raw recordings.

## How the repositories fit together

| Repository | Role | Boundary |
|---|---|---|
| [ElectricPipa](https://github.com/ZehuiWU2009/ElectricPipa) | The iOS app, its real-time waveguide and modal engines, and the 3DGS viewer | Since v2.25 (2026-12-20) it ships the 2.0.0 kit (`clean.json`) and the frozen final6 layers on the 44 measured anchors; the 1.x kit stays here as the method record |
| [ElectricPipa-Recordings](https://github.com/ZehuiWU2009/ElectricPipa-Recordings) | The measurement source: 265 cut wav files in three stages, CC BY 4.0 | Stage 3 (ZOOM0041–0046) is the shared input for the 2.0.0 fit and the experiments here; the dataset is not modified |
| [ElectricPipa-Scan](https://github.com/ZehuiWU2009/ElectricPipa-Scan) | The 3D Gaussian splat and its capture material for the app's viewing page | Visual only, unrelated to the sound work in this repository |
| ElectricPipa-Modal (this repository) | My two fitted kits plus the attack experiments | Research and reference artefacts only; no app code, no raw recordings |

Since v2.25 (2026-12-20) the app ships the 2.0.0 kit — `clean.json` is bundled unchanged (SHA-256 18d42c83…) — together with the frozen `final6` result on its 44 measured anchors. The 1.x kit and the rejected experiments remain here as the method record, and this repository is not modified by the app.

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
  method.md                        v2.27–v2.31 diagnosis, criteria, corrections and negative results
```

- **modal-fitting/1.x** — the first generation. Four open strings fitted from the November pilot, plus twelve recorded fretted long tails in 1.1.0. Uses recorded samples and experimental transposition; stereo.
- **modal-fitting/2.0.0** — the second generation. 44 measured anchors, 80 interpolated and 4 extrapolated positions drive 128 real-time oscillators from a single ~3.5 MB `clean.json`. No audio files, no dependence on a recording bank; mono. This is the subject of the experiments below.
- **attack-enhancement/** — an offline post-processing chain that extracts the residual (recording minus sine reconstruction) from stage-3 takes, aligns its pitch and overlays it back onto the V2.0 output. The frozen prototype is `final6`; a 9 KB parameterised route is also evaluated. Includes the 44-note anchor-quality criteria, the parameterisation study and the negative results.
- **recorded-playback-refinement/** — the separate path where real stage-3 takes are played directly at the nearest of the 44 anchors. Records the v2.27–v2.31 diagnosis and fixes (hum, sample-rate compensation, levelling, take selection, neighbour substitution and zero-phase harmonic seam unification), with the rejected alternatives and evidence limits.

## Reproduction and resource notes

The fitting side is reproducible: `reproduce.py` under `modal-fitting/2.0.0/ElectricPipaKit-2.0.0-FitScripts/` regenerates `clean.json` byte-for-byte from the archived parameters (128/128, SHA-256 18d42c83…). Recomputing from the recordings requires the stage-3 split files from `ElectricPipa-Recordings`.

The audio resources of kit 1.x (32 wav, the `Dynamics/` and `Fretted/` folders) are **not shipped** here because they are derived from the recordings in `ElectricPipa-Recordings`; the sources and SHA-256 are recorded in `modal-fitting/1.x/Sources/ElectricPipaKit/Resources/fretted-provenance.json` and `provenance.json`. In `attack-enhancement/`, only the two three-way comparison folders are shipped; `notes_AB` and `clean_substitute` can be regenerated from stage 3 with the scripts.

## Status and limits

- The 1.x kit is not in the app. Since v2.25 the app ships the 2.0.0 kit and the frozen final6 attack layer on the 44 measured anchors; the parameterised route is not shipped.
- All listening judgements come from a single listener with no blind ABX test — the main methodological limitation.
- The 84 interpolated notes have no recordings; metrics on the 44 measured positions cannot be extrapolated to them.
- This repository is saved as the methodological basis for a paper; the paper is not written.

---

# ElectricPipa-Modal

我用**实测模态复现琵琶声**的工作集合：两代拟合出来的 SwiftPM 套件（1.x 与 2.0.0）、基于 2.0.0 套件做的起音增强实验，以及 44 锚点实录音色的诊断与修正。录音、切分、拟合、改进这些音频工作都是我一个人做的。本库保存的是**套件、拟合脚本、方法、判据、实验产物与负面结果**，不含 iOS App 工程代码，也不含原始录音。

## 各仓库之间的关系

| 仓库 | 定位 | 边界 |
|---|---|---|
| [ElectricPipa](https://github.com/ZehuiWU2009/ElectricPipa) | iOS App、实时波导与模态内核、三维泼溅观琴页 | 自 v2.25（2026-12-20）起随包携带 2.0.0 套件（`clean.json`）与 44 个实测锚点上的冻结 final6 层；1.x 套件留在本库作为方法记录 |
| [ElectricPipa-Recordings](https://github.com/ZehuiWU2009/ElectricPipa-Recordings) | 实测来源：265 个切分 wav、三个阶段，CC BY 4.0 | 阶段三（ZOOM0041–0046）是 2.0.0 拟合与本库实验的共同输入；不改动数据集 |
| [ElectricPipa-Scan](https://github.com/ZehuiWU2009/ElectricPipa-Scan) | App 观琴页用的三维高斯泼溅及其拍摄素材 | 纯视觉，与本库的声音工作无关 |
| ElectricPipa-Modal（本仓库） | 我的两代拟合套件加上起音实验 | 只放研究与参考资料；不含 App 代码、不含原始录音 |

自 v2.25（2026-12-20）起，App 随包携带 2.0.0 套件——`clean.json` 原样打包（SHA-256 18d42c83…）——以及 44 个实测锚点上的冻结 `final6` 成果。1.x 套件与被否掉的实验留在本库作为方法记录，本库不因 App 而改动。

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
  method.md                        v2.27–v2.31 的诊断、判据、修正与负面结果
```

- **modal-fitting/1.x** —— 第一代。四根空弦由 11 月试录拟合，1.1.0 增加十二组实录按弦长尾。使用实录样本与实验性移调；立体声。
- **modal-fitting/2.0.0** —— 第二代。44 个实测锚点、80 个插值、4 个外推音位，由一个约 3.5 MB 的 `clean.json` 驱动 128 个实时振荡器。无音频文件、不依赖录音库；单声道。这是下面实验的研究对象。
- **attack-enhancement/** —— 一条离线后处理链路：从阶段三录音提取"录音 − 正弦重建"的残差，经音高对齐后叠加回 V2.0 输出。冻结原型为 `final6`；另评估了一条 9 KB 的参数化路线。包含 44 音锚点质量判据、参数化研究与负面结果。
- **recorded-playback-refinement/** —— 另一条独立路径：在 44 个锚点上直接播放阶段三真琴录音。记录 v2.27–v2.31 的诊断与修正（嗡声、采样率补偿、电平校平、take 选择、相邻锚点替代、零相位谐波接缝统一），并附被否方案与证据边界。

## 复现与资源说明

拟合侧可复现：`modal-fitting/2.0.0/ElectricPipaKit-2.0.0-FitScripts/` 下的 `reproduce.py` 能从归档参数逐字节重建 `clean.json`（128/128，SHA-256 18d42c83…）。从录音重算需要 `ElectricPipa-Recordings` 的阶段三切分文件。

1.x 套件的音频资源（32 个 wav，`Dynamics/` 与 `Fretted/` 目录）**不随库发布**，因为它们来自 `ElectricPipa-Recordings` 的录音；来源与 SHA-256 记录在 `modal-fitting/1.x/Sources/ElectricPipaKit/Resources/fretted-provenance.json` 与 `provenance.json`。`attack-enhancement/` 只发布两个三方对比目录；`notes_AB` 与 `clean_substitute` 可用脚本从阶段三重生成。

## 状态与限制

- 1.x 套件未进入 App。v2.25 起 App 随包携带 2.0.0 套件与 44 个实测锚点上的冻结 final6 起音层；参数化路线未发布。
- 全部听感判断来自单一听者、无双盲 ABX——这是方法学的主要局限。
- 84 个插值音无对应实测录音；44 个实测位置的指标不可外推到它们。
- 本库作为论文方法学基础保存，论文尚未撰写。
