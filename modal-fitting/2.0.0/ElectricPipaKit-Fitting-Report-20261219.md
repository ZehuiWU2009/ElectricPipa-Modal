# ElectricPipaKit Pipa Timbre Fitting Report

> This document is in English first, then Chinese.
> 本文档英文在前、中文在后。

---

# ElectricPipaKit Pipa Timbre Fitting Report

2026-12-19 · Data, fitting and results for ElectricPipaKit 1.x and 2.0.0, and the follow-up attack experiments

## 1. Conclusions and version choice

| Item | ElectricPipaKit (local 1.1.0, reusing 1.0.0 open strings) | ElectricPipaKit-2.0.0 (B version) |
|---|---|---|
| Main recordings | 11-17 pilot for the open-string model; December Stage 2 added dynamics and fretted material | 12-16 Stage 3 per-position recording |
| Training method | Per-string double-exponential decay, near-frequency beating, channel calibration, plus recorded samples | Estimate partial trajectories by string and position, then export real-time oscillator parameters by interpolation |
| Coverage | 4 open strings; plus 12 optional recorded groups and experimental transposition | 44 measured groups support 128 sounding positions |
| Timbre and limits | Open strings have stereo and beating; fretted timbre depends on the call path | Uniform parametric synthesis across the board; clean with audible tail, some attacks soft |
| Release ZIP | 1.0.0 about 2.18 MB, 1.1.0 about 52.59 MB | about 3.52 MB |

**Version naming.** The local [ElectricPipaKit](../1.x/README.md) package is version 1.1.0. I checked that the four preset groups in `model.json` of two historical ZIPs are identical. The V2/V3/V3.1 labels in old trial notes are November 2026 fitting rounds, a different numbering from the December ElectricPipaKit 2.0.0 release. Both generations obtain parameters through signal analysis and numerical optimisation.

**My recommended baseline for app integration is ElectricPipaKit 2.0.0 B version.** On listening I judged it closest to the target timbre. It keeps the rise and fall of string tone and removes the extra plectrum-contact and random-noise layers. Its main weakness is that some attacks are soft.

The next candidate changes only the amplitude envelope of the first 60 milliseconds. Against V2.0, 42 of the 44 measured positions have first-15-ms relative energy closer to the recording. Strings 1 and 3 at fret 24 still deviate. This candidate stays in offline audition; it has not passed my listening acceptance and is not in the release package.

The nine-band random-transient scheme (scheme 6) I tried improved spectral flatness, but I still heard added noise, so I excluded it from the recommendation. In my first comparison against the GitHub project I also felt the timbre was thin; I then re-rendered with board contact points and stereo, which still awaits checking against real devices.

- [Integration notes](README.md) · [Build and waveform verification](verification.json) · release ZIPs are not included in this repository
- [Comparison of four representative notes](../../attack-enhancement/audio/final6_ABC/) · each group in order: recording, GitHub board, V2.0, pure-envelope candidate.

## 2. Data, method and results for ElectricPipaKit 1.x

### 2.1 Where the data came from

The old pack has three data paths. Calling all of 1.x Stage 2 would hide the most important open-string source.

| Path | Source and role | Corresponding feature |
|---|---|---|
| Default open strings | 2026-11-17, Zoom H6, 48 kHz / 24 bit / stereo, mic about 40 cm. ZOOM0004 and 0006, 3 takes per string, 24 takes for estimation; ZOOM0007's 13 takes for development validation | Four-string modal parameters shared by 1.0.0 and 1.1.0 |
| Optional dynamics candidates | Stage 2 ZOOM0017, soft/medium/loud for each string, 3 takes each; first two for estimation, third for comparison | 8 candidate WAVs in 1.1.0, opt-in; default dynamics only adjusts gain |
| Fretted long tails | Stage 2 ZOOM0020 for strings 1–2, ZOOM0025 for strings 3–4; low/mid/high, 3 takes each, 01/03 rotate in the pack, 02 for comparison | 12 fretted long-tail groups in 1.1.0, 24 recorded WAVs total |

The open-string pilot yielded 37 cut single notes, 3 room tones and 12 continuous per-string recordings. The latter two overlap in cutting, so training counts only single notes. Low/mid/high in the early batch are recording labels; the exact physical fret was not recorded. [Pilot split manifest](../1.x/VALIDATION.md) · [Training take records](../../attack-enhancement/data/all_notes/manifest.json) · [Packaged fretted material](../1.x/Sources/ElectricPipaKit/Resources/fretted-provenance.json)

### 2.2 How I trained and synthesised

1. Estimate fundamental, effective partials, initial amplitude and phase from each string's recording. Early on I used ZOOM0004 for parameters and ZOOM0006 to choose model structure, then merged both batches. Each partial has fast and slow exponential decay, for the quick drop after the pluck and the later tail.
2. Select near-frequency pairs from the strongest sustained partials below 4.5 kHz. A variant-projection method compares single vs dual frequency; at least four training plucks must improve error by over 18%, with split spacing, amplitude ratio, convergence and cross-take stability also passing. Two near frequencies superpose to produce beating.
3. Take phase relations from one representative training pluck and estimate left/right gain, phase and correlation separately. Search 1.5, 3 and 6 ms attack transitions; string 1 additionally tests short high-frequency softening with about 40 ms recovery.
4. Estimate short-time residual features between harmonics over 120–2400 Hz from the training takes, synthesise programmatically and keep the first 1.5 seconds as stereo Float32. For string 4 V3.1 I also shortened the slow decay of 11 weakly supported partials to avoid extrapolating weak bands into a sustained hum.
5. The Stage 2 dynamics experiment applies constrained overtone-gain adjustments on the existing synthesised sound, preserving phase and beating. Fretted material is cut note by note, keeping original level with about 0.65 s fade at the end. Calling `position` takes the recorded rotation; calling experimental `fret` transposes the open string; the two paths sound different.

