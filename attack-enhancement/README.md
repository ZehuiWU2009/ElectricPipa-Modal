# ElectricPipa-Modal · Attack-enhancement experiments / 起音增强实验

> This README is in English first, then Chinese.
> 本 README 英文在前、中文在后。

---

# ElectricPipa-Modal · Attack-enhancement experiments

The attack-enhancement experiments of `ElectricPipa-Modal` for a physically modelled
Pipa, built on the stage-3 recordings (ZOOM0041–0046). This directory holds the
**method, the criteria, the experiment artifacts and the negative results** — not the
app code, and not the raw recordings.

## How the repositories fit together

| Repository | Role | Boundary |
|---|---|---|
| [ElectricPipa](https://github.com/ZehuiWU2009/ElectricPipa) | The iOS app, its real-time waveguide and measured modal engines, and the 3DGS viewer | Its current engine is fitted from stages 1–2; this prototype is **not** merged into it |
| [ElectricPipa-Recordings](https://github.com/ZehuiWU2009/ElectricPipa-Recordings) | The measurement source: 265 cut wav files, three stages, CC BY 4.0 | Stage 3 (ZOOM0041–0046, 131 notes + 1 room file) is the input here; the dataset is not modified |
| ElectricPipa-Modal (this repository) | Two fitted kits (1.x and 2.0.0) plus these attack experiments — my work on reproducing the Pipa sound from measured modal data | Research artefacts only; no app code, no raw recordings |

This `attack-enhancement/` directory is one part of `ElectricPipa-Modal`. Its subject is the
2.0.0 kit at `../modal-fitting/2.0.0/` and its `clean.json` parameter pack, fitted from the same
stage-3 anchors. Since v2.25 (2026-12-20) the app ships the 2.0.0 `clean.json` together with the
fixed-parameter `final6` layers, measured on the 44 anchors and since v2.33 interpolated onto all
128 notes; since v2.34 the recorded switch is off by default so the fitted voice with its 128 attack
layers is the default playback. This directory stays the research record, and the parameterised route
is not shipped.

## The problem

In ElectricPipaKit 2.0.0 I fitted the Pipa as 128 additive-sine notes from 44 measured
anchors, 80 interpolations and 4 extrapolations (`clean.json`). I got a *clear* attack, but it
sounds "thin, fake, without a touch" — the onset lacks broadband string noise and sympathetic
resonance.

This directory documents an **offline post-processing chain**: extract the residual
(recording minus sine reconstruction) from the real takes, align its pitch, and overlay it
back onto the V2.0 output to restore the attack transient and the tail resonance. The
fixed-parameter prototype is labelled `final6`.

## Key findings

1. **The weak attack is structural, not a level problem.** V2.0 modal phases are random
   (coherence 0.03–0.22), so 24 components interfere at onset; pure sines carry no
   broadband noise and no body resonance. All 128 raw V2.0 renders peak at 0.182–0.840 —
   none overshoots. An earlier "V2.0 has attack overshoot" claim was a normalisation error
   (wrong denominator) and has been corrected.

2. **Onset threshold caused the fake s2/s3 attacks.** A 5%-of-peak detector fires 9.5–14 ms
   before the real pluck; in that window the recording is silent but the reconstruction is
   already at full amplitude, so the residual extracts a phantom transient. Switching to a
   20% threshold brings the first 5 ms from 8.2×/11.4× of the recording back to 1.0×/0.8×.

3. **Tail resonance was cut by a 1.5 s residual.** The sympathetic resonance sits at
   1.6–2.8 s, but the residual faded out from 1.35 s. Extending to a 3 s time-varying
   segmented reconstruction raised the non-harmonic fraction in the tail from V2.0's 1.2%
   back to the recording's 32.9%.

4. **Anchor quality needs layered criteria.** A full pass over 44 notes shows a single
   threshold misclassifies 18: f0 peak-energy share is the only reliable collapse criterion
   (s1/s3 pin21 are 0.056/0.013 — their "steady" window is near the noise floor), while
   steady/noise ratio and decay must be normalised per string or treated as physical traits.

5. **Objective metrics are not perception.** My V2.1 candidate 6 had the best
   spectral-flatness error (0.0295), yet I rejected it because I heard a new noise.
   This project therefore extracts residuals from real takes and does not use random excitation.

6. **Parameterisation works but has limits.** Attack brightness/noisiness are string-level
   constants (within/between variance 0.04/0.20); resonance decay τ is monotone and
   interpolable along fret (3.0→0.3 s); attack strength is predictable from τ (r = −0.846,
   MAE 2.25 dB). Packed, this is 9 KB versus 24 MB for the full 44-note residual. But the
   parameterised spectral flatness (0.1307) is still worse than final6 (0.0218), so the
   timbre has not passed listening review.

## Layout

```
README.md                          this file
docs/method.md                     full method: diagnosis, chain, parameters, validation, limits
scripts/                           prototype scripts (portable via config.py and env vars)
  config.py                        central path config (ARP_REC_ROOT / ARP_KIT_CLEAN / ARP_WORK)
  extract_transient.py             residual extraction (20% onset, time-varying reconstruction)
  batch_all.py                     44-note batch processing
  make_final6.py                   final6 generation
  clean_substitute.py              neighbour substitution for 5 bad notes
  audit_all44.py                   44-note quality audit
  diag_param_smooth.py             attack-parameter interpolability diagnosis
  build_param_pack.py              parameter-pack generator
  render_param.py                  runtime parameterised synthesiser
  score_trio.py                    three-way scoring on the metric from my fitting report
  render_v20_all.swift             renders all 128 V2.0 notes (local modified build)
  (other make_final/analyze/verify/deliver files are iteration history;
   final2–final5 include rejected attempts, kept to trace the method's evolution)
data/                              shipped intermediate data (gitignored when regenerated)
  clean.json                       V2.0 parameter kit (11 MB)
  transient/*.npy, meta*.json      extracted residuals and onset metadata
  all_notes/manifest.json          per-note f0 / fret / onset / tail metrics
params/param_pack.json             9 KB parameter pack
results/                           scoring and audit JSON
audio/final6_ABC/                  four open strings: recording / V2.0 / final6 (shipped)
audio/parameterization_trio/       recording / final6 / parameterised (shipped)
audio/notes_AB/                    recording / final6 — not shipped; regenerate with scripts
audio/clean_substitute/            bad-note substitutions — not shipped; regenerate with scripts
```

Only the two three-way comparison folders are shipped (10 wav, 26 MB). The `notes_AB`
and `clean_substitute` audio can be regenerated from the stage-3 recordings with the
scripts listed above; they are excluded to keep the repository small.

## Reproduction

`scripts/` are now path-parameterised. No absolute paths are hardcoded; every location is
resolved by `scripts/config.py` from environment variables, with defaults for the standard
sibling layout:

```
ARP_REC_ROOT   recording dataset root (contains ZOOM0041..0046/split)
ARP_KIT_CLEAN  path to ElectricPipaKit 2.0.0 clean.json
ARP_WORK       working dir for generated audio (default: this repo's data/)
ARP_STAGE3     stage-3 split root (default: <REC_ROOT>/ZOOM0041/split)
```

To reproduce from scratch:

1. Get the stage-3 recordings from `ElectricPipa-Recordings` (ZOOM0041–0046).
2. Generate the V2.0 basis (128 renders) — the generated wavs are not committed:
   `swiftc -O scripts/PipaModel_local.swift scripts/render_v20_all.swift -o render_v20_all`
   then `./render_v20_all data/v20_all data/clean.json`.
3. Run the Python chain in `scripts/` (`extract_transient.py` → `batch_all.py` →
   `audit_all44.py` → `diag_param_smooth.py` → `build_param_pack.py` → `render_param.py`).
   The shipped `data/` already contains the residuals, manifest and clean.json if you only
   want to inspect or re-score.

Reproduction checks already passed: V2.0's 128 raw renders peak 0.182–0.840 (none over 1.0);
fret27's envelope decays monotonically (per-5 ms peak 0.574→0.666→0.625→0.372→…→0.04),
not an overshoot. The fitting side is separately reproducible: `reproduce.py` in
`ElectricPipaKit-2.0.0-FitScripts/` regenerates `clean.json` byte-for-byte (128/128,
matching SHA-256).

## Status

- The prototype uses fixed parameters in `final6`, shipped in the app since v2.25 on the 44
  measured anchors and extended to all 128 notes at v2.33 (44 measured plus 84 interpolated
  residuals). Since v2.34 the recorded switch is off by default, so this 128-note fitted voice is
  the default playback. The parameterised variant has not passed listening review and is not shipped.
- All listening judgements come from a single listener, with no blind ABX test — the main
  methodological limitation.
- The 84 interpolated notes have no recordings of their own; their `final6` residuals are
  adjacent-anchor interpolations rather than measured residuals, and my fitting report
  explicitly warns that the 44-position metrics cannot be extrapolated to them.
- This work is saved as the methodological basis for a paper; the paper is not written.

---

# ElectricPipa-Modal · 起音增强实验

> 本 README 英文在前、中文在后。
> This README is in English first, then Chinese.

`ElectricPipa-Modal` 中基于 stage-3 实测录音（ZOOM0041–0046）的琵琶合成器起音增强实验。
本目录保存的是**方法、判据、实验产物与负面结果**，不是 App 工程代码，也不是原始录音。

## 相关仓库之间的关系

| 仓库 | 定位 | 边界 |
|---|---|---|
| [ElectricPipa](https://github.com/ZehuiWU2009/ElectricPipa) | iOS App、实时波导与模态内核、三维泼溅观琴页 | 自 v2.25（2026-12-20）起随 App 发布 2.0.0 的 `clean.json` 与本目录固定参数的 final6 残差层（44 个实测锚点），v2.33 起插值补齐到全部 128 个音位；v2.34 起按弦实录默认关闭，128 音位拟合音色加起音层成为默认发声；参数化路线未进 App |
| [ElectricPipa-Recordings](https://github.com/ZehuiWU2009/ElectricPipa-Recordings) | 实测来源：265 个切分 wav、三个阶段，CC BY 4.0 | 本目录只用阶段三（ZOOM0041–0046，131 音 + 1 环境音）；不改动数据集 |
| ElectricPipa-Modal（本仓库） | 两代拟合套件（1.x 与 2.0.0）加上这些起音实验——我用实测模态复现琵琶声的工作 | 只放研究产物；不含 App 代码、不含原始录音 |

本 `attack-enhancement/` 目录是 `ElectricPipa-Modal` 的一部分，研究对象是 `../modal-fitting/2.0.0/`
的 2.0.0 套件及其 `clean.json` 参数包，它同样由阶段三锚点拟合而来。
`ElectricPipa` App 自 v2.25 起随包携带 2.0.0 的 `clean.json` 与 final6 在 44 个实测锚点上的残差层，v2.33 起插值补齐到全部 128 个音位；v2.34 起按弦实录默认关闭，这套 128 音位拟合音色连同 128 条起音层成为默认发声。本目录仍是研究记录，参数化方案未进 App。

## 这个问题是什么

我在 ElectricPipaKit 2.0.0 里用 44 个实测锚点 + 80 插值 + 4 外推，把琵琶拟合成
128 个音的加性正弦参数包（`clean.json`）。我把"清晰起音"做到了，但听感偏
"细、假、没有触弦感"，起音缺少宽带触弦噪声与同情共振。

本目录记录的是一条**离线后处理链路**：从实测录音提取"录音 − 正弦重建"的残差，
经音高对齐后叠加回 V2.0 输出，把起音瞬态与尾音共鸣补回去。
该方法标记为 `final6`，是本项目当前参数固定的原型版本。

## 核心结论

1. **起音假的真正原因不是幅度，是结构**。V2.0 模态相位随机（相干度 0.03–0.22），
   24 个分量起音不同相、互相抵消；再加纯正弦无宽带噪声、无同情共振。
   V2.0 的 128 音原始输出 peak 全部在 0.182–0.840，没有过冲——我早先"V2.0 有起音过冲"的判断
   是归一化分母选错导致的误判。

2. **onset 检测阈值是 s2/s3 假起音的根因**。5% 峰值阈值比真实拨弦早 9.5–14ms，
   那几毫秒录音还是静音、重建却是满幅正弦，残差把"满幅正弦前沿"当成瞬态提出来。
   改成 20% 峰值阈值后，起音前 5ms 相对录音的倍数从 8.2×/11.4× 回到 1.0×/0.8×。

3. **尾音共振被 1.5 秒残差截断**。同频共振在 1.6–2.8s，残差却在 1.35s 就开始淡出。
   改成 3 秒时变分段重建后，尾音非谐波峰占比从 V2.0 的 1.2% 回到录音的 32.9%。

4. **锚点质量必须分层判据**。44 音全遍历中，单一阈值会误杀 18 个：
   f0 峰能量占比是唯一可靠的崩溃判据（s1/s3 pin21 只有 0.056/0.013，稳态窗近底噪），
   稳态/底噪与衰减时间必须按弦归一或当作物理特性。

5. **客观指标不等于听感**。我自己试的 V2.1 方案6 频谱平坦度误差 0.0295 全场最好，
   却因为我听到新增噪声被我否决。本项目最终采用"从实测提残差"，不做随机激励。

6. **参数化可行但有边界**。起音亮度/噪声度是弦级常数（组内/组间方差 0.04/0.20），
   共鸣衰减 τ 沿 fret 单调可插（3.0→0.3s），起音强度可用 τ 预测（r=−0.846，
   MAE 2.25dB）。打包后 9KB，对比 44 音全残差 24MB。但参数化的频谱平坦度 0.1307
   仍差于 final6 的 0.0218，质感未过关，需听感验收。

## 目录

```
README.md                          本文件
docs/method.md                     完整方法学：诊断、链路、参数、验证、已知限制
scripts/                           原型脚本（经 config.py 与环境变量实现可移植）
  config.py                        路径集中配置（ARP_REC_ROOT / ARP_KIT_CLEAN / ARP_WORK）
  extract_transient.py             残差提取（20% onset、时变重建）
  batch_all.py                     44 音批量处理
  make_final6.py                   final6 生成
  clean_substitute.py              5 个坏音的相邻音补位
  audit_all44.py                   44 音质量审查
  diag_param_smooth.py             起音参数可插值性诊断
  build_param_pack.py              参数包生成器
  render_param.py                  运行时参数化合成器
  score_trio.py                    按我拟合报告口径的三方打分
  render_v20_all.swift             渲染全部 128 音 V2.0（本地修改版）
  （其余 make_final/analyze/verify/deliver 为迭代过程脚本，
    final2–final5 含被否决的尝试，保留作为方法演化记录）
data/                              随库中间数据（重新生成时按 gitignore 排除）
  clean.json                       V2.0 参数包（11 MB）
  transient/*.npy, meta*.json      提取的残差与 onset 元数据
  all_notes/manifest.json          每音 f0 / fret / onset / 尾音指标
params/param_pack.json             9KB 参数包
results/                           打分与审查 JSON
audio/final6_ABC/                  四根空弦：录音 / V2.0 / final6（随库发布）
audio/parameterization_trio/       录音 / final6 / 参数化（随库发布）
audio/notes_AB/                    录音 / final6 —— 未随库发布，可用脚本重生成
audio/clean_substitute/            坏音补位对照 —— 未随库发布，可用脚本重生成
```

只发布两个三方对比目录（10 个 wav，26 MB）。`notes_AB` 与 `clean_substitute`
可用上面列出的脚本从阶段三录音重生成；为控制库体积不随库发布。

## 复现

`scripts/` 已路径参数化，没有硬编码绝对路径；所有位置由 `scripts/config.py` 从环境变量解析，
默认值适配标准同级目录布局：

```
ARP_REC_ROOT   录音数据集根目录（含 ZOOM0041..0046/split）
ARP_KIT_CLEAN  ElectricPipaKit 2.0.0 的 clean.json 路径
ARP_WORK       生成音频的工作目录（默认本库 data/）
ARP_STAGE3     stage-3 切分根目录（默认 <REC_ROOT>/ZOOM0041/split）
```

从头复现：

1. 从 `ElectricPipa-Recordings` 取 stage-3 录音（ZOOM0041–0046）。
2. 生成 V2.0 基底（128 个渲染音，wav 不入库）：
   `swiftc -O scripts/PipaModel_local.swift scripts/render_v20_all.swift -o render_v20_all`
   然后 `./render_v20_all data/v20_all data/clean.json`。
3. 运行 `scripts/` 中的 Python 链路（`extract_transient.py` → `batch_all.py` →
   `audit_all44.py` → `diag_param_smooth.py` → `build_param_pack.py` → `render_param.py`）。
   若只想查看或重新打分，库内 `data/` 已带残差、manifest 与 clean.json。

已通过的复现核验：V2.0 全部 128 音原始输出 peak 0.182–0.840，无一超过 1.0；
fret27 包络单调衰减（每 5ms peak 0.574→0.666→0.625→0.372→…→0.04），不是过冲。
拟合侧另可复现：`ElectricPipaKit-2.0.0-FitScripts/` 里的 `reproduce.py` 能逐字节重建
`clean.json`（128/128，SHA-256 一致）。

## 状态

- 原型参数已固定在 `final6`，v2.25 起随 `ElectricPipa` App 发布在 44 个实测锚点上，v2.33 起插值补齐到全部 128 个音位（44 条实测 + 84 条相邻锚点插值）；v2.34 起按弦实录默认关闭，这套 128 音位拟合音色连同 128 条起音层成为默认发声。参数化方案未做听感验收，未进 App。
- 全部听感判断来自单一听者、无双盲 ABX——这是方法学的主要局限。
- 84 个插值音无对应实测录音，它们的 final6 残差也来自相邻锚点插值而非本音位实测；我在拟合报告里明确写过 44 位置指标不可外推到其余 84 音。
- 本工作作为论文方法学基础保存，论文尚未撰写。
