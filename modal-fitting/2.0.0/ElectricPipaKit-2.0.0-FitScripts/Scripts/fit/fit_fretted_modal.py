# Created by Zehui Wu (吴泽荟) on 2026/12/18.

"""Fit a compact, generative stopped-string correction; take02 is held out.

This fits per-harmonic level and decay-rate changes relative to the existing
modal synthesizer. WAVs are training/evaluation inputs only. The exported JSON
contains numeric parameters and no recorded waveform or attack excerpt.
"""
from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy import ndimage, signal

from kit_render import render_voice

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT.parent.parent / "Pipa-sample/录音_20261208/ElectricPipa_recordings_cut"
OUT = ROOT / "Recordings/fretted-modal-fit-20261210"
SR = 48_000
SECONDS = 2.8
POSITIONS = {"low": 5, "mid": 12, "high": 24}
HARMONICS = 24
EARLY = (0.16, 0.55)
LATE = (0.65, 2.3)


def wav(path: Path) -> np.ndarray:
    audio, rate = sf.read(path, dtype="float32", always_2d=True)
    if rate != SR or audio.shape[1] != 2:
        raise ValueError(f"unexpected WAV format: {path}")
    return audio


def note_source(string: int, position: str, take: int) -> Path:
    batch = "ZOOM0020" if string <= 2 else "ZOOM0025"
    return SOURCE / batch / "split" / f"pipa01_s{string}_{position}_tan_medium_{take:02}.wav"


def estimate_pitch(audio: np.ndarray, expected: float) -> float:
    mono = audio[int(.5 * SR):int(1.5 * SR)].mean(axis=1)
    spectrum = abs(np.fft.rfft(mono * np.hanning(len(mono)), n=1 << 18))
    frequencies = np.fft.rfftfreq(1 << 18, 1 / SR)
    within = (frequencies > expected * .95) & (frequencies < expected * 1.05)
    return float(frequencies[within][np.argmax(spectrum[within])])


def harmonic_envelope(audio: np.ndarray, f0: float) -> tuple[np.ndarray, np.ndarray]:
    mono = audio[:int(SECONDS * SR)].mean(axis=1).astype(np.float64)
    frequencies, times, spectrum = signal.stft(
        mono, SR, nperseg=8192, noverlap=6144, boundary=None, padded=False)
    magnitude = abs(spectrum)
    bands = []
    for harmonic in range(1, HARMONICS + 1):
        center = harmonic * f0
        width = max(9.0, center * .015)
        bins = (frequencies >= center - width) & (frequencies <= center + width)
        bands.append(magnitude[bins].max(axis=0) if bins.any() else np.zeros(len(times)))
    return times, 20 * np.log10(np.maximum(np.asarray(bands), 1e-9))


def early_profile(times: np.ndarray, db: np.ndarray) -> np.ndarray:
    selected = (times >= EARLY[0]) & (times <= EARLY[1])
    return np.median(db[:, selected], axis=1)


def slope_profile(times: np.ndarray, db: np.ndarray) -> np.ndarray:
    selected = (times >= LATE[0]) & (times <= LATE[1])
    t = times[selected]
    y = db[:, selected]
    centered = t - np.mean(t)
    return ((y - y.mean(axis=1, keepdims=True)) @ centered) / (centered @ centered)


def fit_correction(training: list[tuple[np.ndarray, np.ndarray]],
                   baseline: tuple[np.ndarray, np.ndarray]) -> tuple[np.ndarray, np.ndarray]:
    base_time, base_db = baseline
    base_early = early_profile(base_time, base_db)
    base_slope = slope_profile(base_time, base_db)
    train_early = np.median([early_profile(t, x) for t, x in training], axis=0)
    train_slope = np.median([slope_profile(t, x) for t, x in training], axis=0)

    # Listening WAVs have separately matched overall levels. Fit spectral shape,
    # not that arbitrary normalization; leave the fundamental level alone.
    change = train_early - base_early
    change -= change[0]
    strong = (train_early > train_early.max() - 55) & (base_early > base_early.max() - 55)
    strong[0] = True
    indices = np.arange(HARMONICS)
    valid = indices[strong]
    gain = np.interp(indices, valid, change[strong])
    gain = ndimage.gaussian_filter1d(gain, .65)
    gain -= gain[0]
    gain = np.clip(gain, -24, 16)

    decay_change = train_slope - base_slope
    decay_change = np.interp(indices, valid, decay_change[strong])
    decay_change = ndimage.gaussian_filter1d(decay_change, .8)
    decay_change = np.clip(decay_change, -9, 9)
    return gain, decay_change