[Open-string fitting method](../1.x/VALIDATION.md) · [String-4 correction record](../1.x/Sources/ElectricPipaKit/Resources/provenance.json) · [Dynamics fitting script](../../attack-enhancement/scripts/deliver.py) · [Old pack export script](../1.x/Sources/PipaRender/main.swift)

### 2.3 What I got

| String | Fitted open-string f0 | Effective modes | Near-frequency pairs | Attack transition |
|---|---:|---:|---:|---:|
| 1 | 221.440 Hz | 44 | 8 | 3 ms |
| 2 | 165.255 Hz | 59 | 3 | 3 ms |
| 3 | 147.190 Hz | 66 | 6 | 6 ms |
| 4 | 110.585 Hz | 90 | 2 | 6 ms |

The old version prioritised stereo, decay and beating of the open strings. By the development metrics on ZOOM0007, from the early second to third round the attack combined error fell from 0.577, 0.670 and 0.709 to 0.561, 0.615 and 0.681 for strings 2, 3 and 4, while string 1 rose from 0.680 to 0.692. Multi-resolution spectral error grew for strings 1–3. String 4 later received the V3.1 correction. The attack metric here is the spectral-plus-envelope combined error as defined then; it is not comparable to the dB figures later in this report. [Historical evaluation](../1.x/VALIDATION.md)

1.1.0 added recorded fretted long tails, avoiding the early short samples ending at about 2.8 s. For six low/mid/high positions on strings 3 and 4, same-session spectral distance fell from 0.824–1.374 in the old transposition to 0.197–0.436 in the recorded candidate. The gain comes from using another real pluck directly and supports judgement only for that set of samples. Unmeasured frets still lack an independent fretted timbre model. [Strings 1–2 tails](../1.x/VALIDATION.md) · [Strings 3–4 tails](../1.x/VALIDATION.md)

In historical validation, 6-second Swift output per string compared with the accepted synthesis reference WAV gave a maximum absolute error of about 6.15 × 10⁻⁸. The 5 XCTests and iOS Simulator build for 1.1.0 passed. This error reflects porting consistency, not similarity to a real Pipa. [Validation record](../1.x/VALIDATION.md) · release ZIPs are not included in this repository

## 3. Data, method and results for ElectricPipaKit-2.0.0

### 3.1 Recording data and coverage

