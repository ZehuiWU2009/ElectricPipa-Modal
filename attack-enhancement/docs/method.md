# Restoring the Attack with Pitch-Aligned Transients and Time-Varying Resonance from Real Recordings

> This document is in English first, then Chinese.
> Methodological record for the forthcoming paper *Attack Enhancement for Plucked-String Synthesis from Measured Residuals*.
> Subject: ElectricPipaKit 2.0 (sinusoidal modal synthesis) vs stage-3 recordings (ZOOM0041–0046).
> Status: the fixed-parameter `final6` prototype is parameterised in `batch_all.py` / `render_v20_all.swift` and shipped in the app since v2.25; the 9 KB parameterised route is an unreleased local experiment.
> I fitted V2.0 myself and describe it here from my own `ElectricPipaKit-Fitting-Report-20261219.md` and the 14 fitting scripts I wrote (`ElectricPipaKit-2.0.0-FitScripts/`, including `Fitting-Methods.md`). My reproduction script `reproduce.py` runs locally: 128/128 byte-identical, SHA-256 18d42c83….

> Repository boundaries: [ElectricPipa-Recordings](https://github.com/ZehuiWU2009/ElectricPipa-Recordings) supplies stage 3 (ZOOM0041–0046); [ElectricPipa](https://github.com/ZehuiWU2009/ElectricPipa) is the app whose shipped engine is **not** this prototype and is not modified here. This `attack-enhancement/` directory is one part of `ElectricPipa-Modal`; its subject is the 2.0.0 kit at `../modal-fitting/2.0.0/`, not the app's current voice.

---

# Attack Restoration: Method

## 0. Where V2.0 comes from: model origin, fitting idea, and priorities

### 0.1 Origin and what I shipped

I fitted both `ElectricPipaKit` 1.0.0 and `ElectricPipaKit-2.0.0` myself. This document is about the latter, which I built as a standalone SwiftPM package, `ElectricPipaKit-2.0.0`. In my README I call it the "**clear-attack B version**", and my `verification.json` marks `variant: clean-attack B` — that is where the name `clean.json` comes from: **it is the parameter pack of the "clean-attack B version", not a recording set named clean**. The package has only eight files:

```
Package.swift / README.md / verification.json / SHA256SUMS
Sources/ElectricPipaKit/PipaModel.swift      renderer (oscillators + envelope)
Sources/ElectricPipaKit/PipaPlayer.swift     real-time player (8-voice rotation)
Sources/ElectricPipaKit/Resources/clean.json parameter pack (~11 MB)
Tests/KitTests/RenderTests.swift             per-note render consistency test
```

The package ships only the renderer and the parameter pack; **I kept the fitting material alongside it**: the fitting report `ElectricPipaKit-Fitting-Report-20261219.md` I wrote, plus a separate directory `ElectricPipaKit-2.0.0-FitScripts/` — the 14 Python scripts I wrote (byte-identical to my copies in `GitHub-ElectricPipa/Scripts/fit/`), intermediate parameters, training lists, dependency config, the `reproduce.py` entry point, and the mathematical supplement `Fitting-Methods.md` I wrote. That directory **does not contain the raw recordings** (reproduction needs the stage-3 directory pointed at separately). The three scripts I name in the report, `clean_attack.py` / `all_positions.py` / `export_clean_kit.py`, are all there.

**I fitted V2.0 on stage 3**: ZOOM0041–0046. In §3.1 of my report I wrote, "Stage 3 was used for this per-position fitting; the actual inputs were the split files of ZOOM0041–0046", and recorded 131 single notes + 1 room tone, 11 positions × 4 strings = 44, takes 1/3 for training and take 2 for holdout, string 4 position 15 having only the first two takes — all matching the local splits. Stage 2 was the input for my **1.x** kit (dynamics/stops/techniques), not for V2.0 (my report §2.1). Therefore the anchor-quality criteria of Section 4 apply to V2.0 itself — the five bad notes with no steady-state tone (s1/s3 pin21, etc.) are in its measured anchors too.

I describe the fitting from my own documents: the fitting report, the 14 scripts, `Fitting-Methods.md`, the package README and `verification.json`, together with the structure and values of the `clean.json` I exported. The objective function, optimiser and weighting are all written in the scripts (see §0.3).

### 0.2 What it is: one additive-sine recipe per note

I exported 128 notes = 4 strings × 32 frets; each note stores:

```
Note: gain (scalar overall gain, range 1.372–6.326)
      modes[].hz       modal frequency
      modes[].phase    modal initial phase
      modes[].frames   envelope breakpoint frames (0 to 384000 = 8 s)
      modes[].levels   amplitude at each breakpoint
```

17–30 modes per note, 120 notes have 24. The first few modal frequencies are near integer multiples of the fundamental (fret0: 220 / 438.8 / 659.3 / 879.9 Hz, ratios 1 : 1.99 : 3.00 : 4.00), i.e. a **harmonic series with slight detuning**. Each mode carries its own piecewise-linear amplitude envelope.

In the `clean.json` I exported, the attack head 0–100 ms uses **5 ms** spacing (240 samples, 21 points in the first 100 ms); the dense 0.5 ms (24-sample) breakpoints occur **after 100 ms**, in a few modes tracking vibration undulation (in my report §3.3, "about every 20 ms in the early section, about every 100 ms in the late section" refers to tracking points on the fitting side; I resample them at export). So the envelope is "dense early, sparse late", but **the densest point is 5 ms at the attack head, not 0.5 ms**.

Rendering (`PipaModel.swift`) is 24 oscillators each sweeping amplitude linearly between breakpoints and rotating a phasor, summed and multiplied by gain. There is also a 96-frame (2 ms) linear fade-in, a 192-frame (4 ms) sin² fade-in, and a tail fade-out. The package explicitly **omits the leading 20 ms alignment silence** (`verification.json: reference_offset_frames = 960`), so output enters the pluck at frame 0 rather than sitting silent for 20 ms.

### 0.3 The fitting idea, as I implemented it

Range coverage in my kit: 44 measured positions + 80 interpolated + 4 extrapolated (position 25) = 128. Not every note was recorded; instead **fit a few measured anchors, then interpolate/extrapolate to the whole range**. Position 25 reuses position 24's timbre up a semitone; position 18 ↔ fret24, position 24 ↔ fret30 (my report §3.1). Two special cases I handled: string 4 position 18's dual-frequency vibration, and a tail fade-out on every note.

My fitting flow (my report §3.2 and the scripts): ① detect onset → ② use the first harmonics **jointly to locate the fundamental** (the main partial alone gets overrun by the 2nd/3rd harmonic and reads an octave or two high) → ③ search measured peaks near each harmonic, up to 24 partials per position, keeping frequency, phase and time-varying amplitude → ④ skip partials above the synthesis ceiling (23.5 kHz) → ⑤ **complex demodulation** to extract partial envelopes → ⑥ major partials track vibration undulation. I fitted string 4 position 18's dual frequencies (439.70/441.06 Hz, 1.36 Hz apart) separately in phase/strength/decay.

As my 14 scripts and `Fitting-Methods.md` show, 2.0.0 uses **staged parameter estimation with no unified waveform or spectral loss function for the whole instrument**. "Fitting" here means estimating parameters stage by stage from direct statistics, not minimising an end-to-end reconstruction error:

- **Objective**: for regular anchors, maximise the **weighted sum** of the first four harmonic amplitudes across candidate frequencies, with per-partial local spectral peak search plus complex demodulation for the envelope. **Only string 4 position 18's dual-mode fundamental** minimises a weighted complex residual sum of squares. The rest of the instrument runs no optimiser at all.
- **Optimiser**: the fundamental is an FFT grid search (`fit_s4_high_positions.peaks`, lines 34–35: `strength(c)=Σ_{k=1..4} interp(c·k)/√k`, argmax); partial peaks are refined by a three-point parabola on log amplitude (line 44); envelopes are computed directly by filtering and statistics; only s4 position 18's dual mode uses separable nonlinear least squares (`s4_dynamic_pairs.estimate` lines 11–29: inner `numpy.linalg.lstsq` for complex coefficients, outer bounded TRF `scipy.optimize.least_squares` for frequency offset and decay rate).
- **Weighting**: fundamental score weight $1/\sqrt{k}$; regular partial frequency/amplitude averaged with equal weight over valid training takes; fine envelopes averaged in power over valid takes then noise-floor power subtracted; dual-mode residual multiplied by $w_i=1/\max(|z_i|,\;0.045\max_j|z_j|)$, so the effective weight inside the sum of squares is $w_i^2$.
- **Not error weights**: export gain (0.025/RMS and 0.85/peak), attack fade-in (96/192 frames), interpolation weight α — these come after parameter estimation and are not part of the optimisation target (`Fitting-Methods.md` lines 66–73, `export_clean_kit.export` lines 75–76 agree verbatim).

This matters for the paper: V2.0 must not be described as "fitted to the whole instrument with a unified objective". It is essentially **per-partial spectral peak parameter extraction plus a few special-case optimisations** — analytic estimation, not end-to-end optimisation.

Training data in my `all_positions.train` (lines 21–32): 87 training notes (44 positions × 2 takes minus the one missing third take at string 4 position 15); noise floor `floor` is the median of the room tone from ZOOM0044 traced at 110/220/440/880/1760 Hz; take 2 is used only to read position labels, not for estimation. This matches §3.1 of my report.

Interpolation in my `all_positions.interpolate` (lines 38–62): semitone weight $\alpha=(n-L)/(H-L)$, linearly mixing **partial/fundamental ratios, envelope and fine trajectory**; the frequency ratio is then multiplied by $f_\mathrm{open}2^{n/12}$; phase uses interpolation on the circle, $\phi_L+\alpha\arg(e^{j(\phi_H-\phi_L)})$; a missing fine trajectory on one side is filled from that side's base envelope; coincident anchors take α=0; the highest position reuses the previous position's timbre up a semitone. Interpolation happens in **parameter space**, not audio space — confirming §0.3's "you cannot patch it by swapping samples".

In the reproduction table I wrote in `Fitting-Methods.md`, against my published ZIP's clean.json (SHA-256 `18d42c83…`): re-exporting archived parameters gives 128/128 byte-identical; recomputing from stage-3 recordings with my existing source gives 121/128 (string 4 fret25–31 differ), and 128/128 byte-identical after I used the `reflected_analysis` mirror extension for the position-21/24 special models. The mirror extension is an **equivalent implementation I verified against the archived result**; the original historical source I used for those two parameter sets was not kept — an honest boundary to state if the paper discusses reproducibility. This verification "concerns only the model parameter file, not similarity to the real instrument", which is a different matter from the listening/fit quality this chain cares about.

**Local reproduction run (2026-12-19)**: in an isolated venv (reusing system numpy 2.5.5 / scipy 1.18.1, plus soundfile 0.14.0), `python reproduce.py --out replay_check` (default mode, re-export from archived parameters, no raw recordings needed) printed `Exported string 1..4, 128/128`, produced clean.json with SHA-256 `18d42c83f1be8d4a842816b7ef2f9c5f315bbc3157a790cb3b6a1c854544eb7b`, byte-identical to the release, exit code 0. This independently confirms the first row of the document's verification table. (Note: `requirements.txt` pins numpy==2.5.5 / scipy==1.18.1, not directly installable from the current pip index, so I reused the system versions; the PyPI download for soundfile was interrupted, so I used the Tsinghua mirror.)

Train/holdout in my fitting: takes 1 and 3 for fitting, take 2 as same-session development validation. So the 44-position metrics are **training self-evaluation plus same-session validation** and cannot be extrapolated to the remaining 84 notes, other dynamics, techniques or recording sessions (my report §3.1). String 4 position 15 has only takes 1 and 2, weaker evidence.

My 44→80 interpolation (my report §3.5): interpolate **partial frequency ratios to the fundamental, envelopes and phase** between measured points, then generate each position's parameters for the target pitch; special beating components are expanded into independent oscillators at export. Runtime synthesises frame by frame; there is no whole-note WAV or attack snippet in the kit — so **you cannot patch it by replacing audio snippets**; you must change parameters or add a layer. This is why this chain takes the "residual overlay" route rather than "sample swap".

The parameter pack bakes fitting results into static numbers; zero fitting at runtime, pure table-lookup oscillation — offline fitting plus online table-lookup synthesis. The `worst_rms 2.7e-7` and `peak_error 1.7e-5` in `verification.json` are **the renderer's reproduction error against the parameter pack** (consistency of rendering the same parameters twice), not "the synthesis's fit error against the recording" — the two must not be conflated.

### 0.4 Where the priority lies: clear attack, not "clean" timbre

Both the title and variant I chose point to `clean-attack` — **the priority is a clear attack, not a pure/clean timbre**. I wrote Version B's selling point over earlier versions as "clear attack + amplitude envelope + omit the leading 20 ms silence". By design it spends effort on two things:

1. **The attack should be crisp**: remove the leading 20 ms alignment silence so the pluck starts at frame 0; use a fine per-mode envelope (5 ms breakpoints at the attack head) to portray the amplitude ramp at the moment of pluck.
2. **The steady state should be accurate**: 24 modes plus their own envelopes fit the measured note's harmonic structure and decay curve. This is the source of its 2.84 dB steady-state spectral error.

**On the noise layer — I removed it actively; fitting did not lose it** (my report §3.4). Before V2.0 I built three versions: an enhanced-pick version added an advanced collision + friction layer, with the first 9 ms to the following 30 ms energy ratio at −30.31 dB for the real take median and −3.37 dB for the enhanced version (too loud); the light version was −29.19 dB but I still heard noise; a re-check also found the base synth layered four-band random noise within about 90 ms after the attack. **In Version B I removed both of these added sound layers**, keeping only modal vibration. So V2.0 did not "fail to extract noise" — I **tried it, rejected it on listening, and cut it deliberately** — the paper should write this as a design trade-off, not an algorithmic deficiency. It likewise does no sympathetic resonance, stereo widening or dynamics sampling (mono; dynamics only scale gain).

An easy confusion: `clean` modifies `attack` (the manner of the attack), not "clean timbre". This chain's comparison shows V2.0 sounds "thin, fake" precisely because it lacks touch noise and body resonance — "clear" was achieved, "full" was not.

### 0.5 My follow-up attack experiments after V2.0 (my report §6) — the coordinate for this chain

In §6 of my report I recorded the attack experiments I ran after V2.0; the paper must cite and distinguish them:

| Scheme | Method | First 4 ms median error | First 15 ms median error | Flatness error median | Outcome |
|---|---|---:|---:|---:|---|
| 2.0.0 B | dual fade-in, no noise layer | 7.57 dB | 2.16 dB | 0.1089 | shipped |
| Shortened fade-in only | — | 4.31 | 2.07 | 0.1093 | diagnostic |
| Short-residual trial | includes training-take residual | 2.66 | 1.08 | 0.0783 | not adopted |
| Scheme 6 parameterised transient | nine-band random excitation | 2.43 | 0.92 | 0.0295 | **rejected: added noise** |
| Pure-envelope candidate | 10 gain control points + cosine transition, restore V2.0 after 60 ms | 2.72 | 1.14 | 0.1091 | pending listening |

Metric definition (my report §6.1): per note, 20log₁₀ of the ratio of first 4/15 ms RMS to 50–150 ms RMS; spectral flatness on the first 15 ms mono with a Hann window; per position take the absolute error against the real take, then the median over 44. The appendix gives first-15 ms relative energy for all 44 positions, usable as a ground-truth comparison table for this chain.

**What this means for this chain**:
1. My "short-residual trial" used training-take residuals, same source as this chain's metrics (2.66/1.08/0.0783) — the most direct comparable baseline; but I did not adopt it and I gave no listening reason in the report.
2. Scheme 6 proves **a random transient is rejected by the ear even with the best metrics** — the empirical basis for this chain's insistence on extracting residuals from real recordings and not doing parameterised random excitation; a core argument for the paper.
3. The pure-envelope candidate was closer to the real take at 42/44 positions but "did not sufficiently restore the broadband touch" — adjusting the envelope fixes attack strength, not texture, consistent with the three causes in Section 1.
4. My candidates change the waveform, not the parameter pack; this chain is an offline post-processing layer. Different routes — as I wrote in the report, "the released kit remains 2.0.0", so this chain's prototype must not be described as merged into the model.

### 0.6 Can V2.0's fitting be changed to build in the attack (route judgement)

**Conclusion: no better for the 44 measured notes; possibly worse for the 84 interpolated/extrapolated notes. The gain from changing the fitting is "usable online + full range", not sound quality itself.** Three reasons:

1. **I had already walked this road three times** (my report §6): pure-envelope candidate (first 15 ms 1.14 dB, texture not restored), short-residual trial (1.08 dB, same technique, but I did not adopt it), scheme 6 random transient (0.92 dB, best metrics but rejected for new noise). I rejected the best-metric scheme 6 by ear — on this road "better metrics ≠ better listening" — and this chain's measured residual happens to avoid scheme 6's failure mode (no random excitation).
2. **84 notes have no measured residual**. V2.0 is 44 measured + 80 interpolated + 4 extrapolated; baking residuals into the parameter pack would require one per note, and interpolated notes have no recording basis, so you would be guessing — exactly the warning I wrote in §3.1 of my report: "the 44-position metrics cannot be extrapolated to the other 84".
3. **Two unavoidable biases**: recording tuning does not match nominal pitch (string 3 position 21 measured 657 Hz vs nominal 698 Hz; position 24 offset), which this chain aligns per note offline by ratio resampling; baking into the parameter pack would need this handled at fitting time. Also five bad notes (pin21×4 + s3 pin09) have near-noise-floor steady states; using them as anchors hardens the defect.

**Cost**: baking all 44 notes' 3-second full residual = 24.2 MB (float32 mono), 2.3× the 10.6 MB `clean.json`; baking only the 60 ms attack head = 0.48 MB, but then there is no tail resonance layer. This is the real price of "going online".

**Self-check under the same metric** (`score_official_metric.py`; different absolute scale from my report table, so only internally comparable): V2.0→final6 first-15 ms error 2.96→1.57 dB (46% better), flatness error 0.0929→0.0248 (73% better), but first-4 ms error 3.11→4.02 dB (**29% worse**). This chain is strong at the 15 ms scale and in texture, while the shortest 4 ms impact regresses — the paper must not report only the two improvements.

**Next step if the goal is the app rather than only a paper**: do not bake the full residual; instead build a "parameterised attack head + interpolable resonance scalars" — fit a few scalars (attack strength, decay time, resonance gain) from the 44-note residuals and interpolate to 128 notes by fret, generating at runtime rather than moving waveforms. This avoids scheme 6's random noise, the pure-envelope candidate's missing texture, and the 24 MB size at once; but it is a new fitting scheme and needs fresh listening validation. See §0.7.

### 0.7 The "parameterised attack head + interpolable resonance scalar" route

> Status: the route's feasibility was validated with 44-note data (`diag_param_smooth.py` / `param_smooth.json`), but it is **not implemented, no audio generated, not merged into the app**. The current deliverable is still final6, which moves a waveform per note. This section answers "how exactly this proposed route works and why it should hold".

**Core question**: final6 stores one 3-second residual waveform per note, 44 notes = 24 MB, and interpolated notes have no measured residual. Parameterisation asks: which quantities in the residual can be compressed into a few scalars and interpolated by fret? The criterion is **smoothness along fret and grouping structure**: a quantity that jumps note to note cannot be interpolated and must be stored per note; if it is nearly constant within a string, clustering by string suffices.

**Where the three kinds of parameters land (44 measured notes, 38 anchors after removing 6 bad ones)**:

| Parameter | Step change along fret | Grouping criterion (within/between variance) | Landing |
|------|-----------------|--------------------------|------|
| Attack brightness (spectral centroid) | 35% (polluted by bad notes) | **0.04** after removal — string-level constant | cluster by string, 4 sets |
| Attack noisiness (out-of-band energy ratio) | 28% | **0.20** after removal — string-level constant | cluster by string, 4 sets |
| Attack strength (attack/steady dB) | 27%, jumps per note | **1.31** — note-specific | do not interpolate; predict from decay |
| Resonance decay τ (−40 dB time) | **22%**, monotone 3.0→0.3 s | continuous | interpolate by fret |
| Pitch deviation cents | 31%, scattered −1~−35 | no trend | do not interpolate; use measured fret |

**Key finding — attack strength is predictable from resonance decay**: after removing bad notes, attack strength (dB) and decay time τ correlate at **r = −0.846** (n=38), fitted `loud = −8.6·ln(τ) + 24.4`, residual std 2.89 dB, mean absolute error 2.25 dB. Physical reading: faster-decaying notes (higher positions) have relatively more prominent attacks — the same physical mechanism on the same string. So **there is no need to guess attack strength for interpolated notes**; interpolating τ gives it along with everything else.

**Per-string attack template (median after removing bad notes, IQR)**:

| String | Spectral centroid kHz | Noisiness |
|----|-------------|--------|
| s1 | 3.73 [3.39–4.25] | 0.071 [0.052–0.138] |
| s2 | 2.37 [2.23–2.56] | 0.073 [0.050–0.101] |
| s3 | 2.21 [2.04–2.27] | 0.057 [0.047–0.077] |
| s4 | 2.06 [1.94–2.42] | 0.173 [0.111–0.297] |

s1 (treble string) is clearly brightest; s4 has the highest noisiness — the bass string has proportionally more touch noise, matching physical intuition.

**Offline–online two-stage design**:

1. **Offline extraction** (once, 38 anchors): extract `τ`, `loud`, `centroid`, `noise` per note. Bad notes (pin21×4 + s3 pin09, near-noise-floor steady state) are skipped; the attack template is replaced by the median of healthy notes on the same string.
2. **Parameter pack**: 2 template scalars per string (centroid, noisiness) + 1 τ per position (44, bad notes filled by neighbour interpolation). O(100) scalars total, KB-scale, versus 24 MB full residual and 10.6 MB `clean.json`.
3. **Runtime synthesis** (all 128 notes, including 84 unmeasured): interpolate `τ(fret, string)` linearly → derive `loud(fret)` from τ via the formula above → generate a broadband transient envelope from string-level centroid/noisiness for the attack head, and an exponentially decaying tail controlled by τ, weighted by loud → overlay onto the unchanged V2.0 sinusoidal basis. `clean.json` stays unchanged; only one parameterised attack/resonance layer is added at render time.

**Relation to the three existing routes**: this route **is not entirely free of random excitation** (see "Relation to my scheme 6" at the end of this section — the bottom layer still uses fixed-seed noise, constrained by measured scalars, so it cannot claim to have avoided scheme 6's failure); it is not pure envelope (it keeps noise/resonance texture, supplying what the 1.14 dB candidate lacks), and it does not move waveforms (avoiding 24 MB and the basis problem for interpolated notes). It is "a generator constrained by a few measured scalars", between "baking the full residual" and "changing the fitting".

**Three unresolved points that must be stated honestly**:

- **The 2.25 dB attack-strength prediction error** is systematic, not noise — individual high-position notes will be too bright or too dark; this needs listening validation, not just reporting a correlation coefficient.
- **Interpolated notes cannot be checked against recordings**: for 84 notes you can only check parameter continuity (monotone, no jumps), not do a recording-vs-synthesis listening comparison as for the 44. The "no extrapolation" warning in §3.1 of my report still applies.
- **String-level templates hide within-string differences**: a within/between ratio of 0.04/0.20 says most notes can be clustered, but notes inside the IQR (e.g. s4 noisiness 0.11–0.30) deviate from the median; clustering into 4 sets erases these individual differences.

**Implementation status (2026-12-19)**: the generator `build_param_pack.py` and runtime synthesiser `render_param.py` are done; the parameter pack `param_pack.json` is **9,108 bytes** (versus 24 MB full residual). The synthesis side queries only `(string, fret)` + `clean.json` pitch, reading no per-note recording or residual. Three-way comparisons for 44 notes are in `param_trio/` (each 9.5 s: recording / final6 / parameterised, 0.25 s silence between).

**Two-layer synthesis model**:
1. Attack head (0–60 ms): 1 ms linear rise → fast exponential decay (τ=30 ms); 24-harmonic comb tilted by string-level centroid (`k_scale=clip(centroid/f0,2,24)`) plus high-pass white noise mixed per string-level noisiness; amplitude set by `loud=−8.62·ln(τ)+24.40`.
2. Resonance layer: low-pass smoothed noise × `exp(−t/τ)`, amplitude 0.025×0.09. After synthesis, peak is limited to 0.95 to avoid `align()`'s steady-state denominator blowing up the attack.

**Three-way scoring (`score_trio.py`, same metric as my report §6.1, median absolute error against recording)**:

| Scheme | First 4 ms (dB) | First 15 ms (dB) | Flatness |
|------|-----------|-----------|--------|
| final6 (38 healthy) | 4.02 | 1.39 | 0.0218 |
| **parameterised (38 healthy)** | **2.66** | 1.46 | 0.1307 |
| V2.0 (my report §6.2) | 7.57 | 2.16 | 0.1089 |
| Short-residual trial (my report) | 2.66 | 1.08 | 0.0783 |
| Scheme 6 (my report, best metrics but rejected) | 2.43 | 0.92 | 0.0295 |

How to read it (do not report only the good numbers):
- **First 4 ms 2.66**: better than final6, equal to the short-residual trial. With the first version's 12 ms rise it was 9.36 (worse than V2.0), because the artificial attack ramp made frame 0 silent; shrinking to 1 ms fixed it. Evidence that parameterisation can reproduce the impact.
- **First 15 ms 1.46**: comparable to final6 (1.39), correct attack-strength magnitude (parameterised/final6 median 1.16×; mean log error vs recording 0.096 dex, smaller than final6's 0.131 dex).
- **Flatness 0.1307 is a real shortcoming**: far worse than final6 (0.0218), even slightly worse than V2.0. Cause: white noise plus a regular harmonic comb, too much high frequency, "sandy" texture. But the recording's own flatness is 0.20 — final6's 0.02 is a heavy smoothing of the texture, and closer to zero is not automatically better. This item must be judged by ear, not by the number alone.
- **Clipping**: the recording itself clips 13/38 (peak>0.99), parameterised 11/38, of which only s4 pin12 and s1 pin18 are newly introduced by parameterisation. Root cause is `align()` using 0.4–0.8 s steady state as denominator (inherited from final6), not a model defect.

**Relation to my scheme 6 — a risk I must state**: the parameterised attack head in §0.7 uses fixed-seed white noise plus a harmonic comb (constrained by string-level centroid/noisiness), so it **is still essentially random excitation**; my scheme 6 (nine-band random transient, best metrics 2.43/0.92/0.0295) was precisely **rejected because I heard added noise** (§0.5). This route is more constrained than scheme 6 (string-level measured centroid/noisiness + τ-predicted strength, not free nine bands), but **there is no evidence guaranteeing it will not repeat scheme 6's failure** — the elevated flatness 0.1307 is a warning sign. This must be validated by listening, not substituted by "metrics better than final6". If added noise is heard, fall back to "take templates from measured residuals + interpolate only scalars" (semi-parameterised) rather than random generation.

**Not done**: parameterised audio for the 84 interpolated notes (the pack covers fret 0–31 but the three-way comparisons only cover 44 anchors); merging the synthesiser into the app; listening validation (especially texture/added noise). Next: listen to these 44 three-way comparisons, confirm no obvious texture regression, then discuss covering all 128 notes.

---

## 1. The problem: why V2.0's attack is "thin, fake, without a touch"

V2.0 fits 128 notes independently as sinusoidal modes (`clean.json`, 24 modes per note, 48 kHz, mono). It reproduces the **steady-state spectrum** precisely (s1 steady-state spectral error 2.84 dB, better than the app's measured modal model at 6.59 dB), but the attack is missing, for three reasons:

1. **Pure sines cannot express broadband touch noise.** The plectrum's transient is a full-band impact; sinusoidal modes only vibrate at their own frequencies, so the synthesis is "fading-in summed sines".
2. **Phase misalignment + fade-in.** Each V2.0 mode has an independent initial phase (coherence only 0.03–0.22), so the components cancel at onset — a crescendo rather than an impact, subjectively "it doesn't come out". Note: I had already omitted the leading 20 ms alignment silence (measured 956/960 non-zero points in the first 20 ms — not silence), so this is not a cause of the weak attack; the attack starts at frame 0, and is weak in envelope shape and phase, not in start delay.
3. **No sympathetic/body resonance.** In the recording's 1.6–2.8 s tail, non-harmonic peaks (not integer multiples of the target string) account for 32.9% (s1) and 35.7% (s4) of the spectrum; V2.0 has only 1.2%. This is other strings being driven plus body resonance, entirely absent from the sinusoidal model.

Conclusion: leave the steady state to V2.0; extract the attack and resonance from the real recording as a **residual** and overlay it.

---

## 2. Chain overview

```
stage-3 recording (24bit/48k/stereo)
   |
   +-(a) onset detection: 20% peak threshold, 0.5 ms hop
   +-(b) f0 measured: 0.3–1.0 s window autocorrelation, hint = expected fret pitch from position label +/-15%
   +-(c) snap to V2.0 same-string fret -> ratio = V2.0 f0 / recording f0
   |
   +-(d) segmented time-varying residual: recording - segmented least-squares sine reconstruction
   |       50 ms window / 25 ms hop, 26 harmonics, Hann-weighted overlap-add
   |       reconstruction fits coefficients only over the 0–1.2 s steady window, extrapolated segment-wise to full 3 s
   |       fade-out starts at 2.85 s, zero at 3.0 s (removes boundary click)
   |
   +-(e) pitch alignment: residual resampled by ratio (linear interpolation) to match V2.0 pitch
   |
   +-(f) overlay: mix = V2.0 + 1.5 x 1.6 x residual
            steady RMS (0.4–0.8 s) normalised to 0.025
            output mono -> identical stereo channels
```

---

## 3. Key criteria and parameters (why these values)

### 3.1 Onset uses a 20% peak threshold, not 5%

A 5% threshold **fires early** on slowly-rising attacks. Measured:

| String | 5% threshold | 20% threshold | Real onset (max rising edge) |
|----|---------|----------|----------------------|
| s1 open | 0.3020 s | 0.3025 s | 0.3115 s |
| s2 open | 0.2890 s | 0.3030 s | 0.3030 s |
| s3 open | 0.2940 s | 0.3035 s | 0.3035 s |
| s4 open | 0.2990 s | 0.3010 s | 0.3010 s |

s2/s3's 5% detection points are 14 ms / 9.5 ms early. In those milliseconds the recording is still silent, but the reconstruction layer is already at full sine amplitude; the residual extracts that as a transient, overlaying a **fake attack** — heard as "over-hit, very fake". Switching to 20% auto-aligns s2/s3 while moving s1/s4 only 0.5 ms / 2 ms; confirmed passing.

### 3.2 The residual must cover 3 seconds, not 1.5

Sympathetic resonance sits in the 1.6–2.8 s tail. The first residual version extracted only 1.5 s and started fading at 1.35 s, leaving that overlay region empty — only V2.0's decaying sines remained, heard as "the tail lost its same-frequency resonance". s1's tail/steady RMS ratio consequently fell from 0.175 to 0.141 (worse with pitch alignment).

### 3.3 Segmented least squares, not a constant coefficient throughout

A global constant coefficient misreads the tail's natural decay as "negative residual" and cancels V2.0's tail when overlaid. A 50 ms segmented fit lets the reconstruction follow the time-varying amplitude envelope, so the residual retains: broadband attack noise + fast fluctuation of harmonic amplitudes (body resonance/beating) + non-harmonic sympathetic resonance.

### 3.4 Pitch alignment resamples the residual, not V2.0

Recording f0 differs from V2.0's nominal value by 1–35 cents (s1 open −9.4, pin12 −25.8, s2 pin21 −35.0). Unaligned, two nearby frequencies beat, heard as "double-layer / overlay sensation". Resample the residual by `ratio = V2.0 f0 / recording f0` (linear interpolation) to align it; V2.0 itself is untouched.

### 3.5 f0 detection must use the position label as a hint

Full-range autocorrelation jumps between the fundamental and the lower octave/higher harmonics. s2 pin24 was detected at 248.7 Hz full-range (actual 1000 Hz), snapping to fret7 instead of fret31. Using the position's expected pitch ±15% as the window fixed all cases.

---

## 4. Validation data

### 4.1 Attack amplitude (normalised to steady RMS=1, first 5 ms)

| String | Recording | First version (final4) | Corrected (final6) |
|----|------|--------------|----------------|
| s1 | 3.84 | 3.91 (1.0×) | 4.12 (1.1×) |
| s2 | 4.79 | over-shoot 11× | 3.78 (0.8×) |
| s3 | 4.72 | 6.67 (1.4×) | 4.68 (1.0×) |
| s4 | 8.76 | 6.24 (0.7×) | 5.72 (0.7×) |

### 4.2 Tail non-harmonic peak share (1.6–2.8 s, recording → final4)

| String | Recording | V2.0 | Repaired |
|----|------|------|--------|
| s1 | 32.9% | 1.2% | 32.1% |
| s2 | 35.2% | 21.6% | 48.0% (too much, pending listening) |
| s3 | 22.0% | 0.9% | 23.9% |
| s4 | 35.7% | 29.3% | 40.0% |

### 4.3 Steady-state spectral error (unchanged, V2.0 itself beats the app)

s1 2.84 dB, s4 2.88 dB; app's measured modal model s1 6.59 dB, s4 7.00 dB.

### 4.4 Source-quality criterion: pin21 all strings and s3 pin09 cannot be residual anchors

The defect in these five notes is **in the recording source, not in the processing chain**. Three independent metrics cross-confirm:

| Note | Attack peak/steady | Steady/noise | f0 peak energy share in steady window | −40 dB decay | Verdict |
|----|------------|----------|---------------------|-----------|------|
| s1 pin21 | 487× | 3.3× | **0.056** | 0.26 s | unusable |
| s2 pin21 | 76× | 17.3× | 0.749 | 0.58 s | unusable |
| s3 pin21 | 375× | 4.6× | **0.013** | 0.18 s | unusable |
| s4 pin21 | 88× | 6.5× | 0.762 | 0.64 s | unusable |
| s3 pin09 | 118× | 11.8× | 0.876 | 0.65 s | unusable |
| Normal range | 17–54× | 34–55× | 0.94–0.98 | 1.15–3.02 s | usable |

- **Steady/noise**: steady window (onset+0.4–0.8 s) RMS ÷ the last 0.5 s noise-floor RMS. s1/s3 pin21 are only 3.3×/4.6× — the "steady window" is almost just the noise floor.
- **f0 peak energy share in steady window**: energy at k×f0 (k=1..8) ±3% in the window's FFT ÷ total energy. s1/s3 pin21 are 0.056/0.013 — essentially no discernible pitch in that segment; the peak is an artefact under the autocorrelation hint constraint.
- **−40 dB decay**: bad notes 0.18–0.65 s, normal 1.15–3.02 s, 3–10× shorter. This is the instrument's real physical behaviour at high positions (short string, short effective vibrating segment) — **not a defect and not something to erase**, but it means these notes have no tail resonance layer to extract.

**Anchor admission threshold** (all three must pass): steady/noise > 20×, f0 peak energy share > 0.5, −40 dB decay > 1.0 s. All five notes fail: s1/s3 pin21 fail all three, the others fail two.

**Relation to this chain**: clipping is real (these five notes' final6 output has 600–3400 samples clipped to 1.0), but clipping is only the **manifestation** of `align()` using a near-noise-floor steady window as the normalisation denominator, relatively amplifying the attack; the root is that the recording has no steady tone. Changing normalisation removes clipping distortion but cannot recover "thin, short, no resonance" — that was never in the source signal.

### 4.5 Full 44-note audit (traversing the §4.4 thresholds)

`audit_all44.py` measures all three metrics on all 44 notes: **26 healthy / 18 failing**. But failure causes split into three kinds and cannot be uniformly discarded:

| Failure cause | Count | Notes | Nature |
|---------|------|-----|------|
| f0 share < 0.5 | 2 | s1 pin21 (0.056), s3 pin21 (0.013) | **real collapse**: no discernible pitch in steady window, artefact peak |
| Steady/noise < 20 with normal f0 share | 12 | all 6 on s4 (open/pin01/03/06/09/24), s1 pin09/pin15, s2 pin18/pin21, s3 pin09/pin21 | **level/physical**: f0 share mostly >0.9, pitch clear; s4 steady/noise median only 18.4 (s1/s2/s3 are 32–38), a systematic low level on the bass string, not bad tone |
| Only −40 dB decay < 1.0 s | 4 | s1 pin24, s2 pin24, s3 pin18/pin24 | **physical truth**: short string and fast decay at high positions, should be kept not flattened |

Single-metric counts: steady/noise<20 has 14, decay<1.0 s has 12, f0 share<0.5 only 2. **Under a stricter "f0>0.5 and steady/noise>10"** (excluding level false-kills and physical short decay), only 5 notes truly cannot be anchors: s1 pin15, s1 pin21, s3 pin21, s4 pin21, s4 pin24. Among them s1 pin15 (snr 5.8) was newly exposed, not listed earlier.

**Conclusion**: thresholds cannot be one-size-fits-all. f0 share is the only reliable "collapse" criterion; steady/noise must be normalised per string (s4's baseline is low); short decay is a physical trait, not a defect. The paper should define anchor screening as a **layered criterion**, not a single threshold.

### 4.6 Substitution comparisons (clean_sub/)

For the specified five bad notes, substitute residuals from adjacent healthy notes (same string, pure f0, strong steady state):

| Target | Donor | Donor metrics (snr/share/decay) |
|------|------|------------------------|
| s1 pin21 | s1 pin18 | 47.4 / 0.995 / 1.15 |
| s2 pin21 | s2 pin24 | 26.6 / 0.994 / 0.90 |
| s3 pin21 | s3 pin18 | 26.3 / 0.979 / 0.94 |
| s4 pin21 | s4 pin18 | 30.6 / 0.994 / 1.80 |
| s3 pin09 | s3 pin06 | 37.8 / 0.999 / 1.96 |

The residual is resampled by `ratio = target nominal f0 / donor measured f0` to align pitch before overlay.

**A corrected misjudgement (important)**: the earlier claim "V2.0 has attack overshoot affecting all 128 notes" was disproved by measurement. All 128 raw V2.0 outputs peak **0.182–0.840, none over 1.0** — no overshoot, no clipping. The so-called "peak/steady 3747×" is not overshoot but peak divided by the 0.4–0.8 s steady RMS; high-position notes decay so fast (f27 attack 0.666, 0.000178 at 0.4 s) that the window is effectively the tail, so the ratio is naturally huge. The time envelope decays monotonically (f27 per-5 ms peak: 0.574→0.666→0.625→0.372→0.357→0.298→…→0.04); the peak occurs at 5–10 ms and falls smoothly — no "spike then fall" overshoot shape.

**The real clipping comes from this chain's `align()`, not V2.0**: `align()` normalises 0.4–0.8 s steady state to 0.025; high-position notes have decayed to 1/140 of peak in that window, so the overall gain is 140×, pushing a normal peak 0.666 up to 93.7. So the attack clipping in the 44-note final6 batch is caused by a **wrong normalisation reference**, worst for fast-decaying notes (especially high positions). The substitution comparisons zeroed the clip after switching to peak normalisation at 0.98. The proper fix is to change the loudness reference in the chain (peak normalisation, or per-string/per-position steady windows), **not to touch V2.0 rendering**.

**V2.0's real attack defect** (unrelated to amplitude, it is the three causes of Section 1): modal phases are random (coherence 0.03–0.22, phase uniform in ±π), components are out of phase at onset and cancel, so the envelope is a crescendo rather than an impact; and pure sines have no broadband touch noise or sympathetic resonance. That is the source of "thin, fake, no touch" — fixed by the residual layer, not by limiting amplitude.

---

## 5. Position–fret mapping (third batch, 44 measured positions)

| Label | fret | Note |
|------|------|------|
| open | 0 | open string |
| xiang5 | 5 | xiang 5 |
| pin01 / 03 / 06 | 7 / 9 / 12 | physical position + 6 |
| pin09 / 12 / 15 | 15 / 18 / 21 | physical position + 6 |
| pin18 / 21 | 24 / 27 | physical position + 6 |
| pin24 | model **30** / measured snap **31** | my report §3.1: model side position 24 = fret30, position 25 reuses position 24's timbre up a semitone to fret31. But the recording's tuning is sharp (I noted "position 24 recording is also offset"), so measured f0 snaps to fret31. This chain aligns to measured pitch, so it uses 31 |

Four strings × 11 positions = 44 measured positions; the other 84 notes (80 interpolated + 4 extrapolated) are V2.0 synthesis with no corresponding recording and are not covered by this chain.

**Unifying with my report's convention**: my report §3.1 writes "position 18↔fret24, position 24↔fret30, position 25=31", consistent with the model parameters; this chain's table records pin24 as 31, which is the **measured pitch snap result** — not a contradiction. V2.0 synthesises the target pitch at position number 30, the recording was played at the sharp actual tuning, and the difference is absorbed by the ratio during pitch alignment.

---

## 6. Known limitations / points for the paper

- **s2 tail non-harmonic share 48% exceeds the recording's 35.2%**, possibly over-compensated; a single listening pass did not flag it as a problem, but the paper should discuss it as "per-string variation in resonance-layer gain".
- **High-position tail/steady ratio is low**: pin18–pin21 mostly 0.025–0.11 versus 0.1–0.4 at low positions. Partly physical (short string, fast decay at high positions), partly because the position-21 recording itself is only 4.2 s.
- **pin21 on all strings + s3 pin09 are low-quality recordings (see §4.4)**: the source's steady segment is near the noise floor and should not serve as expansion anchors. If residuals are interpolated by fret, they transmit "no steady state/no resonance + clipped attack" to the fret neighbourhood (especially around fret27) — systematic contamination; if only scalar parameters are interpolated, these five notes' attack strength must first be removed from its clipped inflated value. "Short decay" is a real physical trait and should be preserved, not flattened, during interpolation.
- **The residual is extracted mono then duplicated to stereo**, with no stereo widening; the app's measured modal model has stereo and sympathetic resonance, V2.0 is mono — an architectural difference, not a defect of this chain.
- **24-bit WAV write-back must interleave per 3-byte sample** (`np.stack([pack24(L),pack24(R)],axis=1).reshape(-1)`); interleaving per byte once drove peak from −49 to −1 dBFS.
- This chain is **offline post-processing**; making it real-time requires baking the residual as extra modes/noise layers per note — future work for the paper.

---

## 7. Reproduction

All paths are resolved by `scripts/config.py` from environment variables — no absolute paths are hardcoded. Defaults assume the standard sibling layout.

```bash
# optional overrides
export ARP_REC_ROOT=/path/to/ElectricPipa/Recordings
export ARP_KIT_CLEAN=/path/to/ElectricPipa-Modal/modal-fitting/2.0.0/Sources/ElectricPipaKit/Resources/clean.json
export ARP_WORK=/path/to/ElectricPipa-Modal/attack-enhancement/data

# render all 128 V2.0 notes (local model, bypasses Bundle.module)
swiftc -O scripts/PipaModel_local.swift scripts/render_v20_all.swift -o render_v20_all
./render_v20_all data/v20_all data/clean.json

# batch all 44 measured notes -> "recording / final6" two-segment comparisons
python3 scripts/batch_all.py
# results in data/all_notes/, including manifest.json (f0/fret/cents/onset/tail per note)

# audit 44 notes against the §4.4 thresholds -> data/audit_all44.json
python3 scripts/audit_all44.py

# substitute 5 bad positions with adjacent healthy residuals -> data/clean_sub/
python3 scripts/clean_substitute.py

# parametric route: pack (9 KB) -> three-way synthesis -> scoring with my report's metric
python3 scripts/diag_param_smooth.py    # -> data/param_smooth.json
python3 scripts/build_param_pack.py     # -> params/param_pack.json
python3 scripts/render_param.py         # -> data/param_trio/ (44 three-way comparisons)
python3 scripts/score_trio.py           # -> scoring table, comparable to my report §6.2
# score_trio defaults to the shipped curated audio in audio/parameterization_trio/;
# set ARP_TRIO to score a full generated directory.
```

Shipped in `data/`: `clean.json`, `transient/*.npy`, `transient/meta*.json`, `all_notes/manifest.json`. Generated audio (v20_all, final6, param_trio, ...) is not committed. Output format: each comparison file is 6.25 s = 3 s recording + 0.25 s silence + 3 s final6, 48 kHz/24 bit/stereo; three-way files are 9.5 s with three segments.

## 8. Extending final6 to all 128 notes (app v2.33, 2026-12-24)

**Problem.** From app v2.32 the 2.0 modal voice plays cleaned stage-3 takes at the 44 measured anchors and its own fitted 2.0.0 recipe at the other 84 positions. Section 1 above established that V2.0 is a sum of sinusoidal modes with no broadband pick transient, so the 84 positions had no attack at all while the 44 anchors carried the fixed-parameter `final6` residual. The app's default 44+84 split therefore crossed an attack boundary at every anchor.

**Method.** Rather than the unreleased parameterised route of §0.7, this extension interpolates the measured residuals themselves. `ElectricPipa/Scripts/extend_attack_layer_128.py` keeps the 44 measured layers byte-identical and fills each unmeasured fret f on a string from the two adjacent measured anchors L < f < R, whose spacing is at most five semitones:

1. Decode both anchor residuals from Int16 into the raw 2.0.0 voice domain by multiplying by `scale`.
2. Resample each to the target pitch with `ratio = target_hz / anchor_hz`, using the same linear interpolation as `export_attack_layer.py`, and pad or truncate to 144000 frames.
3. Normalise each shifted waveform to unit peak and mix by semitone distance `alpha = (f - L) / (R - L)`.
4. Scale the mixture to the final6 calibration `K * 1.6 * r_steady(f) / NORM_RMS` times the linearly interpolated anchor peak factor, where `r_steady(f)` is the 0.4–0.8 s RMS of the fitted 2.0.0 note at fret f. Quantise back to Int16 with its own `scale`.

The five near-noise-floor anchors already use donor residuals from `clean_substitute.py`, so no bad source recording enters the interpolation. The original 44-anchor pack also had pin31 as its highest anchor while the recorded bank ends at fret 30, leaving the four fret-30 notes without a residual; the 128-entry expansion covers them as well.

**Verification.** All 128 notes load with a non-nil attack layer. On the real engine the 44 measured anchors render sample-for-sample identically to the v2.32 pack, with maximum difference 0.0 across 105600 float samples, confirming the interpolation did not disturb any measured layer. Over the 84 interpolated positions the mixed unit peak stays in 0.419–1.000, so the two shifted waveforms never cancel each other out, and the largest total mix peak is 0.9696 with no clipping. The median first-15 ms attack/steady ratio is 20.0 dB on the interpolated positions against 20.2 dB on the 44 anchors, and the median residual-to-V2.0 first-15 ms ratio is −9.0 dB against −6.4 dB. A five-note before/after listening comparison rendered by the real engine is shipped as `final6_84_interp_compare.wav` in the app workspace outputs. At app v2.34 the recorded switch was turned off by default, so this 128-note fitted voice with its 128-entry `final6` layer became the app's default playback; the 44 cleaned takes remain bundled as an optional A/B switch. The full-range comparison against the earlier recorded-extrapolation voice is in `../../recorded-playback-refinement/method.md` §7.

**Evidence limits.** The 84 interpolated residuals are derived from adjacent anchors, not independently recorded on those notes, so the 44-position fitting metrics of §4 are still not claimed for them. Acceptance of the new attack layer is by a single listener without blind ABX, the same limitation as §6. The parameterised route remains an unreleased experiment. Reproduction: run `Scripts/export_attack_layer.py` followed by `Scripts/extend_attack_layer_128.py` inside `ElectricPipa`.

---

# 从实测录音提取「音高对齐瞬态 + 时变共鸣层」的起音调节链路

> 本文件英文在前、中文在后。
> 方法学记录，供后续论文《基于实测残差的拨弦乐器合成起音增强》使用。
> 对象：ElectricPipaKit 2.0（正弦模态合成）vs stage-3 实测录音（ZOOM0041–0046）。
> 状态：固定参数的 `final6` 原型参数写于 `batch_all.py` / `render_v20_all.swift`，自 v2.25 起进入 App；9 KB 参数化路线是未发布的本地实验。
> V2.0 是我自己拟合的，这里按我自己写的 `ElectricPipaKit-Fitting-Report-20261219.md`
> 与 14 份拟合脚本（`ElectricPipaKit-2.0.0-FitScripts/`，含 `Fitting-Methods.md`）来描述；
> 我的复现脚本 `reproduce.py` 已本地跑通：128/128 逐字节一致，SHA-256 18d42c83…。

> 仓库边界：[ElectricPipa-Recordings](https://github.com/ZehuiWU2009/ElectricPipa-Recordings) 提供阶段三录音（ZOOM0041–0046）；[ElectricPipa](https://github.com/ZehuiWU2009/ElectricPipa) 是 App 工程，其当前内核**不是**本原型，本目录不改动它。本 `attack-enhancement/` 目录是 `ElectricPipa-Modal` 的一部分，研究对象是 `../modal-fitting/2.0.0/` 的 2.0.0 套件，不是 App 当前音色。

---

## 0. V2.0 从哪里来：模型来源、拟合思想与重点

### 0.1 来源与我交付的形态

`ElectricPipaKit` 1.0.0 和 `ElectricPipaKit-2.0.0` 都是我自己拟合的。本文针对后者，我把它做成一个独立的 SwiftPM 包 `ElectricPipaKit-2.0.0`。我在 README 标题里称它为"**清晰起音 B 版**"，
我在 `verification.json` 里把版本标为 `variant: clean-attack B`——这就是 `clean.json` 名字的由来：
**它是"清晰起音 B 版"的参数包，不是一个叫 clean 的录音集**。全包只有 8 个文件：

```
Package.swift / README.md / verification.json / SHA256SUMS
Sources/ElectricPipaKit/PipaModel.swift     渲染器（振荡器 + 包络）
Sources/ElectricPipaKit/PipaPlayer.swift    实时播放器（8 声部轮换）
Sources/ElectricPipaKit/Resources/clean.json 参数包（约 11 MB）
Tests/KitTests/RenderTests.swift            逐音渲染一致性测试
```

包内只有渲染器与参数包；**拟合材料我另行保留**：
我写的拟合报告 `ElectricPipaKit-Fitting-Report-20261219.md`，以及独立目录
`ElectricPipaKit-2.0.0-FitScripts/`——含我写的 14 份 Python 脚本（与本地
`GitHub-ElectricPipa/Scripts/fit/` 逐字节一致）、中间参数、训练清单、依赖配置、
`reproduce.py` 复现入口，以及我写的数学补充说明 `Fitting-Methods.md`。
该目录**不含原始录音**（复现时需另指 stage-3 目录）。我在报告里点名的三份脚本
`clean_attack.py` / `all_positions.py` / `export_clean_kit.py` 均在其中。

**我用 stage-3 拟合 V2.0**：ZOOM0041–0046。我在拟合报告 3.1 节写的是
"Stage 3 用于本次逐位置拟合，实际输入为 ZOOM0041–0046 的切分文件"，
并记录 131 单音 + 1 环境声、11 音位 × 4 弦 = 44、第 1/3 遍训练第 2 遍对照、
第四弦品15只有前两遍——与本地切分逐条吻合。
stage-2 是我 **1.x** 套件（力度/把位/技法素材）的输入，不是 V2.0 的（我的报告 2.1 节）。
因此第 4 章的锚点质量判据对 V2.0 本身也直接适用——那 5 个稳态无乐音的坏音
（s1/s3 pin21 等）同样落在它的实测锚点内。

本节的"拟合思想"按我自己的文档来写：拟合报告、14 份脚本、
`Fitting-Methods.md`、包内 README 与 `verification.json`，以及我导出的 `clean.json`
的结构和数值。目标函数、优化算法与加权方式都写在脚本里（见 0.3 节）。

### 0.2 它是什么：每音一条加性正弦合成配方

我导出 128 个音 = 4 弦 × 32 品，每音存一组参数：

```
Note: gain（标量总增益，范围 1.372–6.326）
      modes[].hz      模态频率
      modes[].phase   模态初相
      modes[].frames  包络折点帧号（从 0 到 384000 = 8 秒）
      modes[].levels  各折点振幅
```

每音模态数 17–30 个，120 个音是 24 个。前几个模态的频率接近基频整数倍
（fret0：220 / 438.8 / 659.3 / 879.9 Hz，比值 1 : 1.99 : 3.00 : 4.00），
即**谐波系列 + 轻微失谐**。每个模态带一条自己的分段线性振幅包络。

我导出的 `clean.json` 里：起音头 0–100ms
是 **5ms** 间隔（240 样点，前 100ms 共 21 点）；0.5ms（24 样点）密集折点出现在
**100ms 之后**、用于追踪振动起伏的少数模态（我在拟合报告 3.3 节写的"前段约每 20ms、
后段约每 100ms 一个控制点"指拟合端的跟踪点，导出时另做折点）。
所以定性是"前段密、后段疏"，但**最密处在起音头 5ms，不在 0.5ms**。

渲染（`PipaModel.swift`）就是 24 个振荡器各自按折点线性扫振幅、旋转相量，求和后乘 gain。
另有 96 帧（2ms）线性淡入、192 帧（4ms）sin² 淡入、末尾淡出。
我在 `verification.json` 里写明**省略开头 20ms 对齐静音**（`reference_offset_frames = 960`），
所以输出从第 0 帧就进入拨弦，而不是先静音 20ms。

### 0.3 拟合思想（可确认的部分）

我的音域覆盖策略：44 个实测位置 + 80 个插值位置 + 4 个品25外推位置 = 128。
即并非每音都录，而是**以少量实测锚点拟合、再插值/外推到全音域**。
品25 沿用品24 的音色参数、升高一个半音；品18↔fret24、品24↔fret30（我的报告 3.1 节）。
另外两个特例：第四弦品18 的双频振动、每音末尾淡出。

我的拟合流程（我的报告 3.2 节与脚本）：
① 检测起点 → ② 用前几个谐波**共同定位基频**（单看主频会被二三次谐波盖过而读高一两个八度）
→ ③ 在各谐波附近搜索实测峰值，每位置最多 24 个分音，保留频率、相位、时变振幅
→ ④ 超合成频率上限（23.5kHz）的分音跳过 → ⑤ **复数解调**提取分音包络 → ⑥ 主要分音追踪振动起伏。
第四弦品18 的双频 439.70/441.06 Hz（差 1.36Hz）也是我分别拟合相位/强度/衰减的。

我的 2.0.0 采用**分阶段参数估计，全琴没有统一的波形或频谱损失函数**。
所谓"拟合"是逐阶段用直接统计量估计参数，不是最小化一个端到端的重构误差
（我的 14 份脚本与 `Fitting-Methods.md` 就是这么做的）：

- **目标函数**：常规锚点在各候选频率中最大化前四阶谐波幅度的**加权和**，逐分音搜索局部
  谱峰 + 复解调估计包络。**仅第四弦品18的基频双模态**另行最小化加权复残差平方和。
  全琴其余位置不跑任何优化器。
- **优化算法**：基频 = FFT 网格穷举（`fit_s4_high_positions.peaks` 第 34–35 行
  `strength(c)=Σ_{k=1..4} interp(c·k)/√k` 取 argmax）；分音峰 = 对数幅度三点抛物线细化
  （第 44 行）；包络 = 滤波 + 统计量直接计算；只有 s4 品18双模态用可分离非线性最小二乘
  （`s4_dynamic_pairs.estimate` 第 11–29 行：内层 `numpy.linalg.lstsq` 解复系数，
  外层 `scipy.optimize.least_squares` 有界 TRF 求频偏与衰减率）。
- **加权方式**：基频评分权重 $1/\sqrt{k}$；常规分音频率/振幅按有效训练遍等权平均，
  细包络按有效遍等权平均功率后扣底噪功率；双模态残差乘
  $w_i=1/\max(|z_i|,\;0.045\max_j|z_j|)$，平方和内的有效权重是 $w_i^2$。
- **不是误差权重的三样**：导出的增益（0.025/RMS 与 0.85/peak）、起音淡入（96/192 帧）、
  插值权重 α——这些都在求参之后，不属于优化目标（`Fitting-Methods.md` 第 66–73 行，
  `export_clean_kit.export` 第 75–76 行逐字对应）。

这一点对论文很关键：不能把 V2.0 描述成"用统一目标函数拟合全琴"，
它本质是**逐分音的谱峰参数提取 + 少量特例优化**，是分析式估计而非端到端优化。

训练数据细节（我的 `all_positions.train` 第 21–32 行）：87 条训练单音
（44 位置 × 2 遍 − 四弦品15缺第3遍的 1 条）；底噪 `floor` 用 ZOOM0044 环境声在
110/220/440/880/1760Hz 五处轨迹的中位数；第 2 遍只用来读品位标签、不参与求参。
这与我报告 3.1 节写的完全吻合。

插值机制（我的 `all_positions.interpolate` 第 38–62 行）：半音权重
$\alpha=(n-L)/(H-L)$，对**分音/基频之比、包络、细轨迹**线性混合，频率比再乘
$f_\mathrm{open}2^{n/12}$；相位走圆上插值 $\phi_L+\alpha\arg(e^{j(\phi_H-\phi_L)})$；
一侧缺细轨迹用该侧基础包络补；锚点重合取 α=0，最高品沿用前品音色升半音。
即"插值"是在**参数空间**做的，不是音频空间——印证 0.3 节"无法靠换采样打补丁"。

我在 `Fitting-Methods.md` 里写的复现核验表：以我发布 ZIP 的 clean.json 为基准（SHA-256
`18d42c83…`）：归档参数重新导出 128/128 逐字节一致；从 stage-3 录音重算，
用我现存的源码卷积是 121/128（四弦 fret25–31 有差异），改用镜像延拓的 `reflected_analysis`
处理品21/24 专门模型后 128/128 逐字节一致。镜像延拓是**我根据归档结果核验出的等效实现**，
当时生成这两份参数的独立历史源码我没有保留——这是复现里的一个诚实边界，论文若谈可复现性
应如实写。该核验"只针对模型参数文件，不评价真实乐器相似度"，
与本链路关心的听感/拟合度是两回事，不能混用。

**本地复现实测（2026-12-19）**：在隔离 venv（复用系统 numpy 2.5.5 / scipy 1.18.1，
另装 soundfile 0.14.0）运行 `python reproduce.py --out replay_check`（默认模式，从归档参数
重导出，不需原始录音），输出 `Exported string 1..4, 128/128`，
生成 clean.json 的 SHA-256 = `18d42c83f1be8d4a842816b7ef2f9c5f315bbc3157a790cb3b6a1c854544eb7b`，
与发布版逐字节一致，退出码 0。这独立印证了文档核验表的第一行。
（备注：requirements.txt 写的 numpy==2.5.5 / scipy==1.18.1 在当前 pip 源无法直接安装，
故复用系统已装版本；soundfile 从 PyPI 下载中断，改用清华镜像装成。）

我的训练/对照设置：第 1、3 遍拟合，第 2 遍作同场次开发验证集。
所以 44 个位置的指标是**训练集自评 + 同场次验证**，不能外推到其余 84 音、
其他力度、技法或录音场次（我的报告 3.1 节）。第四弦品15 只有第 1、2 遍，依据较弱。

我的 44→80 插值（我的报告 3.5 节）：在实测点之间插值**分音频率相对基频的比例、
包络及相位**，再按目标音高生成各位置参数；特殊拍动分量在导出时展开为独立振荡器。
运行时逐帧合成，音源里没有整音 WAV 或起音片段——所以**无法靠替换音频片段打补丁**，
只能改参数或另加层，这是本链路走"残差叠加"而非"换采样"的原因。

参数包把拟合结果"烘焙"成静态数值，运行时零拟合、纯查表振荡——离线拟合 + 在线查表合成。
`verification.json` 里的 `worst_rms 2.7e-7` 和 `peak_error 1.7e-5`
是**渲染器对参数包的复现误差**（同一份参数渲染两次的一致性），
不是"合成音对录音的拟合误差"，两者不能混为一谈。

### 0.4 重点在哪里：清晰起音，不是"干净"的音色

我起的标题和 variant 都指向 `clean-attack`——**重点是"起音清晰"，而不是音色纯净/干净**。
我把 B 版相对此前版本的卖点写成"清晰起音 + 振幅包络 + 省略开头 20ms 静音"。
从设计看，它把力气花在两件事上：

1. **起音要干净利落**：把开头 20ms 对齐静音去掉，让拨弦从第 0 帧开始；
   用逐模态的细粒度包络（起音头 5ms 折点）刻画起音瞬间的振幅爬升。
2. **稳态要准**：24 个模态 + 各自包络，把实测音的谐波结构和衰减曲线拟进去。
   这也是它稳态频谱误差 2.84 dB 的来源。

**关于噪声层——是我主动移除，不是拟合丢失**（我的报告 3.4 节）。
V2.0 之前我做过三版：强化义甲版加了提前触发的碰撞+摩擦层，起音前 9ms 对随后 30ms
的能量比实测中位数 −30.31 dB、强化版 −3.37 dB（过响）；轻量版 −29.19 dB 但我仍听到噪声；
复查又发现基础合成器在起音后约 90ms 内叠了四频段随机噪声。
**我在 B 版把这两层附加声音全部移除**，只保留模态振动。
所以 V2.0 不是"没提取到噪声"，而是**我试过、听感不合格、主动砍掉**——
论文里应写成设计取舍，不是算法能力的缺失。
它同样不做同情共振、立体声展开、力度采样（单声道，力度只调增益）。

一个易混点：`clean` 修饰的是 `attack`（起音方式），不是"干净的音色"。
本链路的实测对比显示 V2.0 听感偏"细、假"，正因为它没有触弦噪声与琴体共鸣，
"清晰"做到了，"饱满"没有做到。

### 0.5 我在 V2.0 之后自己做的起音后续实验（我的报告第 6 节）——本链路的定位坐标

我在拟合报告第 6 节记下了 V2.0 之后自己做的起音实验，论文里必须引用并区分：

| 方案 | 做法 | 前4ms误差中位数 | 前15ms误差中位数 | 平坦度误差中位数 | 结局 |
|---|---|---:|---:|---:|---|
| 2.0.0 B 版 | 双淡入，无噪声层 | 7.57 dB | 2.16 dB | 0.1089 | 已交付 |
| 仅缩短淡入 | — | 4.31 | 2.07 | 0.1093 | 诊断用 |
| 短残差试验 | 含训练实录残差 | 2.66 | 1.08 | 0.0783 | 未采用 |
| 方案6 参数化瞬态 | 九频段随机激励 | 2.43 | 0.92 | 0.0295 | **因新增噪声被排除** |
| 纯包络候选 | 10 个增益控制点 + 余弦过渡，60ms 后恢复 V2.0 | 2.72 | 1.14 | 0.1091 | 待听感确认 |

口径（我的报告 6.1 节）：每音算前 4/15ms RMS 与 50–150ms RMS 之比取 20log₁₀，
频谱平坦度用前 15ms 单声道加 Hann 窗，逐位置取对实录的绝对误差、再取 44 项中位数。
附录给出了 44 个位置逐条的前 15ms 相对能量，可直接当本链路的对照真值表。

**这对本链路意味着什么**：
1. 我的"短残差试验"用的就是训练实录残差，指标（2.66/1.08/0.0783）与本链路同源，
   是最直接的可比基线；但我没有采用，报告里也没写听感原因。
2. 方案6 证明**随机瞬态即使指标最好也会被耳朵否决**——这是本链路坚持"从实测录音提残差、
   不做参数化随机激励"的实证依据，论文里可作为核心论证。
3. 纯包络候选 42/44 位置更接近实录，但"未充分恢复触弦的宽带质感"——
   说明只调包络能修起音强弱、修不了质感，与本链路第 1 节的三条归因一致。
4. 我那些候选只改波形不改参数包，本链路是离线后处理加层；两者路线不同，我在报告里写明了
   "正式发行以 2.0.0 为准"，本链路的原型结果不可写成已并入模型。

### 0.6 能否改 V2.0 的拟合方案，把起音做进去（路线判断）

**结论：对 44 个实测音不会更好；对 84 个插值/外推音可能更差。改拟合方案的收益在
"在线可用 + 覆盖全音域"，不在音质本身。** 依据三条：

1. **我自己已经把这条路走过三遍**（我的报告第 6 节）：纯包络候选（前15ms 1.14dB，质感未恢复）、
   短残差试验（1.08dB，同源技术但我未采用）、方案6 随机瞬态（0.92dB，指标最好但我听到新噪声后排除）。
   指标最低的方案6 被我耳朵否决——说明在这条路上"指标更优 ≠ 听感更好"，
   而本链路的实测残差恰好避开了方案6 的失败原因（不用随机激励）。
2. **84 个音没有实测残差**。V2.0 是 44 实测 + 80 插值 + 4 外推；把残差固化进参数包，
   要给全 128 音每音一份，插值音没有录音依据只能猜，等于把 44 音的残差特征外推——
   正是我在报告 3.1 节警告的"44 位置的指标不能外推到其余 84 位置"。
3. **两个绕不开的偏差**：录音定弦与标称音高不符（品21 s3 实测 657Hz vs 标称 698Hz、
   品24 偏移），本链路靠 ratio 重采样在离线端逐音对齐；固化进参数包要在拟合阶段
   就处理它。另有 5 个坏音（pin21×4 + s3 pin09）稳态近底噪，作锚点会把缺陷固化。

**成本**：固化 44 音 3 秒全残差 = 24.2MB（float32 单声道），是 `clean.json` 10.6MB 的 2.3 倍；
若只固化起音头 60ms = 0.48MB，但尾音共鸣层就没了。这是"在线化"要付的实实在在的代价。

**同口径自测**（`score_official_metric.py`，与我报告表格口径不同、绝对值不可横比，仅内部相对可比）：
V2.0→final6 前15ms 误差 2.96→1.57dB（改善 46%）、频谱平坦度误差 0.0929→0.0248（改善 73%），
但前4ms 误差 3.11→4.02dB（**变差 29%**）。说明本链路强在 15ms 尺度与质感，最短的 4ms 冲击反而退步，
论文里不能只报变好的两项。

**可推进的下一步**（若目标是进 App 而非只发论文）：不做全残差固化，改做"参数化的
起音头 + 可插值共鸣标量"——从 44 音残差里拟合少量标量（起音强度、衰减时间、共鸣增益），
按 fret 插值到 128 音，运行时用参数生成而非搬波形。这条路同时避开方案6 的随机噪声、
纯包络候选的质感缺失，也绕开 24MB 的体积问题；但它是新的拟合方案，需重新做听感验收。
具体技术路线见 0.7。

### 0.7 "参数化起音头 + 可插值共鸣标量"技术路线

> 状态：路线已用 44 音数据验证可行性（`diag_param_smooth.py` / `param_smooth.json`），
> 但**尚未实现、未生成音频、未并入工程**。当前成品仍是逐音搬波形的 final6。
> 本节回答的是"这条建议路线具体怎么走、凭什么走得通"。

**核心问题**：final6 每个音存一份 3 秒残差波形，44 音 = 24MB，且插值音没有实测残差。
参数化要问的是——残差里哪些量能压成少数标量、按 fret 插值？判据是**沿 fret 的平滑性
与分组结构**：一个量若逐音跳变，就不能插值、只能逐音存；若在弦内近似常数，则按弦聚类即可。

**三类参数的归宿（44 音实测，剔除 6 个坏音后 38 锚点）**：

| 参数 | 沿 fret 单步跳变 | 分组判据（组内/组间方差） | 归宿 |
|------|-----------------|--------------------------|------|
| 起音亮度（频谱质心） | 35%（含坏音污染） | **0.04**（剔除后）——弦级常数 | 按弦聚类，4 套 |
| 起音噪声度（带外能量比） | 28% | **0.20**（剔除后）——弦级常数 | 按弦聚类，4 套 |
| 起音强度（起音/稳态 dB） | 27%，逐音跳 | **1.31**——逐音特异 | 不插值，用衰减时间预测 |
| 共鸣衰减 τ（−40dB 时间） | **22%**，单调下降 3.0→0.3s | 连续量 | 按 fret 插值 |
| 音高偏差 cents | 31%，散乱 −1~−35 | 无趋势 | 不插值，沿用实测音格 |

**关键发现——起音强度可由共鸣衰减预测**：剔除坏音后，起音强度(dB) 与衰减时间 τ 的
相关系数 **r = −0.846**（n=38），拟合 `loud = −8.6·ln(τ) + 24.4`，残差 std 2.89dB、
平均绝对误差 2.25dB。物理含义：衰减越快的音（高把位）起音相对越突出——这本来就是
同一根弦的同一物理机制。因此**不必为插值音单独猜起音强度**，插值 τ 即可同步推出。

**每弦起音模板（剔除坏音后的中位数，IQR）**：

| 弦 | 频谱质心 kHz | 噪声度 |
|----|-------------|--------|
| s1 | 3.73 [3.39–4.25] | 0.071 [0.052–0.138] |
| s2 | 2.37 [2.23–2.56] | 0.073 [0.050–0.101] |
| s3 | 2.21 [2.04–2.27] | 0.057 [0.047–0.077] |
| s4 | 2.06 [1.94–2.42] | 0.173 [0.111–0.297] |

s1（高音弦）明显最亮，s4 噪声度最高——低音弦的触弦噪声相对更多，与物理直觉一致。

**离线—在线两段式设计**：

1. **离线提参**（一次性，38 锚点）：对每个音提取 `τ`、`loud`、`centroid`、`noise`。
   坏音（pin21×4 + s3 pin09，稳态近底噪）不提参，起音模板由同弦健康音中位数代替。
2. **参数包**：每弦 2 个模板标量（质心、噪声度）+ 每音位 1 个 τ（44 个，坏音用邻位插值填）。
   总计 O(100) 个标量，KB 级，对比 24MB 全残差与 10.6MB 的 `clean.json`。
3. **运行时合成**（全 128 音，含 84 个无实测音）：`τ(fret, string)` 线性插值 →
   `loud(fret)` 由 τ 经上式推出 → 起音头用弦级质心/噪声度生成一个宽带瞬态包络，
   共鸣尾用 τ 控制指数衰减，两者按 loud 加权 → 叠加到 V2.0 原有正弦基底上。
   V2.0 的 `clean.json` 不变，只在渲染端多一层参数化起音/共鸣。

**与三条已有路线的关系**：本路线**不是完全无随机激励**（见本节末"与我方案6的关系"，
底层仍用固定种子噪声，只是受实测标量约束，不能声称已避开方案6 的失败原因）；
不是纯包络（保留噪声/共鸣质感，补上 1.14dB 候选缺失的部分），
也不搬波形（绕开 24MB 与插值音无依据的问题）。它是"用少量实测标量约束一个生成器"，
介于"固化全残差"与"改拟合方案"之间。

**必须诚实标注的三个未解决点**：

- **2.25dB 的起音强度预测误差**是系统性偏差，不是噪声——高把位个别音会偏亮或偏暗，
  需听感验收，不能只报相关系数。
- **插值音无录音可验**：84 个音只能检查参数连续性（单调、无跳变），
  无法像 44 音那样做录音 vs 合成的听感对比。我在报告 3.1 写的"不可外推"警告仍适用。
- **弦级模板掩盖弦内差异**：组内外比 0.04/0.20 说明大部分音可聚类，但 IQR 内仍有音
  （如 s4 噪声度 0.11–0.30）偏离中位，聚成 4 套会抹掉这些个体差异。

**实现状态（2026-12-19）**：生成器 `build_param_pack.py` 与运行时合成器
`render_param.py` 已完成，参数包 `param_pack.json` 仅 **9,108 字节**（对比 24MB 全残差）。
合成端严格只查 `(string, fret)` + `clean.json` 音高，不读任何逐音录音/残差。
三方对比 44 个已生成在 `param_trio/`（每段 9.5s：录音 / final6 / 参数化，中间 0.25s 静音）。

**合成模型两层**：
1. 起音头（0–60ms）：1ms 线性 rise → 指数快衰（τ=30ms）；24 谐波梳按弦级质心 tilt
   （`k_scale=clip(centroid/f0,2,24)`）+ 弦级噪声度混入高通白噪声；幅度由
   `loud=−8.62·ln(τ)+24.40` 定。
2. 共鸣层：低通平滑噪声 × `exp(−t/τ)`，幅度 0.025×0.09。
   合成后峰值限幅到 0.95，避免 align() 用稳态做分母把起音顶爆。

**三方打分（`score_trio.py`，按我报告 6.1 同口径，对录音绝对误差中位数）**：

| 方案 | 前4ms(dB) | 前15ms(dB) | 平坦度 |
|------|-----------|-----------|--------|
| final6（38健康） | 4.02 | 1.39 | 0.0218 |
| **参数化（38健康）** | **2.66** | 1.46 | 0.1307 |
| V2.0（我的报告6.2） | 7.57 | 2.16 | 0.1089 |
| 短残差试验（我的报告） | 2.66 | 1.08 | 0.0783 |
| 方案6（我的报告，指标最好但被否决） | 2.43 | 0.92 | 0.0295 |

读法（不能只报好看的）：
- **前4ms 2.66**：优于 final6、等于短残差试验。第一版用 12ms rise 时是 9.36（比 V2.0 还差），
  原因是人为 attack ramp 让第 0 帧无声；缩到 1ms 后修复。这是"参数化能复现冲击"的证据。
- **前15ms 1.46**：与 final6（1.39）相当，起音强度量级对（参数化/final6 中位 1.16×，
  对录音平均对数误差 0.096dex，比 final6 的 0.131dex 还小）。
- **平坦度 0.1307 是真实短板**：远差于 final6（0.0218），甚至略差于 V2.0。
  原因是合成端用白噪声 + 规整谐波梳，高频偏多、质感偏"沙"。但要注意录音自身平坦度
  就有 0.20——final6 的 0.02 其实是把质感大幅平滑后的结果，不是越接近 0 越好。
  这一项必须靠听感判断，不能只看数字下结论。
- **削波**：录音自身 13/38 削波（peak>0.99），参数化 11/38，其中仅 s4 pin12、s1 pin18
  两个是参数化新引入。根源是 align() 用 0.4–0.8s 稳态做分母（沿用 final6 基准），非模型缺陷。

**与我方案6的关系——必须点明的风险**：0.7 的参数化起音头底层用的是
固定种子白噪声 + 谐波梳（受弦级质心/噪声度约束），**本质上仍是随机激励**；
我的方案6（九频段随机瞬态，指标 2.43/0.92/0.0295 最好）正是因我听到新增噪声被我排除
（0.5 节）。本路线的约束比方案6强（弦级实测质心/噪声度 + 由 τ 预测的强度，不是自由九频段），
但**没有证据保证它不会重蹈方案6的覆辙**——平坦度 0.1307 偏高就是预警信号。
这一条必须靠听感验收，不能用"指标比 final6 好"替代。若听出新增噪声，应退回到
"从实测残差取模板 + 仅插值标量"的半参数化，而不是随机生成。

**未做**：84 个插值音的参数化音频（参数包已覆盖 fret 0–31 全格，但三方对比只对 44 锚点）；
把参数化合成器并入工程；听感验收（尤其质感/新增噪声一项）。下一步先听这 44 个三方对比，
确认参数化在质感上没有明显退化，再谈覆盖全 128 音。

---

## 1. 问题：V2.0 起音为什么"细、假、没有触弦感"

V2.0 用 128 音独立拟合的正弦模态（`clean.json`，每音 24 个模态，48kHz，单声道）。
它精确复现**稳态频谱**（s1 稳态谱误差 2.84 dB，优于 App 实测模态的 6.59 dB），但起音缺失，原因有三：

1. **纯正弦无法表达宽带触弦噪声**。拨片击弦的瞬态是全频带冲击，正弦模态只在各自频点振动，合成出来是"淡入的正弦叠加"。
2. **相位不齐 + 淡入**。V2.0 每个模态有独立初相（相干度仅 0.03–0.22），叠加后起音互相抵消，是渐强而非冲击，主观上"起不来"。
   注：我在 V2.0 里已省略开头 20ms 对齐静音（实测前 20ms 有 956/960 个非零点，并非静音），
   这不是起音虚弱的成因；起音从第 0 帧就开始了，弱在包络形态与相位，不在起始延迟。
3. **没有同情共振 / 琴体共鸣**。录音尾音 1.6–2.8s 的频谱里非谐波峰（不属于目标弦整数倍谐波）占 32.9%（s1）、35.7%（s4）；V2.0 只有 1.2%。这部分是其他弦被带响 + 琴体共振，正弦模型完全没有。

结论：稳态交给 V2.0，起音和共鸣从实测录音里以**残差**形式提取后叠加。

---

## 2. 链路总览

```
stage-3 录音 (24bit/48k/stereo)
   │
   ├─(a) onset 检测：20% 峰值阈值，0.5ms hop
   ├─(b) f0 实测：0.3–1.0s 窗自相关，hint = 音位标注的预期 fret 音高 ±15%
   ├─(c) 吸附到 V2.0 同弦音格 → ratio = V2.0f0 / 录音f0
   │
   ├─(d) 分段时变残差：录音 − 分段最小二乘正弦重建
   │       50ms 窗 / 25ms hop，26 次谐波，Hann 加权重叠相加
   │       重建只覆盖 0–1.2s 稳态窗的拟合系数，逐段外推到全 3s
   │       2.85s 起淡出，3.0s 归零（消边界咔嗒）
   │
   ├─(e) 音高对齐：残差按 ratio 重采样（线性插值），与 V2.0 音高一致
   │
   └─(f) 叠加：mix = V2.0 + 1.5 × 1.6 × 残差
            稳态 RMS(0.4–0.8s) 统一归一到 0.025
            输出 mono→stereo 双声道相同
```

---

## 3. 关键判据与参数（为什么是这些值）

### 3.1 onset 用 20% 峰值阈值，不用 5%

5% 阈值对起音渐强的音会**提前触发**。实测：

| 弦 | 5% 阈值 | 20% 阈值 | 真实起音（最大上升沿）|
|----|---------|----------|----------------------|
| s1 open | 0.3020s | 0.3025s | 0.3115s |
| s2 open | 0.2890s | 0.3030s | 0.3030s |
| s3 open | 0.2940s | 0.3035s | 0.3035s |
| s4 open | 0.2990s | 0.3010s | 0.3010s |

s2/s3 的 5% 检测点比真实起音早 14ms / 9.5ms。那十几毫秒里录音还是静音，
但重建层给的是满幅正弦，残差把它当成瞬态提出来，叠出**假起音**——听感上"打过头、很假"。
改用 20% 后 s2/s3 自动对齐，s1/s4 只移动 0.5ms / 2ms，已确认过关。

### 3.2 残差必须覆盖 3 秒，不能用 1.5 秒

同源共振在尾音区 1.6–2.8s。初版残差只提 1.5s、1.35s 就淡出，
那段叠加层完全空缺，只剩 V2.0 的纯正弦衰减，听起来"尾音少了同频共振"。
s1 的尾音/稳态 RMS 比因此从 0.175 掉到 0.141（音高对齐版更严重）。

### 3.3 用分段最小二乘，不用全程常数系数

全程常数系数会把尾音的自然衰减误算成"负残差"，叠加时反而抵消 V2.0 的尾音。
50ms 分段拟合让重建层跟随振幅包络的时变，残差里保留的是：
起音宽带噪声 + 谐波幅度的快波动（琴体共鸣/拍频）+ 非谐波同情共振。

### 3.4 音高对齐用 ratio 重采样残差，不改 V2.0

录音 f0 与 V2.0 标称值有 1–35 音分偏差（s1 open −9.4、pin12 −25.8、s2 pin21 −35.0）。
不对齐会产生两个相近频率的拍频，听感是"叠加感/双层音"。
把残差按 `ratio = V2.0f0 / 录音f0` 线性插值重采样，与其对齐，V2.0 本身不动。

### 3.5 f0 检测必须用音位标注做 hint

全域自相关会在基频与低八度/高次谐波间跳错。实测 s2 pin24 全域检测成 248.7Hz
（实际 1000Hz），吸附到 fret7 而非 fret31。用音位预期音高 ±15% 作窗后全部正确。

---

## 4. 验证数据

### 4.1 起音幅度（归一化到稳态 RMS=1，前 5ms）

| 弦 | 录音 | 初版(final4) | 修正后(final6) |
|----|------|--------------|----------------|
| s1 | 3.84 | 3.91 (1.0×) | 4.12 (1.1×) |
| s2 | 4.79 | 过冲 11× | 3.78 (0.8×) |
| s3 | 4.72 | 6.67 (1.4×) | 4.68 (1.0×) |
| s4 | 8.76 | 6.24 (0.7×) | 5.72 (0.7×) |

### 4.2 尾音非谐波峰占比（1.6–2.8s，录音 → final4）

| 弦 | 录音 | V2.0 | 修复后 |
|----|------|------|--------|
| s1 | 32.9% | 1.2% | 32.1% |
| s2 | 35.2% | 21.6% | 48.0%（偏多，待听感确认）|
| s3 | 22.0% | 0.9% | 23.9% |
| s4 | 35.7% | 29.3% | 40.0% |

### 4.3 稳态频谱误差（未变，V2.0 本身优于 App）

s1 2.84 dB、s4 2.88 dB；App 实测模态 s1 6.59 dB、s4 7.00 dB。

### 4.4 音源质量判据：pin21 四弦与 s3 pin09 不能做残差锚点

这 5 个音的缺陷**在录音源里，不在处理链路**。三个独立指标交叉确认：

| 音 | 起音峰/稳态 | 稳态/底噪 | 稳态窗 f0 峰能量占比 | −40dB 衰减 | 判定 |
|----|------------|----------|---------------------|-----------|------|
| s1 pin21 | 487× | 3.3× | **0.056** | 0.26s | 不可用 |
| s2 pin21 | 76× | 17.3× | 0.749 | 0.58s | 不可用 |
| s3 pin21 | 375× | 4.6× | **0.013** | 0.18s | 不可用 |
| s4 pin21 | 88× | 6.5× | 0.762 | 0.64s | 不可用 |
| s3 pin09 | 118× | 11.8× | 0.876 | 0.65s | 不可用 |
| 正常音范围 | 17–54× | 34–55× | 0.94–0.98 | 1.15–3.02s | 可用 |

- **稳态/底噪**：稳态窗(onset+0.4–0.8s) RMS ÷ 录音末尾 0.5s 本底 RMS。s1/s3 pin21 只有 3.3×/4.6×——所谓"稳态窗"几乎就是底噪。
- **稳态窗 f0 峰能量占比**：窗内 FFT 中 k×f0 (k=1..8) ±3% 能量 ÷ 总能量。s1/s3 pin21 是 0.056/0.013，即那一段基本没有可辨识音高，是自相关 hint 约束下的伪峰。
- **−40dB 衰减**：坏音 0.18–0.65s，正常音 1.15–3.02s，短 3–10 倍。这是琴在高把位的真实物理特性（弦短、有效振动段短），**不是缺陷、不应抹掉**，但它意味着这些音没有可供提取的尾音共鸣层。

**锚点准入门槛**（三个都要过）：稳态/底噪 > 20×、f0 峰能量占比 > 0.5、−40dB 衰减 > 1.0s。
5 个音全部不达标：s1/s3 pin21 三项全败，其余两项败。

**与本链路的关系**：削波是真实存在的（这 5 个音 final6 输出 600–3400 个样本削到 1.0），但削波只是 `align()` 用近底噪的稳态窗做归一化分母、把起音相对放大后的**显影**；根源是录音本身没有稳态乐音。改归一化能去掉削波失真，救不回"薄、短、无共鸣"——那是源信号里就没有的。

### 4.5 全 44 音审查（按 4.4 门槛遍历）

`audit_all44.py` 对 44 个音逐一测三项指标，结果：**健康 26 / 不达标 18**。但不达标的原因分三类，不能一概剔除：

| 失败原因 | 数量 | 音 | 性质 |
|---------|------|-----|------|
| f0 占比 < 0.5 | 2 | s1 pin21 (0.056), s3 pin21 (0.013) | **真崩溃**：稳态窗无可辨识音高，伪峰 |
| 稳态/底噪 < 20 且 f0 占比正常 | 12 | s4 全弦 6 个（open/pin01/03/06/09/24）、s1 pin09/pin15、s2 pin18/pin21、s3 pin09/pin21 | **电平/物理**：f0 占比多 >0.9，音高清楚；s4 稳态/底噪中位仅 18.4（s1/s2/s3 为 32–38），是低音弦录音电平系统性偏低，非音质坏 |
| 仅 −40dB 衰减 < 1.0s | 4 | s1 pin24, s2 pin24, s3 pin18/pin24 | **物理真实**：高把位弦短、衰减快，应保留不抹平 |

单项统计：稳态/底噪<20 有 14 个、衰减<1.0s 有 12 个、f0 占比<0.5 只有 2 个。
**若按更严的"f0>0.5 且 稳态/底噪>10"**（排除电平误杀与物理短衰减），真正不能做锚点的只有 5 个：
s1 pin15、s1 pin21、s3 pin21、s4 pin21、s4 pin24。其中 s1 pin15（snr 5.8）是我这次新暴露的，之前没有列入。

**结论**：门槛不能一刀切。f0 占比是唯一可靠的"崩溃"判据；稳态/底噪须按弦归一（s4 基准低）；衰减短是物理特性不是缺陷。论文里应把锚点筛选定义为**分层判据**而非单一阈值。

### 4.6 补位对照（clean_sub/）

对指定的 5 个坏音，用相邻健康音的残差补位（同弦、f0 纯、稳态强）：

| 目标 | 供体 | 供体指标 (snr/占比/衰减) |
|------|------|------------------------|
| s1 pin21 | s1 pin18 | 47.4 / 0.995 / 1.15 |
| s2 pin21 | s2 pin24 | 26.6 / 0.994 / 0.90 |
| s3 pin21 | s3 pin18 | 26.3 / 0.979 / 0.94 |
| s4 pin21 | s4 pin18 | 30.6 / 0.994 / 1.80 |
| s3 pin09 | s3 pin06 | 37.8 / 0.999 / 1.96 |

残差经 `ratio = 目标标称f0 / 供体实测f0` 重采样对齐音高后叠加。

**关于过冲的实测结论（重要）**：我测过之后确认，V2.0 并不存在"起音过冲、影响全部 128 音"的情况。
V2.0 全部 128 音原始输出 peak 范围 **0.182–0.840，无一超过 1.0**，无过冲、无削波。
所谓"peak/稳态 3747×"不是过冲，而是 peak 除以 0.4–0.8s 稳态 RMS 得到的比值；
高把位音衰减极快（f27 起音 0.666，0.4s 后 0.000178），该窗已接近尾音，比值自然巨大。
时域包络单调衰减（f27 每 5ms peak：0.574→0.666→0.625→0.372→0.357→0.298→…→0.04），
峰值出现在 5–10ms 后平滑下降，不存在"冲高再回落"的过冲形态。

**真正的削波来自本链路的 `align()`，不是 V2.0**：`align()` 把 0.4–0.8s 稳态归一到 0.025，
高把位音在该窗已衰减到峰值的 1/140，于是整体增益 140×，把本来正常的 peak 0.666 顶到 93.7。
所以 44 音批次 final6 的起音削波是**归一化基准错误**造成的，衰减快的音（尤其高把位）最严重。
补位对照改用峰值归一到 0.98 后 clip 归零。正确修法是在链路端改响度基准（峰值归一或按弦/把位分档稳态窗），
**不需要也不应该去改 V2.0 渲染**。

**V2.0 起音真正的缺陷**（与幅度无关，是第 1 节那三条）：模态相位随机（相干度 0.03–0.22，
phase 均匀分布在 ±π），各分量起音不同相、互相抵消，包络是渐强而非冲击；且纯正弦无宽带触弦噪声、无同情共振。
这才是"细、假、没触弦感"的来源，靠残差层补，而不是靠限制幅度。

---

## 5. 音位—fret 映射（第三批 44 个实测位置）

| 标注 | fret | 说明 |
|------|------|------|
| open | 0 | 空弦 |
| xiang5 | 5 | 相5 |
| pin01 / 03 / 06 | 7 / 9 / 12 | 实体品号 + 6 |
| pin09 / 12 / 15 | 15 / 18 / 21 | 实体品号 + 6 |
| pin18 / 21 | 24 / 27 | 实体品号 + 6 |
| pin24 | 模型 **30** / 实测吸附 **31** | 我的报告 3.1 节：模型侧品24=fret30，品25 才沿用品24 音色升半音到 fret31。但录音定弦偏高（我也注意到"品24录音也有偏移"），实测 f0 自动吸附到 fret31；本链路按实测音高对齐，故用 31 |

四弦 × 11 音位 = 44 个实测位置；其余 84 音（80 插值 + 4 外推）是 V2.0 合成，无对应实测，
本链路不覆盖。

**与我报告口径的统一**：我在报告 3.1 节写"品18↔fret24、品24↔fret30、品25=31"，
与模型参数一致；本链路表中 pin24 记 31 是**实测音高吸附结果**，两者不矛盾——
V2.0 按品号 30 合成目标音高，录音按偏高半音的实际定弦弹，差值在音高对齐时由 ratio 吸收。

---

## 6. 已知限制 / 论文可讨论点

- **s2 尾音非谐波占比 48% 高于录音 35.2%**，可能补过头；单次听感未判定为问题，需在论文里作为"共鸣层增益的弦间差异"讨论。
- **高把位音尾音/稳态比偏低**：pin18–pin21 多为 0.025–0.11，低把位 0.1–0.4。部分是物理特性（高把位弦短、衰减快），部分是品21录音本身只有 4.2s。
- **pin21 四弦 + s3 pin09 属低质录音（见 4.4）**：源信号稳态段近乎底噪，不应作为扩展锚点。若按 fret 插值残差，它们会把"无稳态/无共鸣 + 起音削波"传给 fret 邻域（尤其 fret27 一带），是系统性污染；若只插值标量参数，也须先把这 5 个音的起音强度从削波虚高值剔除。"短衰减"是真实物理特性，插值时应保留而非抹平。
- **残差为单声道提取后双声道复制**，未做立体声展开；App 实测模态有立体声与同情共振，V2.0 是单声道，这是架构差异，非本链路缺陷。
- **24bit WAV 写回必须按 3 字节采样交错**（`np.stack([pack24(L),pack24(R)],axis=1).reshape(-1)`）；曾按单字节交错导致 peak 从 −49 飙到 −1 dBFS。
- 本链路是**离线后处理**；实时化需把残差固化为每音的额外模态/噪声层，是论文的 future work。

---

## 7. 复现

所有路径由 `scripts/config.py` 从环境变量解析，没有硬编码绝对路径；默认值适配标准同级目录布局。

```bash
# 可选覆盖
export ARP_REC_ROOT=/path/to/ElectricPipa/Recordings
export ARP_KIT_CLEAN=/path/to/ElectricPipa-Modal/modal-fitting/2.0.0/Sources/ElectricPipaKit/Resources/clean.json
export ARP_WORK=/path/to/ElectricPipa-Modal/attack-enhancement/data

# 渲染 V2.0 全部 128 音（本地模型，绕过 Bundle.module）
swiftc -O scripts/PipaModel_local.swift scripts/render_v20_all.swift -o render_v20_all
./render_v20_all data/v20_all data/clean.json

# 批量跑 44 个实测音，输出「录音 / final6」两段对比
python3 scripts/batch_all.py
# 结果在 data/all_notes/，含 manifest.json（每音 f0/fret/音分/onset/尾音比）

# 按 4.4 门槛遍历 44 音 -> data/audit_all44.json
python3 scripts/audit_all44.py

# 用相邻健康音残差补 5 个坏音位 -> data/clean_sub/
python3 scripts/clean_substitute.py

# 参数化路线：生成参数包(9KB) -> 合成三方对比 -> 按我报告口径打分
python3 scripts/diag_param_smooth.py   # -> data/param_smooth.json
python3 scripts/build_param_pack.py    # -> params/param_pack.json
python3 scripts/render_param.py        # -> data/param_trio/（44 个三方对比）
python3 scripts/score_trio.py          # -> 打分表，可比我报告 6.2 节
# score_trio 默认读库内精选音频 audio/parameterization_trio/，
# 设 ARP_TRIO 可指向完整生成目录。
```

随库自带中间数据：`data/clean.json`、`data/transient/*.npy`、`data/transient/meta*.json`、`data/all_notes/manifest.json`。生成的音频（v20_all、final6、param_trio 等）不入库。

输出格式：每文件 6.25s = 3s 录音 + 0.25s 静音 + 3s final6，48kHz/24bit/stereo。

## 8. 把 final6 扩展到 128 个音位（App v2.33，2026-12-24）

**问题**。App 自 v2.32 起，2.0 模态音色在 44 个实测锚点播放清洗后的阶段三录音，其余 84 个音位走各自的 2.0.0 拟合配方。但本文 §1 已经查明，V2.0 是正弦模态之和，自身没有宽带拨片起音；固定参数的 `final6` 残差当时又只存在于 44 个锚点。于是默认的 44+84 方案在每个锚点边界上都会跨过一道起音断层：一边有起音，一边完全没有。

**方法**。这一轮没有采用 §0.7 那条未发布的参数化路线，而是直接插值实测残差。`ElectricPipa/Scripts/extend_attack_layer_128.py` 保持 44 条实测残差逐字节不变，对每根弦上未实测的品位 f，取同弦左右相邻两个实测锚点 L < f < R，两者相距最多五个半音：

1. 按 `scale` 把两条锚点残差从 Int16 解回 2.0.0 原始声部域。
2. 按 `ratio = target_hz / anchor_hz` 重采样到目标音高，沿用 `export_attack_layer.py` 的线性插值，再补零或截断到 144000 帧。
3. 各自归一到单位峰值，按半音距离 `alpha = (f - L) / (R - L)` 混合。
4. 按 final6 的标定 `K * 1.6 * r_steady(f) / NORM_RMS` 乘以两个锚点峰值系数的线性插值定标，其中 `r_steady(f)` 是该音位 2.0.0 拟合音在 0.4–0.8 s 的 RMS，最后用各自的 `scale` 量化回 Int16。

五个稳态贴近底噪的锚点本来就借用了 `clean_substitute.py` 的健康邻居残差，因此插值不会引入坏录音。原先 44 锚点包的最高锚点是 pin31，而实录库最高只到 fret 30，四个 fret 30 音位因此没有残差；128 条目扩展一并把它们补齐。

**验证**。128 个音位全部加载到非空起音层。真实引擎上，44 个实测锚点的渲染结果与 v2.32 逐样本完全一致，105600 个浮点样本最大差 0.0，说明插值没有扰动任何一层实测残差。84 个插值音位的混合单位峰值落在 0.419–1.000，两条重采样波形没有互相抵消；总混合峰值最大 0.9696，没有削波。前 15 ms 起音与稳态之比的中位数在插值音位上是 20.0 dB，在 44 锚点上是 20.2 dB；残差相对 V2.0 前 15 ms 之比的中位数分别是 −9.0 dB 与 −6.4 dB。用真实引擎渲染的五音改前改后对照为工程输出目录下的 `final6_84_interp_compare.wav`。App v2.34 把按弦实录开关默认关掉之后，这套 128 音位拟合音色连同 128 条 `final6` 起音层成为默认发声，44 段清洗实录留作可选的 A/B 对比；它与更早的实录外推音色之间的全音域对照见 `../../recorded-playback-refinement/method.md` 第 7 节。

**证据边界**。84 条插值残差来自相邻锚点，不是本音位独立实测，因此 §4 的 44 位置拟合指标仍不外推到它们。新起音层的听感验收同样只有单一听者、没有盲 ABX，与 §6 的局限一致。参数化路线仍是未发布实验。复现方式：在 `ElectricPipa` 内依次运行 `Scripts/export_attack_layer.py` 与 `Scripts/extend_attack_layer_128.py`。