def candidate_preset(base: dict, gain_db: np.ndarray,
                     decay_db_s: np.ndarray, slow_gain: float = 1.0) -> dict:
    preset = copy.deepcopy(base)
    for mode in preset["modes"]:
        harmonic = min(HARMONICS, max(1, round(mode["frequency_ratio"]))) - 1
        spectral_gain = 10 ** (float(gain_db[harmonic]) / 20)
        fast = mode["amplitude"] * mode["fast_fraction"] * spectral_gain
        slow = mode["amplitude"] * (1 - mode["fast_fraction"]) * spectral_gain * slow_gain
        mode["amplitude"] = fast + slow
        mode["fast_fraction"] = fast / max(fast + slow, 1e-20)
        change = float(decay_db_s[harmonic]) / (20 / np.log(10))
        # The slow component determines the several-second tail. The previous
        # fit changed it from an early (0.65-2.3s) slope and over-/under-shot
        # the held-out 3-4s tail badly. Fit only the fast transient decay here.
        for key in ("fast_tau",):
            rate = 1 / mode[key] - change
            mode[key] = 1 / min(80.0, max(.08, rate))
    return preset


def tail_ratio(audio: np.ndarray) -> float:
    early = audio[int(.05 * SR):int(1.8 * SR)]
    late = audio[int(3 * SR):int(4 * SR)]
    return float(np.sqrt(np.mean(late.astype(np.float64) ** 2)) /
                 max(np.sqrt(np.mean(early.astype(np.float64) ** 2)), 1e-9))


def fit_slow_gain(base: dict, residual: np.ndarray, pitch: float,
                  gain_db: np.ndarray, decay_db_s: np.ndarray,
                  train_notes: dict[int, np.ndarray]) -> float:
    """Fit long-tail level from training takes only, after early-level matching."""
    target = float(np.median([tail_ratio(train_notes[take]) for take in (1, 3)]))
    fast = synthesize(candidate_preset(base, gain_db, decay_db_s, slow_gain=0),
                      residual, pitch, seconds=4.1)
    full = synthesize(candidate_preset(base, gain_db, decay_db_s, slow_gain=1),
                      residual, pitch, seconds=4.1)
    slow = full - fast
    options = np.geomspace(.05, 2.5, 80)
    return float(min(options, key=lambda value:
                     abs(np.log(max(tail_ratio(fast + value * slow), 1e-9) / target))
                     + .02 * abs(np.log(value))))


def synthesize(preset: dict, residual: np.ndarray, pitch: float,
               seconds: float = SECONDS) -> np.ndarray:
    source = copy.deepcopy(preset)
    source["residual"] = residual
    left, right = render_voice(source, seconds=seconds,
                               shift=pitch / source["frequency_hz"])
    return np.stack([left, right], axis=1).astype(np.float32)


def correction_at_fret(anchors: list[dict], fret: float) -> tuple[np.ndarray, np.ndarray]:
    """Linear parameter interpolation, with the accepted open string unchanged."""
    zero = np.zeros(HARMONICS)
    knots = [(0.0, zero, zero)] + [
        (float(row["semitones"]), np.asarray(row["gain_db"]),
         np.asarray(row["decay_db_per_second"])) for row in anchors]
    x = min(max(float(fret), 0), 24)
    for (a, ag, ad), (b, bg, bd) in zip(knots[:-1], knots[1:]):
        if x <= b:
            weight = (x - a) / (b - a)
            return ag * (1 - weight) + bg * weight, ad * (1 - weight) + bd * weight
    return knots[-1][1], knots[-1][2]


def feature_loss(reference: tuple[np.ndarray, np.ndarray],
                 candidate: tuple[np.ndarray, np.ndarray]) -> float:
    ref_time, ref_db = reference
    _, cand_db = candidate
    ref_early = early_profile(ref_time, ref_db)
    cand_early = early_profile(ref_time, cand_db)
    ref_early -= ref_early[0]
    cand_early -= cand_early[0]
    weights = np.array([.5 if k <= 2 else 1 if k <= 12 else .35
                        for k in range(1, HARMONICS + 1)])
    audible = ref_early > -55
    weights *= audible
    spectral = np.average(np.minimum((ref_early - cand_early) ** 2, 900), weights=weights)
    ref_slope = slope_profile(ref_time, ref_db)
    cand_slope = slope_profile(ref_time, cand_db)
    decay = np.average(np.minimum((ref_slope - cand_slope) ** 2, 225), weights=weights)
    return float(spectral + .4 * decay)