The [recordings repository](https://github.com/ZehuiWU2009/ElectricPipa-Recordings) divides the data into three stages. Stage 2 covers open-string dynamics, low/mid/high fretted notes and playing techniques. Stage 3 is used for this per-position fitting; the actual inputs are the split files of ZOOM0041–0046 under the local 20261216 recording directory.

| Item | Actual data |
|---|---|
| Recording spec | 48 kHz, 24 bit, stereo. Single notes about 4.22–8.30 s, including pre-attack lead-in |
| Count | 131 single notes, 1 room tone. Medium dynamics, plucking techniques |
| Positions | Per string: open, xiang5, frets 1, 3, 6, 9, 12, 15, 18, 21, 24 — 11 in total |
| Training and comparison | Takes 1 and 3 for fitting, take 2 for comparison. String 4 fret 15 has only takes 1 and 2, so its evidence is weaker |
| App coverage | 4 strings × 32 positions, 128 notes: 44 measured, 80 interpolated, 4 extrapolated at the highest fret |

String numbering runs from string 1 (thinnest) to string 4 (thickest). App `fret` is semitones above the open string: 0 open, 1–6 xiang1–6, 7–31 frets 1–25. Fret 18 is fret number 24, fret 24 is 30. Fret 25 reuses fret 24's timbre parameters raised one semitone.

Recording tuning differs from nominal pitch. String 3 fret 21 has a strong peak near 657 Hz in all three takes, while the app nominal is about 698 Hz. Fret 24 recordings are also offset. Recording comparisons keep original pitch; the model synthesises at target pitch; string 4 fret 18 keeps the accepted dedicated fit. Some comparisons include pitch differences, which must be considered when judging timbre.

Take 2 was repeatedly used for audition and evaluation across multiple scheme screenings, so it is a same-session development validation set. Metrics on the 44 positions cannot be extrapolated to the other 84 positions, other dynamics, techniques or recording sessions.

### 3.2 From open-string transposition to per-position fitting

Early schemes transposed the open string and corrected overtone gain and decay at three positions. High frets stayed sharp. For string 4 at a high fret, in the 50–500 ms after onset the 3–20 kHz to 0–3 kHz energy ratio was −26.85 dB in the recording and +2.09 dB in the old model, dropping to −22.89 dB after loosening high-overtone decay limits and re-estimating the residual. This result belongs to an early three-anchor trial and is not a V2.0 error. [Original trial data](../../attack-enhancement/data/all_notes/manifest.json)

The Stage 3 model analyses recordings per string and position. It detects onset, locates the fundamental jointly from the first several harmonics, then searches measured peaks near each harmonic. Up to 24 partials are analysed per position, keeping frequency, phase and time-varying amplitude. Partials above the synthesis ceiling are skipped. Partial envelopes come from complex demodulation, and main partials get further tracking of vibration undulation.

### 3.3 String vibration and long tail

String 4 fret 18 is the position I confirmed by ear as the key one. The first round looked for recurring near frequencies across the two training takes. The second fitted phase, initial strength and decay rate separately for the two vibration components near 439.70 Hz and 441.06 Hz, about 1.36 Hz apart. Over about 0.15–2 s after onset, detrended fundamental envelope undulation rose from 0.90 dB initially, through 2.24 dB with fixed beating, to 3.12 dB with dynamic dual mode, versus 3.45 dB in the recording. [Dynamic parameters](../../attack-enhancement/params/param_pack.json)

Other positions mainly track measured amplitudes of six strong partials, with control points about every 20 ms early and every 100 ms late. When a training take is shorter than eight seconds, end information is limited. The dual-mode result at string 4 fret 18 represents only that position.

### 3.4 Attack and noise

The reinforced-plectrum version added an early-triggered contact and friction layer at all positions. Measured as the energy ratio of the 9 ms before formal onset to the following 30 ms, the recording median is −30.31 dB, the reinforced version −3.37 dB. The light version reached −29.19 dB, but I still heard noise. A check found the base synthesiser also layered four-band random noise within about 90 ms after attack.

The B version removes both added sound layers, keeps modal vibration, applies a linear fade-in over the first 2 ms and a sine-squared fade over the first 4 ms. Both fades soften the impact of the first few milliseconds. The later 2.1 experiments address this limitation. [B-version generation script](../../attack-enhancement/scripts/make_final6.py)

### 3.5 Parameter export and real-time playback

Between measured points I interpolate partial-to-fundamental frequency ratios, envelopes and phase, generating each position's parameters at the target pitch. The `clean.json` in the Swift package stores per-note gain and, per oscillator, frequency, phase, time nodes and amplitude. Several special beating components are expanded into independent oscillators at export. The app synthesises frame by frame at runtime; the sound resource contains no whole-note WAV or attack recording fragments. [Whole-fretboard fitting](../../attack-enhancement/scripts/build_param_pack.py) · [Export script](../../attack-enhancement/scripts/render_param.py) · [Swift kernel](../2.0.0/Sources/ElectricPipaKit/PipaModel.swift)

### 3.6 Final listening and trade-offs

I confirmed the undulation at string 4 fret 18 had appeared, then judged the B version with added contact and noise removed closest to the target. The main gain over 1.x is that every position can be produced by parametric synthesis with continuous position selection, reducing reliance on a bank of recorded notes. The cost is less broadband content in the attack and a narrower stereo image. The mono of 2.0.0 versus the stereo of 1.x, and the two different recording conditions, both affect listening. I did no complete blind comparison of the two generations on the same independent test set.

[B-version continuous scale, four strings](../../attack-enhancement/audio/final6_ABC/) · [B-version versus recording comparisons](../../attack-enhancement/audio/final6_ABC/)

## 4. V2.0.0 release verification

| Check | Result |
|---|---|
| Swift waveform check | 128 notes, 384,000 frames each, 48 kHz, 8 s |
| Worst single-note RMS error | 2.7452 × 10⁻⁷, full scale 1 |
| Max sample-wise absolute error | 1.7013 × 10⁻⁵ |
| Alignment convention | Skip the 960-frame lead-in silence at the start of the B-version reference WAV, i.e. 20 ms. Onset detection on the raw recording is separate |
| Build | iOS Release target built; no playback validation on a physical iPhone |
| Playback | iOS 17+, macOS 13+. Mono synthesis, offline stereo with identical channels. Velocity controls gain, 8 voices by default |

The waveform test verifies consistency between the Swift package and the selected B-version audition. Similarity to the real instrument is judged by the recording comparisons and listening evaluation below. [ZIP checksum](SHA256SUMS)

## 5. Comparison against the GitHub project and sources of deviation

The baseline is [ElectricPipa commit 8b4a940](https://github.com/ZehuiWU2009/ElectricPipa/tree/8b4a9405eb2197b00e722e9ca630faa70f8b5645). Its default measured-modal engine uses transposed open-string partials, fast/slow decay, near-frequency beating, stereo phase and sympathetic resonance. The repository notes its 1.5 s residual is programmatically generated low/mid-frequency content. Recorded-note playback is off by default. The repository records let me verify resources and engine, but not trace every Stage 2 training file note by note. [Resource notes](https://github.com/ZehuiWU2009/ElectricPipa/blob/8b4a9405eb2197b00e722e9ca630faa70f8b5645/Core/KitResources/provenance.json)

In my first comparison I fixed pluck position at 0.5 and mixed to mono; on listening I felt the sound was thin. On review I simulated clicking each fret centre through PipaGeometry and PipaAudioCore, used the tail region for open strings, velocity 0.85, brightness 0.5, main gain 0.5, and kept stereo. The button path matches the output before the first mono mix. The board path changes overtone weights with contact point. When compiling a temporary copy I added a type annotation to the byte-reading closure. The offline output has not been calibrated against the actual contact points, settings and playback chain of my device. [Callback render code](../../attack-enhancement/scripts/render_app.swift)

In the old comparison, turning off the residual changed the median total energy of the first 15 ms by less than 0.1 dB on every string. That experiment measures energy only and cannot by itself identify the source of the perceived thickness or material quality.

## 6. V2.1 offline experiments

Scheme 6 estimated nine-band residual energy from training takes and used filtered random excitation to fill in the attack. Its spectral flatness was closer to the recording, but the listening showed new noise. The latest candidate drops added excitation, replaces the double fade with a smooth fade of about 1 ms, estimates 10 gain control points from training takes with cosine transitions, and returns to the V2.0 waveform after 60 ms. [Scheme 6 experiment](../../attack-enhancement/scripts/make_final5.py) · [Pure-envelope experiment](../../attack-enhancement/scripts/make_final4.py)

### 6.1 Evaluation method

For each note I compute the ratio of first 4 ms and 15 ms RMS to 50–150 ms RMS, then take 20 times the common logarithm. Spectral flatness uses the first 15 ms mono signal, multiplied by a Hann window with DC removed, as the geometric-to-arithmetic mean ratio of the amplitude spectrum. Statistics take the absolute error against the recording per position first, then the median over 44. Smaller error means closer to the recording. Audition files are loudness-matched by the 150–500 ms main-body RMS.

The figures below use the rechecked recording-attack alignment convention. The first GitHub mono comparison is excluded from the new stereo listening ranking.

### 6.2 Results and choices

| Scheme | First 4 ms median error (dB) | First 15 ms median error (dB) | Flatness median error | Status |
|---|---:|---:|---:|---|
| 2.0.0 B version | 7.57 | 2.16 | 0.1089 | Delivered |
| Shortened fade only | 4.31 | 2.07 | 0.1093 | Diagnostic |
| Short-residual trial | 2.66 | 1.08 | 0.0783 | Contains training-take residual |
| Scheme 6 parametric transient | 2.43 | 0.92 | 0.0295 | Excluded for added noise |
| Pure-envelope candidate | 2.72 | 1.14 | 0.1091 | Awaiting listening confirmation |

The pure-envelope candidate is closer to the recording at 39, 42 and 17 positions on first 4 ms, first 15 ms and flatness respectively. Its gain is mainly in attack strength; it does not fully restore the broadband texture of the contact. Energy metrics and listening must be judged separately. I keep the 2.0.0 kit as the released version.

### 6.3 Audition index

- [GitHub project direct output](../../attack-enhancement/audio/final6_ABC/) · [Mono, stereo button, stereo board comparisons](../../attack-enhancement/audio/final6_ABC/)
- [Four representative notes](../../attack-enhancement/audio/final6_ABC/) in order: string 1 open, string 2 fret 6, string 3 xiang5, string 4 fret 18.
- All measured positions play in the order recording, GitHub board, 2.0.0, pure-envelope candidate. [String 1](../../attack-enhancement/audio/final6_ABC/) · [String 2](../../attack-enhancement/audio/final6_ABC/) · [String 3](../../attack-enhancement/audio/final6_ABC/) · [String 4](../../attack-enhancement/audio/final6_ABC/)

## Appendix: attack details for the 44 positions

First-15-ms relative energy in dB. The last column is the old absolute error minus the candidate's, with a positive value meaning the candidate is closer to the recording. Calculated from unrounded data. [Raw metrics and envelope parameters](../../attack-enhancement/results/param_smooth.json) · [Earlier experiment metrics](../../attack-enhancement/results/trio_score.json)

| String | Position | Recording | 2.0.0 | Pure-envelope candidate | Error reduction |
|---|---|---:|---:|---:|---:|
| 1 | Open | 3.82 | 1.44 | 2.34 | +0.90 |
| 1 | Xiang5 | 0.31 | -1.78 | -0.62 | +1.17 |
| 1 | Fret 1 | 5.24 | 4.07 | 4.91 | +0.84 |
| 1 | Fret 3 | 1.96 | -0.09 | 1.04 | +1.13 |
| 1 | Fret 6 | 3.20 | 2.40 | 3.24 | +0.77 |
| 1 | Fret 9 | 5.80 | 4.09 | 5.56 | +1.47 |
| 1 | Fret 12 | 7.39 | 6.38 | 7.08 | +0.70 |
| 1 | Fret 15 | 11.20 | 10.67 | 11.32 | +0.42 |
| 1 | Fret 18 | 3.37 | 2.43 | 3.61 | +0.71 |
| 1 | Fret 21 | 18.38 | 14.50 | 15.25 | +0.76 |
| 1 | Fret 24 | 12.83 | 12.76 | 13.59 | -0.69 |
| 2 | Open | 4.36 | 0.51 | 3.42 | +2.91 |
| 2 | Xiang5 | 8.71 | 7.03 | 7.97 | +0.94 |
| 2 | Fret 1 | 3.95 | -2.17 | -0.21 | +1.97 |
| 2 | Fret 3 | 3.80 | 1.35 | 2.45 | +1.10 |
| 2 | Fret 6 | 6.35 | 4.82 | 6.32 | +1.50 |
| 2 | Fret 9 | 6.89 | 0.64 | 2.37 | +1.73 |
| 2 | Fret 12 | 12.45 | 11.19 | 12.01 | +0.82 |
| 2 | Fret 15 | 7.45 | 3.90 | 4.96 | +1.05 |
| 2 | Fret 18 | 12.36 | 10.28 | 11.36 | +1.08 |
| 2 | Fret 21 | 6.16 | 0.75 | 2.54 | +1.79 |
| 2 | Fret 24 | 4.10 | 1.42 | 2.64 | +1.23 |
| 3 | Open | 4.78 | -0.50 | 1.29 | +1.79 |
| 3 | Xiang5 | 4.08 | 1.22 | 2.14 | +0.92 |
| 3 | Fret 1 | 7.22 | 4.18 | 5.87 | +1.69 |
| 3 | Fret 3 | 4.54 | 3.49 | 4.28 | +0.79 |
| 3 | Fret 6 | 5.32 | -0.33 | 1.52 | +1.85 |
| 3 | Fret 9 | 9.53 | 8.83 | 10.07 | +0.17 |
| 3 | Fret 12 | 4.51 | 3.50 | 4.26 | +0.76 |
| 3 | Fret 15 | 2.51 | 1.99 | 2.72 | +0.31 |
| 3 | Fret 18 | 8.93 | 5.87 | 7.14 | +1.27 |
| 3 | Fret 21 | 18.29 | 17.00 | 18.62 | +0.97 |
| 3 | Fret 24 | 5.05 | 6.46 | 7.88 | -1.43 |
| 4 | Open | 7.00 | 4.78 | 5.72 | +0.94 |
| 4 | Xiang5 | 3.48 | 2.04 | 3.35 | +1.31 |
| 4 | Fret 1 | 6.80 | 3.03 | 5.11 | +2.08 |
| 4 | Fret 3 | 5.04 | -1.05 | 1.59 | +2.63 |
| 4 | Fret 6 | 10.02 | 1.81 | 4.18 | +2.36 |
| 4 | Fret 9 | 7.06 | 3.84 | 5.20 | +1.36 |
| 4 | Fret 12 | 10.91 | 6.28 | 7.77 | +1.48 |
| 4 | Fret 15 | 5.52 | -2.02 | 0.30 | +2.31 |
| 4 | Fret 18 | 5.75 | 4.80 | 6.03 | +0.67 |
| 4 | Fret 21 | 6.84 | 1.16 | 3.00 | +1.85 |
| 4 | Fret 24 | 8.24 | 6.18 | 7.78 | +1.60 |

Local links in this report are relative to the Distribution directory that held the original file. Forwarded on its own, the text and data tables read independently; audition and source links need the corresponding project files.

---

# ElectricPipaKit 琵琶音色拟合报告

2026 年 12 月 19 日 · ElectricPipaKit 1.x 与 2.0.0 的数据、拟合、效果及后续起音实验

## 1. 结论与版本选择

| 对比项 | ElectricPipaKit（本地 1.1.0，沿用 1.0.0 空弦） | ElectricPipaKit-2.0.0（B 版） |
|---|---|---|
| 主要录音 | 11 月 17 日试录做空弦模型，12 月 Stage 2 增补力度和按弦素材 | 12 月 16 日 Stage 3 逐位置录音 |
| 训练方法 | 逐弦双指数衰减、邻频拍动、声道校准，另配按弦样本 | 按弦号和位置估计分音轨迹，插值后导出实时振荡器参数 |
| 覆盖 | 4 根空弦；另有 12 组可选录音和实验性移调 | 44 组实测支持 128 个发声位置 |
| 听感与限制 | 空弦有立体声与拍动，按弦音色依赖调用路径 | 全指板采用统一的参数合成，干净、余韵可辨，部分起音偏软 |
| 发布 ZIP | 1.0.0 约 2.18 MB，1.1.0 约 52.59 MB | 约 3.52 MB |

**版本名称说明。** 本地 [ElectricPipaKit](../1.x/README.md) 的包版本为 1.1.0。实测两个历史 ZIP 的 model.json 中四组 presets 完全一致。旧试验记录里的 V2、V3、V3.1 是 2026 年 11 月的拟合轮次，与 12 月发布的 ElectricPipaKit 2.0.0 分属不同编号体系。两代模型均通过信号分析和数值优化求参数。

**推荐的 App 接入基线为 ElectricPipaKit 2.0.0 B 版。** 我试听后认为这版最接近目标音色。它保留了弦音的强弱起伏，移除了额外义甲碰撞和随机噪声层。主要不足是部分音的起音偏软。

下一版候选只调整前 60 毫秒的振幅包络。与 V2.0 相比，44 个实测位置里有 42 个位置的前 15 毫秒相对能量更接近实录。第一弦与第三弦的品24仍有偏差。该候选处于离线试听阶段，尚未通过我的听感验收，也未打入正式包。

曾尝试过的九频段随机瞬态方案（方案6）虽然改善了频谱平坦度，我仍听到了新噪声，已从推荐方案中排除。我在 GitHub 工程第一次对照时也觉得音色偏细，后续改用琴面触点和双声道重新渲染，仍待与实际设备核对。

- [接入说明](README.md) · [构建与波形验证](verification.json) · 发布 ZIP 未随本库收录
- [四组代表音对比](../../attack-enhancement/audio/final6_ABC/) · 每组依次为实录、GitHub 琴面、V2.0、纯包络候选。

## 2. ElectricPipaKit 1.x 的数据、方法与效果

### 2.1 数据从哪里来

旧包有三条数据路径。把整个 1.x 都归为 Stage 2 会掩盖最重要的空弦来源。

| 路径 | 来源与分工 | 对应功能 |
|---|---|---|
| 默认空弦 | 2026-11-17，Zoom H6，48 kHz / 24 bit / 双声道，麦克风约 40 cm。ZOOM0004、0006 每弦各 3 次，共 24 次用于估计。ZOOM0007 的 13 次用于开发验证 | 1.0.0 和 1.1.0 共用四弦模态参数 |
| 可选力度候选 | Stage 2 的 ZOOM0017，四弦各有弱、中、强三档，每档 3 次。前两次估计，第三次对照 | 1.1.0 中 8 段候选 WAV，需显式启用；默认力度调整增益 |
| 按弦长尾 | Stage 2 的 ZOOM0020 对应一、二弦，ZOOM0025 对应三、四弦。每弦低、中、高各 3 遍，01/03 入包轮换，02 对照 | 1.1.0 的 12 组按弦长尾，合计 24 个实录 WAV |

空弦试录共切分 37 个单音，另有 3 段环境声、12 段连续分弦录音。后两种切法有重叠，训练数量只按单音计算。早期批次的低、中、高是录音标签，精确实体品号没有记录。[试录切分清单](../1.x/VALIDATION.md) · [训练录音记录](../../attack-enhancement/data/all_notes/manifest.json) · [入包按弦素材](../1.x/Sources/ElectricPipaKit/Resources/fretted-provenance.json)

### 2.2 如何训练与合成

1. 从各弦录音估计基频、有效分音、初始振幅和相位。早期先用 ZOOM0004 求参数、ZOOM0006 选模型结构，再合并两批估计。每个分音使用快、慢两段指数衰减，分别表现拨弦后的快速掉落和后续余韵。
2. 从 4.5 kHz 以下最强的持续分音中筛选邻近频率对。用变投影法比较单频与双频，至少四次训练弹拨误差改善超过 18%，同时要求分裂频差、幅比、收敛性和跨次稳定性达标。两条近频分量叠加产生拍动。
3. 从有代表性的一次训练弹拨取得相位关系，分别估计左右声道增益、相位与相关性。搜索 1.5、3、6 毫秒起音过渡，第一弦额外测试高频短时柔化，约 40 毫秒恢复。
4. 从训练录音估计 120–2400 Hz 谐波间的短时残差特征，程序合成后保留前 1.5 秒双声道 Float32。第四弦 V3.1 另对录音支持不足的 11 个弱分量缩短慢衰减，避免把弱频带外推成持续嗡声。
5. Stage 2 的力度实验在原有合成音上做受限泛音增益调整，保留相位与拍动。按弦素材则逐音切分、保留原始电平、末尾约 0.65 秒淡出。调用 position 走实录轮替，调用实验性 fret 走空弦移调，两种路径听感不同。

[空弦拟合方法](../1.x/VALIDATION.md) · [第四弦修正记录](../1.x/Sources/ElectricPipaKit/Resources/provenance.json) · [力度拟合脚本](../../attack-enhancement/scripts/deliver.py) · [旧包导出脚本](../1.x/Sources/PipaRender/main.swift)

### 2.3 得到了什么效果

| 弦 | 空弦拟合基频 | 有效模态数 | 邻频对数 | 起音过渡 |
|---|---:|---:|---:|---:|
| 一 | 221.440 Hz | 44 | 8 | 3 ms |
| 二 | 165.255 Hz | 59 | 3 | 3 ms |
| 三 | 147.190 Hz | 66 | 6 | 6 ms |
| 四 | 110.585 Hz | 90 | 2 | 6 ms |

旧版重点保留空弦的立体声、衰减和拍动。按当时 ZOOM0007 的开发指标，从早期第二轮到第三轮，二、三、四弦的起音组合误差分别从 0.577、0.670、0.709 降至 0.561、0.615、0.681，第一弦则从 0.680 增至 0.692。一至三弦的多分辨率频谱误差有所增大。第四弦后续还做了 V3.1 修正。这里的起音指标是当时定义的频谱与包络组合误差，不能与本报告后文的 dB 数字横比。[历史评估](../1.x/VALIDATION.md)

1.1.0 增加了实录按弦长尾，避免早期短样本在约 2.8 秒结束。第三、四弦六个低中高位置的同场次频谱距离从旧移调版的 0.824–1.374 降至实录候选的 0.197–0.436。改善来自直接使用另一遍真实弹拨，只支持对这组样本的判断。未实测品位仍缺少独立的按弦音色模型。[一、二弦长尾](../1.x/VALIDATION.md) · [三、四弦长尾](../1.x/VALIDATION.md)

历史验证中，四弦各 6 秒的 Swift 输出与已验收合成参考 WAV 对比，最大绝对误差约 6.15 × 10⁻⁸。1.1.0 的 5 项 XCTest 和 iOS 模拟器构建通过。这个误差反映移植一致性，不能换算为真实琵琶相似度。[验证记录](../1.x/VALIDATION.md) · 发布 ZIP 未随本库收录

## 3. ElectricPipaKit-2.0.0 的数据、方法与效果

### 3.1 录音数据和覆盖范围

[录音仓库](https://github.com/ZehuiWU2009/ElectricPipa-Recordings)将数据分成三阶段。Stage 2 包含空弦力度、低中高按弦及演奏技法等录音。Stage 3 用于本次逐位置拟合，实际输入为本地 20261216 录音目录下 ZOOM0041–0046 的切分文件。

| 项目 | 实际数据 |
|---|---|
| 录音规格 | 48 kHz、24 bit、立体声。单音约 4.22–8.30 秒，含起音前预留时间 |
| 录音数 | 131 个单音、1 段环境声。中力度、弹奏技法 |
| 位置 | 每弦空弦、相5、品1、3、6、9、12、15、18、21、24，共 11 个 |
| 训练和对照 | 第 1、3 遍用于拟合，第 2 遍用于对照。第四弦品15只有第 1、2 遍，训练依据较弱 |
| App 覆盖 | 4 弦 × 32 位置，共 128 个音。其中 44 个实测、80 个插值、4 个最高品外推 |

弦号从第一弦最细到第四弦最粗。App 的 fret 表示相对空弦的半音数。空弦为 0，相1–6 为 1–6，品1–25 为 7–31。品18对应 fret 24，品24对应 fret 30。品25沿用品24的音色参数并升高一个半音。

录音定弦与标称音高存在差异。第三弦品21三遍均有约 657 Hz 的强峰，而 App 标称约 698 Hz。品24录音也有偏移。实录对比保留原始音高，模型按目标音高合成，第四弦品18沿用已认可的专门拟合。个别对比包含音高差异，判断音色时需一并考虑。

第 2 遍录音在多轮方案筛选中反复用于试听和评价，属于同场次开发验证集。44 个位置的指标不能直接外推到其余 84 个位置、其他演奏力度、技法或录音场次。

### 3.2 从空弦移调到逐位置拟合

早期方案从空弦移调，再用低、中、高三个位置修正泛音增益和衰减。高把位仍偏尖锐。以当时第四弦高把位为例，发声后 50–500 毫秒内，3–20 kHz 相对 0–3 kHz 的能量比，实录为 −26.85 dB，旧模型为 +2.09 dB，放宽高泛音衰减限制并重估残差后降至 −22.89 dB。这个结果属于早期三锚点试验，不能当作 V2.0 的误差。[原始试验数据](../../attack-enhancement/data/all_notes/manifest.json)

Stage 3 模型按各弦各位置分析录音。先检测起点，用前几个谐波共同定位基频，再在各谐波附近搜索实测峰值。每个位置最多分析 24 个分音，保留频率、相位和随时间变化的振幅。超过合成频率上限的分音跳过。通过复数解调提取分音包络，对主要分音进一步追踪振动起伏。

### 3.3 弦音震荡与长尾

第四弦品18是我听感确认的重点位置。第一轮在两遍训练录音中寻找重复出现的邻近频率。第二轮对基音附近约 439.70 Hz 与 441.06 Hz 两个振动成分分别拟合相位、初始强度和衰减速率，频差约 1.36 Hz。发声约 0.15–2 秒内，去趋势后的基音包络起伏从最初的 0.90 dB，经固定拍动的 2.24 dB，达到动态双频的 3.12 dB，实录为 3.45 dB。[动态参数](../../attack-enhancement/params/param_pack.json)

其他位置主要跟踪六个强分音的实测振幅，前段约每 20 毫秒、后段约每 100 毫秒一个控制点。训练录音短于八秒时，末端可用信息有限。第四弦品18的双频结果只代表该位置。

### 3.4 起音与噪声

强化义甲版给所有位置加了提前触发的碰撞和摩擦层。以正式起点前 9 毫秒与随后 30 毫秒的能量比衡量，实录中位数为 −30.31 dB，强化版为 −3.37 dB。轻量版降到 −29.19 dB，但我仍听到噪声。复查发现基础合成器在起音后约 90 毫秒内还叠加了四频段随机噪声。

B 版移除两层附加声音，保留模态振动，前 2 毫秒施加线性淡入，前 4 毫秒再乘正弦平方淡入。两道淡入会削弱前几毫秒的冲击。后续 2.1 实验针对这一局限开展。[B 版生成脚本](../../attack-enhancement/scripts/make_final6.py)

### 3.5 参数导出和实时播放

实测点之间插值分音频率相对基频的比例、包络及相位，按目标音高生成各位置参数。Swift 包内的 clean.json 存储每音增益和每个振荡器的频率、相位、时间节点及振幅。若干特殊拍动分量在导出时展开成独立振荡器。App 运行时逐帧合成，音源资源中没有整音 WAV 或起音录音片段。[全品位拟合](../../attack-enhancement/scripts/build_param_pack.py) · [导出脚本](../../attack-enhancement/scripts/render_param.py) · [Swift 内核](../2.0.0/Sources/ElectricPipaKit/PipaModel.swift)

### 3.6 最终听感和取舍

我确认第四弦品18的起伏感已出现，随后认为去除附加碰撞与噪声的 B 版最接近目标。相对 1.x 的主要收益是所有位置可通过参数合成和连续选位，减少按弦录音库依赖。代价是起音宽带成分减少、音像收窄。2.0.0 的单声道和 1.x 的双声道，以及两次不同录音条件，都会影响听感。没有对两代包在同一独立测试集上做完整盲测。

[四弦 B 版连续音阶](../../attack-enhancement/audio/final6_ABC/) · [B 版与实录逐音对比目录](../../attack-enhancement/audio/final6_ABC/)

## 4. V2.0.0 发布验证

| 检查项 | 结果 |
|---|---|
| Swift 波形核对 | 128 音，每音 384,000 帧，48 kHz、8 秒 |
| 最差单音 RMS 误差 | 2.7452 × 10⁻⁷，按满幅 1 计 |
| 最大逐采样绝对误差 | 1.7013 × 10⁻⁵ |
| 对齐口径 | 跳过 B 版参考 WAV 开头的 960 帧预留静音，即 20 毫秒。原始录音的起点检测另行执行 |
| 构建 | iOS Release 目标构建通过，未做实体 iPhone 播放验证 |
| 播放 | iOS 17+、macOS 13+。单声道合成，离线双声道左右相同。力度控制增益，默认 8 复音 |

波形测试验证的是 Swift 包与已选 B 版试听的一致性。真实乐器还原程度由下文的实录对照与听感评价判断。[ZIP 校验值](SHA256SUMS)

## 5. GitHub 工程对照与偏差来源

基准为 [ElectricPipa 提交 8b4a940](https://github.com/ZehuiWU2009/ElectricPipa/tree/8b4a9405eb2197b00e722e9ca630faa70f8b5645)。默认实测模态引擎使用空弦分音移调、快慢衰减、邻频拍动、立体声相位和交感共振。仓库注明其 1.5 秒残差为程序生成的低中频成分。按弦录音播放开关默认关闭。仓库记录可以核实资源和引擎，尚不足以逐音追溯全部 Stage 2 训练文件。[资源说明](https://github.com/ZehuiWU2009/ElectricPipa/blob/8b4a9405eb2197b00e722e9ca630faa70f8b5645/Core/KitResources/provenance.json)

首次对照固定拨弦位置 0.5 并混为单声道，我听后觉得声音偏细。复核后通过 PipaGeometry 和 PipaAudioCore 模拟点击各品中心，空弦取琴尾区域，力度 0.85、明亮度 0.5、主增益 0.5，保留双声道。按钮路径与首次混单声道之前的输出一致。琴面路径会随触点改变泛音权重。编译临时副本时为字节读取闭包补了类型标注。离线输出尚未与我的设备的实际触点、设置及播放链路校准。[回调渲染代码](../../attack-enhancement/scripts/render_app.swift)

旧对照中关闭残差后，各弦前 15 毫秒总能量变化的中位数均不足 0.1 dB。这个实验只衡量能量，无法单独确定听到的厚度或材质感来源。

## 6. V2.1 离线实验

方案6从训练录音估计九频段残差能量，使用滤波随机激励补足起音。其频谱平坦度更接近实录，但听感出现新噪声。最新候选取消附加激励，将双重淡入改为约 1 毫秒平滑淡入，再用训练录音估计 10 个增益控制点，采用余弦过渡，60 毫秒后恢复 V2.0 波形。[方案6实验](../../attack-enhancement/scripts/make_final5.py) · [纯包络实验](../../attack-enhancement/scripts/make_final4.py)

### 6.1 评价方法

每个音分别计算前 4、15 毫秒 RMS 与 50–150 毫秒 RMS 之比，取 20 倍常用对数。频谱平坦度用前 15 毫秒单声道信号，乘 Hann 窗后去掉直流，对幅度谱计算几何均值与算术均值之比。统计时先逐位置计算与实录的绝对误差，再取 44 项中位数。误差越小表示该项更接近实录。试听文件另按 150–500 毫秒主体 RMS 匹配响度。

以下数据采用重新检查后的实录起音对齐口径。GitHub 首轮单声道对照不计入新版双声道听感排名。

### 6.2 结果与取舍

| 方案 | 前 4 ms 误差中位数（dB） | 前 15 ms 误差中位数（dB） | 平坦度误差中位数 | 状态 |
|---|---:|---:|---:|---|
| 2.0.0 B 版 | 7.57 | 2.16 | 0.1089 | 已交付 |
| 仅缩短淡入 | 4.31 | 2.07 | 0.1093 | 诊断用 |
| 短残差试验 | 2.66 | 1.08 | 0.0783 | 含训练实录残差 |
| 方案6 参数化瞬态 | 2.43 | 0.92 | 0.0295 | 因新增噪声排除 |
| 纯包络候选 | 2.72 | 1.14 | 0.1091 | 待试听确认 |

纯包络候选在前 4 毫秒、前 15 毫秒、平坦度三项分别有 39、42、17 个位置更接近实录。其收益主要在起音强弱，未充分恢复触弦的宽带质感。能量指标与听感必须分别判断。我仍以 2.0.0 作为发布版本。

### 6.3 试听索引

- [GitHub 工程直出](../../attack-enhancement/audio/final6_ABC/) · [单声道、双声道按钮、双声道琴面对照](../../attack-enhancement/audio/final6_ABC/)
- [四个代表音](../../attack-enhancement/audio/final6_ABC/)依次选第一弦空弦、第二弦品6、第三弦相5、第四弦品18。
- 全部实测位置按实录、GitHub 琴面、2.0.0、纯包络候选的顺序播放。[一弦](../../attack-enhancement/audio/final6_ABC/) · [二弦](../../attack-enhancement/audio/final6_ABC/) · [三弦](../../attack-enhancement/audio/final6_ABC/) · [四弦](../../attack-enhancement/audio/final6_ABC/)

## 附录：44 个位置的起音明细

前 15 毫秒相对能量，单位 dB。最后一列为旧绝对误差减去候选绝对误差，正值表示候选更接近实录。按未舍入数据计算。[原始指标与包络参数](../../attack-enhancement/results/param_smooth.json) · [前期实验指标](../../attack-enhancement/results/trio_score.json)

| 弦 | 位置 | 实录 | 2.0.0 | 纯包络候选 | 误差减少 |
|---|---|---:|---:|---:|---:|
| 1 | 空弦 | 3.82 | 1.44 | 2.34 | +0.90 |
| 1 | 相5 | 0.31 | -1.78 | -0.62 | +1.17 |
| 1 | 品1 | 5.24 | 4.07 | 4.91 | +0.84 |
| 1 | 品3 | 1.96 | -0.09 | 1.04 | +1.13 |
| 1 | 品6 | 3.20 | 2.40 | 3.24 | +0.77 |
| 1 | 品9 | 5.80 | 4.09 | 5.56 | +1.47 |
| 1 | 品12 | 7.39 | 6.38 | 7.08 | +0.70 |
| 1 | 品15 | 11.20 | 10.67 | 11.32 | +0.42 |
| 1 | 品18 | 3.37 | 2.43 | 3.61 | +0.71 |
| 1 | 品21 | 18.38 | 14.50 | 15.25 | +0.76 |
| 1 | 品24 | 12.83 | 12.76 | 13.59 | -0.69 |
| 2 | 空弦 | 4.36 | 0.51 | 3.42 | +2.91 |
| 2 | 相5 | 8.71 | 7.03 | 7.97 | +0.94 |
| 2 | 品1 | 3.95 | -2.17 | -0.21 | +1.97 |
| 2 | 品3 | 3.80 | 1.35 | 2.45 | +1.10 |
| 2 | 品6 | 6.35 | 4.82 | 6.32 | +1.50 |
| 2 | 品9 | 6.89 | 0.64 | 2.37 | +1.73 |
| 2 | 品12 | 12.45 | 11.19 | 12.01 | +0.82 |
| 2 | 品15 | 7.45 | 3.90 | 4.96 | +1.05 |
| 2 | 品18 | 12.36 | 10.28 | 11.36 | +1.08 |
| 2 | 品21 | 6.16 | 0.75 | 2.54 | +1.79 |
| 2 | 品24 | 4.10 | 1.42 | 2.64 | +1.23 |
| 3 | 空弦 | 4.78 | -0.50 | 1.29 | +1.79 |
| 3 | 相5 | 4.08 | 1.22 | 2.14 | +0.92 |
| 3 | 品1 | 7.22 | 4.18 | 5.87 | +1.69 |
| 3 | 品3 | 4.54 | 3.49 | 4.28 | +0.79 |
| 3 | 品6 | 5.32 | -0.33 | 1.52 | +1.85 |
| 3 | 品9 | 9.53 | 8.83 | 10.07 | +0.17 |
| 3 | 品12 | 4.51 | 3.50 | 4.26 | +0.76 |
| 3 | 品15 | 2.51 | 1.99 | 2.72 | +0.31 |
| 3 | 品18 | 8.93 | 5.87 | 7.14 | +1.27 |
| 3 | 品21 | 18.29 | 17.00 | 18.62 | +0.97 |
| 3 | 品24 | 5.05 | 6.46 | 7.88 | -1.43 |
| 4 | 空弦 | 7.00 | 4.78 | 5.72 | +0.94 |
| 4 | 相5 | 3.48 | 2.04 | 3.35 | +1.31 |
| 4 | 品1 | 6.80 | 3.03 | 5.11 | +2.08 |
| 4 | 品3 | 5.04 | -1.05 | 1.59 | +2.63 |
| 4 | 品6 | 10.02 | 1.81 | 4.18 | +2.36 |
| 4 | 品9 | 7.06 | 3.84 | 5.20 | +1.36 |
| 4 | 品12 | 10.91 | 6.28 | 7.77 | +1.48 |
| 4 | 品15 | 5.52 | -2.02 | 0.30 | +2.31 |
| 4 | 品18 | 5.75 | 4.80 | 6.03 | +0.67 |
| 4 | 品21 | 6.84 | 1.16 | 3.00 | +1.85 |
| 4 | 品24 | 8.24 | 6.18 | 7.78 | +1.60 |

报告内的本地链接以本文件所在的 Distribution 目录为基准。单独转发 Markdown 时正文和数据表可独立阅读，试听及源码链接需要对应的项目文件。
