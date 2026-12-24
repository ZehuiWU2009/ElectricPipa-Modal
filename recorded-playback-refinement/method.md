# Refining the Recorded Playback Voice of ElectricPipa: From Raw Takes to a Seamless 44-Anchor Bank

> This document is in English first, then Chinese.
> Methodological record for the forthcoming paper on measured Pipa playback and anchor-seam timbre continuity.
> Subject: the 44 stage-3 recorded anchors (ZOOM0041–0046, 2026-12-16) as shipped by the ElectricPipa app, v2.27–v2.31 (2026-12-22 to 2026-12-24), with the v2.32–v2.34 full-range comparison in §7.
> I performed the recording, diagnosis, offline processing and listening myself. This document records the criteria, the numbers, the rejected alternatives and the limits of the evidence.

> Repository boundaries: [ElectricPipa-Recordings](https://github.com/ZehuiWU2009/ElectricPipa-Recordings) supplies the stage-3 split files, CC BY 4.0; [ElectricPipa](https://github.com/ZehuiWU2009/ElectricPipa) is the app that ships the exported WAV bank, `Scripts/export_stage3_notes.py` and `Core/RecordedNotes/stage3-notes-manifest.json`; [ElectricPipa-Modal](https://github.com/ZehuiWU2009/ElectricPipa-Modal) holds the fitted kits and the method records. This directory is a method record only: no raw recordings, no app code, no audio shipped.

---

## 1. Background and scope

The 2.0.0 modal kit (`modal-fitting/2.0.0/`, `clean.json`) covers all 128 positions of the instrument from 44 measured anchors plus 80 interpolations and 4 extrapolations. The `final6` attack layer (`attack-enhancement/`) restores the pick transient on those 44 anchors as a measured residual. Both are model-based: the sustained body is a sum of damped sinusoids.

From v2.26 to v2.33 the app's 2.0 modal voice played cleaned takes by default, with positions outside the recorded bank using their own fitted 2.0.0 recipe; the waveguide model remains the separate option in the sound picker. Between v2.28 and v2.31 the app played the nearest take at every fret, v2.32 restored recorded playback to the 44 anchors only, and v2.34 turned the recorded switch off by default so all 128 positions share the fitted voice with the 128-entry `final6` layer. At those anchors `PipaKitSynth.pluck` returns before the oscillator voice, so neither the `clean.json` oscillators nor the `final6` residual sound there while the recorded setting is on. The other 84 positions play their fitted 2.0.0 recipe with an interpolated `final6` attack layer added at app v2.33, and when the recorded switch is off all 128 positions play the fitted voice with its `final6` layer, measured on 44 anchors and interpolated on the other 84. The recorded branch is nevertheless built directly on the earlier work: `Scripts/export_stage3_notes.py` levels every take against `MODEL_RMS`, the 44-anchor RMS table measured from `PipaKitSynth` at default velocity and masterGain, and the 44-anchor quality criteria established during the attack experiments govern take selection and neighbour substitution. In the app, the recorded player is attached inside `PipaKitSynth` and shares its render loop and master gain with the model. This branch brought its own set of problems: device hum, wrong levelling, bad takes, and abrupt timbre steps at the boundaries between anchors. Versions v2.27 through v2.31 are the complete diagnostic and correction cycle for that recorded bank. The fitted kit and the attack layer were not modified in this cycle.

The attack-enhancement line is documented separately in [`../attack-enhancement/docs/method.md`](../attack-enhancement/docs/method.md). Chronologically it came before this work: it extracts a residual from the same stage-3 takes and overlays it on the 2.0.0 model output, and the fixed-parameter `final6` layers shipped in the app at v2.25. The recorded voice followed at v2.26, playing cleaned takes directly with no oscillators and no residual overlay. The two therefore continue one line of work on the same 44 anchors of ZOOM0041–0046; at runtime the recorded take and the fitted note are chosen by position inside the same engine rather than cascaded.

The practical goal was not to make the recorded voice sound "better" in the abstract, but to remove audible discontinuities without changing pitch, timing, perceived loudness, or the tail noise floor of the other 39 anchors.

## 2. Data, string indexing and playback path

Stage 3 (ZOOM0041–0046, recorded 2026-12-16) contains 11 frets × 4 strings × 3 takes = 132 single notes. The recorded anchor frets are `[0, 5, 7, 9, 12, 15, 18, 21, 24, 27, 30]`, corresponding to the open string, xiang 5, and pins 1/3/6/9/12/15/18/21/24. Every exported file is 4.3 s, 48 kHz, 16-bit stereo.

**String indexing.** This was the source of a major error (v2.29) and is stated explicitly:

| App index | String name | File label | Open MIDI | Open pitch |
|---|---|---|---|---|
| 0 | Chan, thickest, fourth string | `s4` | 45 | A2, 110 Hz |
| 1 | Lao, third string | `s3` | 50 | d3, 146.832 Hz |
| 2 | Zhong, second string | `s2` | 52 | e3, 164.814 Hz |
| 3 | Zi, thinnest, first string | `s1` | 57 | a3, 220 Hz |

A recording pin number is `fret - 6`, so the listening pins 7–8 and 10–11 on the first string map to anchor transitions `f12 → f15` and `f15 → f18`.

**Playback.** `PipaKitSynth.pluck` enters the recorded player only when `clampedFret` is one of the 11 anchors on that string; the other 84 positions fall through to their own fitted 2.0.0 recipe plus the interpolated `final6` attack layer added at v2.33. `recordedPitchRatio` applies a small playback-rate correction to land on the app's nominal pitch, and `PipaRecordedPlayer` advances its read head by `48000 / outputSampleRate` so a 44.1 kHz audio session does not transpose the recording.

## 3. Offline export chain

`Scripts/export_stage3_notes.py` is the single deterministic source of the 44 WAV files and the manifest. For each take:

1. Cut 0.25–4.55 s of the split file (0.05 s of silence before the attack, 4 s of note), 48 kHz stereo.
2. Clean each channel with a 4th-order zero-phase 100 Hz high-pass, then blend in a 2nd-order zero-phase 4 kHz low-pass linearly from 0.5 s to 1.5 s.
3. Score the take by pitch error, 2–10 kHz tail noise beyond −55 dBFS, and sub-100 Hz rumble beyond −80 dBFS after cleaning; take overrides handle cases the score misses.
4. Level the 0.05–0.55 s RMS to `2 × MODEL_RMS[string][fret]`. The factor of two is required because the recorded player mixes before `masterGain`, whereas `MODEL_RMS` was measured at the synth's final output with `masterGain = 0.5`.
5. Write 16-bit stereo WAV and record source, take, cents, pitch, noise, rumble, trim and peak in `stage3-notes-manifest.json`.

Only narrow harmonic peak amplitudes were used for timbre judgements, never band-averaged dB. For a note at measured fundamental `f0`, the H1–H8 amplitudes are the narrow peaks inside `k·f0 ± 4%` over 0.05–0.55 s. Their normalised shares form the harmonic shape, and the distance between two shapes is the RMS of their `log10` differences. Decay is the level drop from 0.05–0.55 s to 0.9–1.9 s, and tail noise is the 2–10 kHz spectral level in an 8192-sample Hann window at 3.0 s.

## 4. Version-by-version diagnosis and correction

### v2.27 — Pin 12 reconnected, device hum removed

Pin 12 was the only fret between two recorded regions, leaving one internal fret to fall back to the fitted model. The mid-region coverage was extended to six semitones so pins 11–13 all play the real instrument. A 48.8 Hz device hum was audible in the tail of both the recorded notes and the final6 layer; a 100 Hz 4th-order zero-phase high-pass on load reduced the hum band by about 20 dB while costing less than half a decibel at the lowest recorded fundamental and leaving the attack unmoved.

### v2.28 — Stage 3 replaces the three-position bank

The 12 long takes from stage 2 were replaced by 44 stage-3 per-fret takes, shrinking the maximum pitch stretch from 41% to about 12% and removing four timbre jumps at the old anchor boundaries. Total bundle size went from 25.7 MB to 34.6 MB. The playback rate was found to be hard-coded to 48 kHz; adding `48000 / outputSampleRate` reduced the 44.1 kHz session error from about 145 cents to under 0.1 cent.

### v2.29 — Correct string assignment for levelling

The `MODEL_RMS` table had its four rows shifted by one string because the Swift probe that produced it labelled app strings 0–3 as `s3…s0` instead of `s4…s1`. All 44 takes had been levelled against another string's target, with the second string at fret 27 about 7.5 dB too quiet. Re-measuring all 44 targets with the corrected labels and re-exporting brought every anchor within 0.89 dB of its target, median −0.33 dB, with no clipping; the same fret on the second string gained about 10 dB in the tail.

### v2.30 — Three upper-fret problems

- The third string at fret 27 had `MODEL_RMS['s3'][9] = 0.0092`, an outlier from the 2.0.0 fit at that anchor (SNR 4.6, fundamental-share check failed), roughly 8.5 dB below its neighbours at fret 24 and fret 30. It compressed a healthy take to 0.358×. Interpolating 0.0255 between the two neighbours restored the attack RMS to 0.0493 with a 0.433 peak.
- The automatic take score only looked at pitch error and 2–10 kHz tail noise, so it let two flawed takes through. The second string at fret 18 took take 3 with strong non-harmonic resonances at 541 / 809 / 1349 / 1622 Hz, about 10 dB above the other takes; it now uses take 1. The first string at fret 27 took take 2 with −76.4 dBFS sub-100 Hz rumble and take 3 with a late spike; it now uses take 1 plus seven narrow room-mode notches, a second high-pass and an early tail fade on that file alone.
- `rumble_db()` and multi-point tail noise were added to the exporter, and `rumbleDb` to the manifest. Only three WAV files changed; the other 41 were byte-identical to v2.29.

### v2.31 — Neighbour substitution and first-string seam unification

**Fourth string, pin 9 and pin 21.** Pin 9 moved to take 1. At pin 21 (fret 27), all three takes lost the fundamental into the noise floor within 1.5 s, so none could be salvaged by filtering. The anchor is now resampled from the healthy fret-30 take of the same string by `length_ratio = src_hz / target_hz = 1.24531` (651.61 → 523.23 Hz), with `substitutedFrom` and `resampleRatio` recorded in the manifest. An earlier attempt using fret 24 instead of fret 30 was rejected on listening.

**Diagnosis of the first-string seams.** The transitions at pins 7–8 and 10–11 correspond to anchors `f12 → f15 → f18`. Harmonic shares over 0.05–0.55 s were:

| Anchor | Current take | H1 share | H2 share | Notable feature | Decay, dB |
|---|---|---|---|---|---|
| f12 | t3 | 4.3% | 54.7% | all three takes H1 2.4–4.3%, H2 48–58% | −18.1 |
| f15 | t3 | 32.6% | 22.6% | H4 spike at 2114 Hz, 25.3% of H1–H8 (t1/t2: 6–8%) | −26.6 |
| f18 | t2 | 54.4% | 18.3% | weak upper partials, dark and pure | −28.0 |

So the first seam is a fundamental deficit at f12, and the second seam is an isolated H4 spike at f15 plus a rapid darkening toward f18. The decay also stepped down by 8.5 dB and 1.4 dB.

**Take-only scan.** All 27 combinations of the three takes were scored by log harmonic-shape distance on the two seams plus decay and penalty terms. The best pure-take combination (`t3 / t2 / t3`) reached 0.452 / 0.427 against the current `t3 / t3 / t2` at 0.454 / 0.562. Take replacement removes the 2114 Hz spike but cannot close the f12 → f15 gap because every f12 take shares the same missing fundamental.

**Zero-phase harmonic equalisation.** For a take with harmonic shares `s_k`, target shares `t_k`, and strength `α`, the gain applied to harmonic `k` is `g_k = (t_k / s_k)^α`. Each gain is realised by adding `(g_k − 1) × B_k(x)`, where `B_k` is a 4th-order zero-phase Butterworth band-pass over `[0.96 k f0, 1.04 k f0]`. Since the band-passes sum to the original signal, the operation changes only those narrow harmonic bands: phase is preserved and the non-harmonic noise floor is left untouched.

The applied sequence is:

1. `f12` moves 60% toward the original `f15` shape, with `g_1` capped at +7 dB so the fundamental is not invented out of noise. Gains H1–H8: +7.0 / −2.6 / −4.9 / +0.5 / +0.4 / −2.5 / +4.2 / +0.6 dB.
2. `f12` tail is attenuated by a bounded exponential slope from 0.55 s to 2.20 s, then held flat. The slope is solved by bisection to hit −23.0 dB decay. It never amplifies the tail, and keeping the extra slope finite avoids both a premature cut-off and a change in the natural decay rate after 2.2 s.
3. `f15` uses take 2 and moves 45% toward the geometric midpoint of the finished `f12` shape and the unchanged `f18` shape.
4. `f18` uses take 3 with no processing.

**Result.** Shape distance falls from 0.454 / 0.562 to 0.209 / 0.355; decay becomes −23.0 / −24.9 / −26.0 dB, preserving a mild natural trend toward faster decay at higher frets; tail noise is −85.2 / −57.6 / −58.2 dBFS, never worse than before. Five WAV files differ from v2.30 (`s4_f15`, `s4_f27`, `s1_f12`, `s1_f15`, `s1_f18`), and the other 39 are byte-identical by SHA-256.

## 5. Rejected alternatives and negative results

These were tried and deliberately not shipped, and are kept here so the final choice is not mistaken for the only option that was considered.

- **Onset fade-in** (v2.27 era): an attempt to soften the attack of the noisy upper fourth-string notes. It produced no audible improvement and was rolled back.
- **60% spectral tilt on H2–H8 with decay alignment** (v2.27 era): applied to the f12 → f15 seam without touching H1. The effect was limited and the files were restored before re-export. The later diagnosis showed why: the main discontinuity was the H1/H2 ratio, which this experiment did not address.
- **Adjacent-anchor substitution from fret 24** for the fourth string at fret 27: produced a worse timbre match than fret 30 and was discarded.
- **Uncapped fundamental lift (v3 candidate)**: lifting f12 H1 by +11.4 dB raised its H1 share to 17.6% but also lengthened its sustain to −11.1 dB, far from its neighbours. Forcing the decay back to −24.9 dB drove the 3.0 s tail noise down to −128.5 dBFS, sounding cut off.
- **Three-way geometric-mean equalisation with decay alignment (v2 candidate)**: pulling all three anchors toward a common mean improved harmonic distance but amplified the f15 and f18 tails by 6–10 dB, raising tail noise from −57.9 / −61.2 to −51.5 / −50.9 dBFS. That would have risked the hiss the earlier versions had worked to remove.
- **Tail-boosting decay alignment**: any slope that slows a decay also amplifies its noise floor. The shipped method is explicitly one-sided and only attenuates.

## 6. Reproduction, evidence limits and paper notes

The complete chain is reproducible from the stage-3 split files by running `python3 Scripts/export_stage3_notes.py` in the ElectricPipa project. `TAKE_OVERRIDES`, `ANCHOR_SUBSTITUTES` and `S1_UNIFY` in that script hold the frozen choices; `Core/RecordedNotes/stage3-notes-manifest.json` records the source take, substitution ratio, pitch, level, noise and rumble for every file. The listening comparison that led to the v2.31 choice is `s1_pin7_11_timbre_unify_compare.wav` in the local output folder (baseline / take-swap / unified, each playing pins 6–13).

**Limits.** All listening judgements come from a single listener, with no blind ABX test and no listening panel; the harmonic, decay and noise numbers are objective but the acceptance threshold is subjective. The 44 anchors cover only 11 of the 32 frets per string; the other 84 positions of the 2.0.0 modal kit have no recordings of their own, and results on these anchors cannot be extrapolated to them. Their `final6` attack layers since v2.33 are adjacent-anchor interpolations, not measured residuals. The recorded voice and the fitted modal kit still differ in sympathetic resonance, because the engine's sympathetic resonators sit at the open-string frequencies. The harmonic equalisation is applied offline to three specific recordings, not to the synthesis model, so it is a signal-preparation step rather than a physical modelling result.

## 7. Full-range comparison: v2.31 extrapolated takes vs the v2.32/v2.33 fitted voice

At app v2.34 the recorded switch was turned off by default. To compare the two complete 128-position voices rather than only the 44 anchors, both were rendered through the real Swift kernels at 48 kHz, 0.85 velocity, neutral brightness and pluck position, 2.0 s per note with 80 ms of damping and flush between strikes. Voice A is the v2.31 `PipaKitSynth` with `PipaRecordedNotes.nearestFret(for:)` restored and the recorded switch on; voice B is the current `PipaKitSynth` with the recorded switch off, that is `clean.json` plus the 128-entry `final6` layer. Both include the same sympathetic resonators and `masterGain = 0.5`. The listening files are `v231_vs_v232_128notes_compare.wav` (A then B, all 128 positions in string order s4 to s1) and `v231_vs_v232_seams_compare.wav` (18 notes around the s4 and s1 anchor seams).

| Metric over 128 positions | A · v2.31 recorded + extrapolation | B · v2.32/v2.33 fitted + final6 |
|---|---|---|
| Pitch error vs nominal, harmonic-weighted median (cents) | −4.00 (p95 1.15, range −22.0 to 10.0) | 0.01 (p95 7.88, range −8.3 to 10.3) |
| Level 0.05–0.55 s (dBFS), median / spread | −35.03 / 8.51 dB | −33.29 / 11.47 dB |
| Peak (dBFS), median / max | −17.99 / −13.28 | −13.93 / −7.70 |
| Decay 0.35–0.55 → 0.9–1.9 s (dB), median | 7.73 | 9.70 |
| Onset latency (ms), median / max | 26.86 / 50.06 | 0.00 / 0.81 |
| Best 15 ms transient / steady (dB), median | 9.03 | 11.71 |
| 2–10 kHz tail at 1.4–1.9 s (dBFS), median | −102.98 | −96.36 |
| 20–100 Hz rumble at 0.05–0.55 s (dBFS), median | −65.63 | −45.40 |
| Harmonic-shape distance, adjacent frets, median / p95 / max | 0.037 / 0.552 / 0.854 | 0.141 / 0.330 / 0.607 |
| Level step between adjacent frets, median / p95 / max (dB) | 0.24 / 2.74 / 4.37 | 0.61 / 2.55 / 6.02 |
| Decay step between adjacent frets, median / p95 / max (dB) | 0.46 / 6.25 / 10.47 | 0.64 / 3.81 / 7.19 |

Two results drive the choice of B. First, the seam distribution: under A, 84 of the 124 adjacent-fret pairs share one source anchor and have a median harmonic-shape distance of 0.029, but the 40 pairs that cross an anchor switch jump to 0.422 median, 0.754 p95 and 0.854 max. Under B the 124 pairs sit at 0.141 median and 0.330 p95 with no cliff; the mean distance is nearly the same (0.187 vs 0.167) but the worst-case step is much smaller. Second, timing and pitch: A stretches 84 positions by a median 5.61% and up to 12.25%, which pulls the harmonic-set pitch 4.00 cents flat on average and carries a 50 ms pre-roll into every strike; B starts at 0 ms and lands on nominal pitch. Against the cleaned stage-3 reference at the 44 anchors, high-passed at 200 Hz to remove the shared open-string sympathetic bed, A's harmonic-shape distance is 0.006 median and B's is 0.214, and A's attack ratio error is 0.04 dB against B's 2.85 dB. B's costs are a 1.7 dB higher median level, a 3.3 dB wider level spread across the 128 positions, a 20 dB higher 20–100 Hz rumble bed and a 0.214 median harmonic-shape distance to the real instrument at the anchors. None of these is a blind listening test; they are the objective criteria behind the single-listener decision.

---

# ElectricPipa 实录音色的打磨：从原始 take 到无缝的 44 锚点录音库

> 本文档英文在前、中文在后。
> 为后续关于实测 Pipa 播放与锚点接缝音色连续性的论文准备的方法学记录。
> 对象：ElectricPipa App 随包发布的 44 个阶段三实录锚点（ZOOM0041–0046，2026-12-16），对应 v2.27–v2.31（2026-12-22 至 2026-12-24），第 7 节另附 v2.32–v2.34 的全音域对照。
> 录音、诊断、离线处理与试听均由我本人完成。本文记录判据、数值、被否方案与证据边界。

> 仓库边界：[ElectricPipa-Recordings](https://github.com/ZehuiWU2009/ElectricPipa-Recordings) 提供阶段三切分文件，CC BY 4.0；[ElectricPipa](https://github.com/ZehuiWU2009/ElectricPipa) 是随包发布这套 WAV 录音库、`Scripts/export_stage3_notes.py` 与 `Core/RecordedNotes/stage3-notes-manifest.json` 的 App 工程；[ElectricPipa-Modal](https://github.com/ZehuiWU2009/ElectricPipa-Modal) 保存拟合套件与方法记录。本目录只放方法记录：不含原始录音、不含 App 代码、不附带音频。

---

## 1. 背景与范围

2.0.0 模态套件（`modal-fitting/2.0.0/`，`clean.json`）由 44 个实测锚点、80 个插值与 4 个外推覆盖全部 128 个音位；`final6` 起音层（`attack-enhancement/`）以实测残差恢复这 44 个锚点的拨片瞬态。两者都属于模型合成：稳态是多路衰减正弦之和。

自 v2.26 至 v2.33，App 的 2.0 模态音色默认播放清洗后的录音，录音库未覆盖的音位走各自的 2.0.0 拟合配方，音色选择器里的另一项是波导模型。v2.28 至 v2.31 期间每个品位都取最近锚点发声，v2.32 改回只在这 44 个锚点播实录，v2.34 又默认关掉录音开关，让 128 个音位统一走拟合音色与 128 条 `final6` 起音层。在这 44 个锚点上,`PipaKitSynth.pluck` 在调用振荡器声部之前就返回,因此 `clean.json` 振荡器与 `final6` 残差不发声;其余 84 个音位播各自的 2.0.0 拟合配方,并叠加 App v2.33 起补齐的插值 `final6` 起音层。关掉「按弦用实测录音」开关或录音尚未读完时,全部 128 个音位走拟合音色与 `final6` 层,其中 44 个实测、84 个由相邻锚点插值。这条实录分支虽绕过振荡器与残差，却直接建立在前面的工作之上：`Scripts/export_stage3_notes.py` 用 `MODEL_RMS` 给每段录音校平，这张 44 锚点电平表实测自 `PipaKitSynth` 在默认力度与 masterGain 下的输出；起音实验阶段建立的 44 锚点质量判据则决定 take 选择与相邻锚点替代。在 App 内，实录播放器挂在 `PipaKitSynth` 里，与模型共用同一渲染循环和 masterGain。这条分支也带来自己的问题：设备嗡声、电平校错、坏 take，以及锚点边界上的音色突变。v2.27 至 v2.31 就是这套实录录音库完整的诊断与修正周期。这一轮没有改动拟合套件与起音层。

起音增强那条线另见 [`../attack-enhancement/docs/method.md`](../attack-enhancement/docs/method.md)。它在时间上先于本文的工作：从同一批阶段三录音中提取残差，叠加回 2.0.0 模型输出，v2.25 把固定参数的 `final6` 层放进 App。实录音色随后在 v2.26 加入，直接播放清洗后的录音，不经振荡器，也不叠加残差。两者是在 ZOOM0041–0046 的同一批 44 锚点上先后承接的研究，运行时则在同一引擎内按音位择一发声，不级联。

目标不是抽象地让实录"更好听"，而是在不改变音高、时序、音量感和其余 39 段尾噪的前提下，消除可听的接缝。

## 2. 数据、弦号与播放路径

阶段三（ZOOM0041–0046，2026-12-16）有 11 品位 × 4 弦 × 3 take = 132 个单音。实测锚点内部 fret 为 `[0, 5, 7, 9, 12, 15, 18, 21, 24, 27, 30]`，对应空弦、相五与品 1/3/6/9/12/15/18/21/24。导出的每段为 4.3 s、48 kHz、16-bit 立体声。

**弦号映射**是 v2.29 出错的根源，在此明确写死：

| App 索引 | 弦名 | 文件标签 | 空弦 MIDI | 空弦音高 |
|---|---|---|---|---|
| 0 | 缠弦，最粗，四弦 | `s4` | 45 | A2，110 Hz |
| 1 | 老弦，三弦 | `s3` | 50 | d3，146.832 Hz |
| 2 | 中弦，二弦 | `s2` | 52 | e3，164.814 Hz |
| 3 | 子弦，最细，一弦 | `s1` | 57 | a3，220 Hz |

录音品号等于 `fret - 6`，所以一弦听感上的品 7→品 8 与品 10→品 11，对应锚点过渡 `f12 → f15` 与 `f15 → f18`。

**播放路径**：`PipaKitSynth.pluck` 只在 `clampedFret` 恰好是该弦 11 个锚点之一时进入实录播放器，其余 84 个音位落到各自 2.0.0 拟合配方，并叠加 v2.33 起补齐的插值 `final6` 起音层；`recordedPitchRatio` 做小幅播放速率修正落到标称音高。`PipaRecordedPlayer` 按 `48000 / outputSampleRate` 推进播放头，避免 44.1 kHz 会话把录音整体移调。

## 3. 离线导出链

`Scripts/export_stage3_notes.py` 是 44 段 WAV 与清单的唯一确定性来源。对每一遍 take：

1. 从切分文件裁 0.25–4.55 s，起音前留 0.05 s 静音，48 kHz 立体声。
2. 每声道先过四阶零相位 100 Hz 高通，再把二阶零相位 4 kHz 低通从 0.5 s 线性混入到 1.5 s。
3. 按音准误差、2–10 kHz 尾段底噪超过 −55 dBFS 的部分、清洗后 100 Hz 以下隆隆声超过 −80 dBFS 的部分打分；自动打分漏掉的情况用 take 覆盖表处理。
4. 把 0.05–0.55 s 的 RMS 校平到 `2 × MODEL_RMS[string][fret]`。系数 2 是必需的：录音播放器在 `masterGain` 之前混音，而 `MODEL_RMS` 是在 `masterGain = 0.5` 的合成器最终输出上测的。
5. 写 16-bit 立体声 WAV，并把来源、take、音分、音高、底噪、隆隆声、增益和峰值记进 `stage3-notes-manifest.json`。

音色判断只用窄带谐波峰幅，不用频带平均 dB。对实测基频 `f0` 的音，H1–H8 取 0.05–0.55 s 内 `k·f0 ± 4%` 的窄峰；归一化后作为谐波形状，两段形状的距离取 `log10` 差值的均方根。衰减定义为 0.05–0.55 s 到 0.9–1.9 s 的电平下降，尾噪为 3.0 s 处 8192 点 Hann 窗的 2–10 kHz 谱级。

## 4. 逐版诊断与修正

### v2.27 · 品12接上实录、滤掉设备嗡声

品12原本夹在两段实录之间，只剩一个内部品位掉回拟合模型。把中把位覆盖扩到六个半音后，品11–13 全部走真琴录音。录音里有 48.8 Hz 设备嗡声，在尾音里变成电流声，实录和 final6 层里都有；加载时加四阶零相位 100 Hz 高通后，嗡声频段降约 20 dB，最低按弦基频损失不到半分贝，起音没有搬位。

### v2.28 · stage3 替换三把位录音

12 段 stage2 长录音换成 44 段 stage3 按品录音，最大音高拉伸从 41% 收窄到约 12%，旧锚点边界的四处音色跳变消失，包体积从 25.7 MB 增至 34.6 MB。同时发现播放头硬编码 48 kHz，补上 `48000 / outputSampleRate` 后，44.1 kHz 会话的偏差从约 145 音分降到 0.1 音分以内。

### v2.29 · 按正确的弦校平

`MODEL_RMS` 四行错开一位，因为当初生成它的 Swift 探针把 App 弦号 0–3 标成 `s3…s0` 而不是 `s4…s1`。44 段全部拿别的弦的目标校平，二弦 fret 27 偏低约 7.5 dB。用修正标签重新测 44 个目标并重导后，每段偏差不超过 0.89 dB，中位 −0.33 dB，无削波；二弦同一位置尾音回升约 10 dB。

### v2.30 · 处理三处高把位问题

- 三弦 fret 27 的 `MODEL_RMS['s3'][9] = 0.0092` 是 2.0.0 拟合在该锚点的离群值（信噪比 4.6，基频占比不合格），比相邻两格低约 8.5 dB，把一条正常录音压到 0.358 倍。改成两邻居插值 0.0255 后，起音 RMS 回到 0.0493，峰值 0.433。
- 原来的自动打分只看音准和 2–10 kHz 尾噪，放过了两条坏录音。二弦 fret 18 的 take 3 在 541 / 809 / 1349 / 1622 Hz 有强非谐波共振，比另外两遍高约 10 dB，改 take 1；一弦 fret 27 的 take 2 有 −76.4 dBFS 的 100 Hz 以下隆隆声，take 3 尾段有突刺，改 take 1 并只对该文件加七道窄带房间驻波陷波、二次高通和提前淡出。
- 导出脚本增加 `rumble_db()` 与多点尾噪，清单增加 `rumbleDb`。只有三个 WAV 变化，其余 41 段与 v2.29 逐字节一致。

### v2.31 · 相邻锚点替代与一弦接缝统一

**四弦品 9 与品 21**：品 9 改 take 1。品 21（fret 27）三遍录音的基频都在 1.5 s 内掉进底噪，滤波救不回来，改为同弦健康的 fret 30 录音重采样，比例 `length_ratio = src_hz / target_hz = 1.24531`（651.61 → 523.23 Hz），清单记下 `substitutedFrom` 与 `resampleRatio`。此前试过 fret 24 作源，听感更差，弃用。

**一弦接缝诊断**：品 7→品 8 与品 10→品 11 对应 `f12 → f15 → f18`，0.05–0.55 s 的谐波占比如下：

| 锚点 | 当前 take | H1 占比 | H2 占比 | 特征 | 衰减 dB |
|---|---|---|---|---|---|
| f12 | t3 | 4.3% | 54.7% | 三遍 H1 均仅 2.4–4.3%，H2 占 48–58% | −18.1 |
| f15 | t3 | 32.6% | 22.6% | H4 在 2114 Hz 有尖峰，占 H1–H8 的 25.3%（t1/t2 仅 6–8%） | −26.6 |
| f18 | t2 | 54.4% | 18.3% | 高次谐波弱，偏暗偏纯 | −28.0 |

也就是说，第一处接缝的根源是 f12 基频缺失，第二处是 f15 孤立的 H4 尖峰加上向 f18 迅速变暗；衰减相应分两级下降 8.5 dB 和 1.4 dB。

**纯换 take 扫描**：三锚点 27 种组合按两处接缝的谐波形状对数距离、衰减和惩罚项排序。最优组合 `t3 / t2 / t3` 得 0.452 / 0.427，当前 `t3 / t3 / t2` 为 0.454 / 0.562。换 take 能去掉 2114 Hz 尖峰，却抹不平 f12→f15，因为 f12 三遍录音都同样缺基频。

**零相位窄带谐波均衡**：对谐波占比为 `s_k`、目标占比为 `t_k` 的录音，第 k 次谐波增益为 `g_k = (t_k / s_k)^α`。实现上叠加 `(g_k − 1) × B_k(x)`，`B_k` 是覆盖 `[0.96 k f0, 1.04 k f0]` 的四阶零相位 Butterworth 带通。因为各带通之和等于原信号，操作只改这些窄带谐波，相位保持，非谐波噪声底完全不动。

执行顺序：

1. `f12` 向原 `f15` 形状靠 60%，`g_1` 上限 +7 dB，避免凭空从噪声里造基频。H1–H8 增益为 +7.0 / −2.6 / −4.9 / +0.5 / +0.4 / −2.5 / +4.2 / +0.6 dB。
2. `f12` 尾音加一条有上限的指数衰减，从 0.55 s 作用到 2.20 s 后保持平台，斜率由二分法解出以命中 −23.0 dB。它只压不放大，且有限斜率既避免提前切断，也避免 2.2 s 后改变自然衰减率。
3. `f15` 用 take 2，向成品 `f12` 与未改动的 `f18` 的几何中点靠 45%。
4. `f18` 用 take 3，不做处理。

**结果**：两处形状对数距离从 0.454 / 0.562 降到 0.209 / 0.355；衰减变为 −23.0 / −24.9 / −26.0 dB，保留高把位衰减略快的自然趋势；尾噪 −85.2 / −57.6 / −58.2 dBFS，没有变差。与 v2.30 相比只有 `s4_f15`、`s4_f27`、`s1_f12`、`s1_f15`、`s1_f18` 五个 WAV 变化，其余 39 段经 SHA-256 核对逐字节一致。

## 5. 被否方案与负面结果

以下方案试过但没有发布，记下来是为了避免把最终选择误当成唯一考虑过的做法。

- **起音淡入**（v2.27 阶段）：试图软化四弦高把位起音杂音，没有可听改善，回滚。
- **H2–H8 的 60% 谱形倾角加衰减对齐**（v2.27 阶段）：只调高次谐波、不动 H1，作用于 f12→f15，效果有限，重导前还原。后来的诊断说明原因：主要断层正是 H1/H2 之比，而这个试验没有碰它。
- **用 fret 24 作四弦 fret 27 的相邻锚点替代**：听感匹配不如 fret 30，弃用。
- **不设上限的基频抬升（v3 候选）**：把 f12 的 H1 抬 +11.4 dB，H1 占比升到 17.6%，但延音被拉长到 −11.1 dB，远超邻居；强行把衰减压回 −24.9 dB 后，3.0 s 尾噪掉到 −128.5 dBFS，听感像突然断掉。
- **三锚点几何平均加衰减对齐（v2 候选）**：谐波距离改善，但 f15 与 f18 的尾音被放大 6–10 dB，尾噪从 −57.9 / −61.2 升至 −51.5 / −50.9 dBFS，会重新引入前几版费力去掉的沙沙音。
- **放慢尾音的衰减对齐**：任何放慢尾音的斜率都会同时放大底噪。最终方法因此明确只做单向压低。

## 6. 复现、证据边界与论文可用信息

在 ElectricPipa 工程目录运行 `python3 Scripts/export_stage3_notes.py` 即可从 stage3 切分文件完整复现。`TAKE_OVERRIDES`、`ANCHOR_SUBSTITUTES` 与 `S1_UNIFY` 保存定版选择，`Core/RecordedNotes/stage3-notes-manifest.json` 记录每段来源、替代比例、音高、电平、底噪与隆隆声。决定 v2.31 取统一版的试听对照是本地输出目录里的 `s1_pin7_11_timbre_unify_compare.wav`（现状 / 纯换 take / 统一版，每段连弹品 6 至品 13）。

**证据边界**：所有听感判断来自单一听者，没有盲 ABX 测试，也没有他人听音测试；谐波、衰减与底噪是客观量，但接受门槛是主观的。44 个锚点只覆盖每弦 32 品中的 11 品，2.0.0 模态套件的另外 84 个音位没有自己的录音，本锚点上的结论不能外推到它们；它们自 v2.33 起带有的 `final6` 起音层也来自相邻锚点插值，不是本音位实测残差。实录音色与拟合模态音色在同情共振上仍有差别，因为引擎的同情共振器固定在空弦频率。本次谐波均衡是对三个具体录音做的离线处理，不是对合成模型的改动，因此属于信号准备步骤，而非物理建模结果。

## 7. 全音域对照：v2.31 实录外推 与 v2.32/v2.33 拟合音色

App v2.34 把「按弦用实测录音」默认关掉。为比较两条完整的 128 音位路径而不只看 44 个锚点，用真实 Swift 内核各渲染一遍：48 kHz、力度 0.85、明暗与拨弦位置取中性、每音 2.0 s、音间止音并清空 80 ms。A 是恢复 `PipaRecordedNotes.nearestFret(for:)`、打开实录开关的 v2.31 引擎；B 是当前关掉实录开关的 `PipaKitSynth`，即 `clean.json` 加 128 条 `final6` 起音层。两者共用同一套同情共振器与 `masterGain = 0.5`。试听文件为 `v231_vs_v232_128notes_compare.wav`（先 A 后 B，按 s4 到 s1 顺序弹完全部 128 音位）与 `v231_vs_v232_seams_compare.wav`（四弦与一弦锚点接缝附近共 18 音位）。

| 128 音位指标 | A · v2.31 实录 + 就近外推 | B · v2.32/v2.33 拟合 + final6 |
|---|---|---|
| 相对标称音高误差，谐波加权中位（音分） | −4.00（p95 1.15，范围 −22.0 至 10.0） | 0.01（p95 7.88，范围 −8.3 至 10.3） |
| 0.05–0.55 s 电平（dBFS），中位 / 跨度 | −35.03 / 8.51 dB | −33.29 / 11.47 dB |
| 峰值（dBFS），中位 / 最大 | −17.99 / −13.28 | −13.93 / −7.70 |
| 衰减 0.35–0.55 → 0.9–1.9 s（dB），中位 | 7.73 | 9.70 |
| 起音延迟（ms），中位 / 最大 | 26.86 / 50.06 | 0.00 / 0.81 |
| 最佳 15 ms 瞬态 / 稳态（dB），中位 | 9.03 | 11.71 |
| 1.4–1.9 s 的 2–10 kHz 尾噪（dBFS），中位 | −102.98 | −96.36 |
| 0.05–0.55 s 的 20–100 Hz 隆隆声（dBFS），中位 | −65.63 | −45.40 |
| 相邻品位谐波形状对数距离，中位 / p95 / 最大 | 0.037 / 0.552 / 0.854 | 0.141 / 0.330 / 0.607 |
| 相邻品位电平台阶，中位 / p95 / 最大（dB） | 0.24 / 2.74 / 4.37 | 0.61 / 2.55 / 6.02 |
| 相邻品位衰减台阶，中位 / p95 / 最大（dB） | 0.46 / 6.25 / 10.47 | 0.64 / 3.81 / 7.19 |

选 B 主要看两点。一是接缝分布：A 的 124 对相邻品位里，84 对共用同一来源锚点，谐波形状距离中位 0.029；但跨锚点的 40 对跳到中位 0.422、p95 0.754、最大 0.854。B 的 124 对集中在中位 0.141、p95 0.330，没有断崖；两者均值接近（0.187 对 0.167），差别在最坏台阶。二是时序与音准：A 把 84 个音位拉伸，中位 5.61%、最大 12.25%，谐波组音高平均偏平 4.00 音分，并且每段录音自带的 50 ms 前置静音变成每次拨弦的起音延迟；B 从 0 ms 起音、落在标称音高。在 44 个锚点上与清洗参考对照，先高通 200 Hz 去掉共用的空弦同情共振底，A 的谐波形状距离中位 0.006、B 为 0.214，起音比误差 A 为 0.04 dB、B 为 2.85 dB。B 的代价是中位电平高 1.7 dB、128 音位电平跨度宽 3.3 dB、20–100 Hz 隆隆声高约 20 dB，以及在锚点上与真琴的谐波形状距离中位 0.214。这些都不是盲听测试，而是单人听感决定背后的客观判据。