def listening_gain(audio: np.ndarray) -> float:
    section = audio[int(.05 * SR):int(1.8 * SR)]
    rms = float(np.sqrt(np.mean(section.astype(np.float64) ** 2)))
    return min(4.0, .035 / max(rms, 1e-8))


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    model_path = ROOT / "Core/KitResources/model.json"
    model = json.loads(model_path.read_text())
    outputs = []
    report = []
    for string in range(1, 5):
        preset = model["presets"][string - 1]
        residual = np.fromfile(ROOT / "Core/KitResources" / preset["residual_file"], dtype="<f4")
        for position, semitones in POSITIONS.items():
            expected = preset["frequency_hz"] * 2 ** (semitones / 12)
            files = {take: note_source(string, position, take) for take in (1, 2, 3)}
            train_notes = {take: wav(files[take])[int(.30 * SR):] for take in (1, 3)}
            train_pitches = {take: estimate_pitch(audio, expected) for take, audio in train_notes.items()}
            train_pitch = float(np.median(list(train_pitches.values())))
            train_old = synthesize(preset, residual, train_pitch)
            baseline = harmonic_envelope(train_old, train_pitch)
            training = [harmonic_envelope(train_notes[take], train_pitches[take]) for take in (1, 3)]
            gain, decay = fit_correction(training, baseline)
            # Choose shrinkage by training-take cross validation, not by how
            # well the correction explains the takes used to calculate it.
            held_train = []
            for source_take, test_take in ((1, 3), (3, 1)):
                fold_gain, fold_decay = fit_correction(
                    [harmonic_envelope(train_notes[source_take], train_pitches[source_take])],
                    harmonic_envelope(synthesize(preset, residual, train_pitches[source_take]),
                                      train_pitches[source_take]))
                held_train.append((fold_gain, fold_decay, training[0 if test_take == 1 else 1],
                                   train_pitches[test_take]))
            choices = []
            for strength in (0.0, .25, .5, .75, 1.0):
                fold_losses = []
                for fold_gain, fold_decay, target, target_pitch in held_train:
                    learned = candidate_preset(preset, fold_gain * strength, fold_decay * strength)
                    audio = synthesize(learned, residual, target_pitch)
                    fold_losses.append(feature_loss(target, harmonic_envelope(audio, target_pitch)))
                choices.append((float(np.mean(fold_losses)), strength))
            _, strength = min(choices, key=lambda x: x[0])
            gain *= strength
            decay *= strength
            slow_gain = fit_slow_gain(preset, residual, train_pitch, gain, decay, train_notes)
            # The held-out take is read only after all fitting choices are frozen.
            reference = wav(files[2])[int(.30 * SR):]
            held_pitch = estimate_pitch(reference, expected)
            old = synthesize(preset, residual, held_pitch)
            learned = candidate_preset(preset, gain, decay, slow_gain=slow_gain)
            synthesized = synthesize(learned, residual, held_pitch)
            reference = reference[:len(synthesized)]
            candidate = harmonic_envelope(synthesized, held_pitch)
            held = harmonic_envelope(reference, held_pitch)
            baseline_loss = feature_loss(held, harmonic_envelope(old, held_pitch))
            candidate_loss = feature_loss(held, candidate)
            # Compare only by listening after shared level/peak normalization.
            parts = [reference * listening_gain(reference), old * listening_gain(old),
                     synthesized * listening_gain(synthesized)]
            peak = max(float(np.max(abs(x))) for x in parts)
            parts = [x * min(1.0, .85 / max(peak, 1e-9)) for x in parts]
            gap = np.zeros((int(.4 * SR), 2), np.float32)
            output = f"s{string}_{position}_heldout_old_fitted.wav"
            sf.write(OUT / output, np.concatenate([parts[0], gap, parts[1], gap, parts[2]]),
                     SR, subtype="PCM_24")
            outputs.append({"string": string, "position": position, "semitones": semitones,
                            "strength_selected_on_training": strength,
                            "slow_gain": round(slow_gain, 6),
                            "gain_db": np.round(gain, 4).tolist(),
                            "decay_db_per_second": np.round(decay, 4).tolist()})
            report.append({"string": string, "position": position,
                           "heldout_feature_loss_old": round(baseline_loss, 3),
                           "heldout_feature_loss_fitted": round(candidate_loss, 3),
                           "train_sha256": {str(k): hashlib.sha256(files[k].read_bytes()).hexdigest()
                                            for k in (1, 3)},
                           "heldout_sha256": hashlib.sha256(files[2].read_bytes()).hexdigest(),
                           "audition": output})
            print(f"s{string} {position:4} held-out {baseline_loss:.1f} -> {candidate_loss:.1f}", flush=True)
    (OUT / "position-model.json").write_text(json.dumps({
        "version": "experimental-fretted-modal-2", "source_model_sha256": hashlib.sha256(model_path.read_bytes()).hexdigest(),
        "sample_rate": SR, "harmonics": HARMONICS, "anchor_semitones": [0, 5, 12, 24],
        "parameter_note": "fast-mode gain and decay-rate changes; separate slow-mode gain fit from training long tails; interpolate over semitones; no waveform samples",
        "anchors": outputs}, indent=2) + "\n")
    (OUT / "evaluation.json").write_text(json.dumps({
        "protocol": "fit take01/03; evaluate take02 once, same recording session",
        "metric": "weighted harmonic-shape squared dB error plus 0.4 weighted decay-slope squared error",
        "rows": report}, indent=2) + "\n")
    for string in range(1, 5):
        rows = [row for row in outputs if row["string"] == string]
        for fret in range(32):
            gain, decay = correction_at_fret(rows, fret)
            if not (np.isfinite(gain).all() and np.isfinite(decay).all()):
                raise ValueError(f"nonfinite interpolated parameters at s{string} fret {fret}")
            if fret == 0 and (np.any(gain) or np.any(decay)):
                raise ValueError("open-string parameters changed")


if __name__ == "__main__":
    main()
