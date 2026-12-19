# Created by Zehui Wu (吴泽荟) on 2026/12/18.

"""Fourth-string prototype with uncapped high-harmonic attenuation.

Uses takes 01/03 to fit the spectral correction and output level. Take 02 is
only used after parameters are frozen to render a listening comparison.
"""
import hashlib
import json

import numpy as np
import soundfile as sf
from scipy import ndimage, signal

from fit_fretted_modal import (ROOT, OUT, SR, POSITIONS, candidate_preset,
                               early_profile, estimate_pitch, harmonic_envelope,
                               note_source, synthesize, wav)

DEST = OUT / "s4-spectrum-prototype"


def rms(x, start=.15, end=.5):
    y = x[int(start * SR):int(end * SR)].astype(np.float64)
    return float(np.sqrt(np.mean(y * y)))


def hf_ratio(x):
    y = x[int(.05 * SR):int(.5 * SR)].mean(axis=1)
    freq, power = signal.welch(y, SR, nperseg=4096)
    low = np.trapezoid(power[(freq >= 0) & (freq < 3000)], freq[(freq >= 0) & (freq < 3000)])
    high = np.trapezoid(power[(freq >= 3000) & (freq < 20000)], freq[(freq >= 3000) & (freq < 20000)])
    return float(10 * np.log10(max(high, 1e-15) / max(low, 1e-15)))


def prepare(x, frames):
    y = x[:frames].copy()
    fade = int(.5 * SR)
    y[-fade:] *= np.linspace(1, 0, fade)[:, None]
    return y


def main():
    DEST.mkdir(exist_ok=True, parents=True)
    base = json.loads((ROOT / "Core/KitResources/model.json").read_text())["presets"][3]
    anchors = json.loads((ROOT / "Core/KitResources/fretted-fit.json").read_text())["anchors"]
    residual = np.fromfile(ROOT / "Core/KitResources" / base["residual_file"], dtype="<f4")
    rows = []
    for position, semitones in POSITIONS.items():
        expected = base["frequency_hz"] * 2 ** (semitones / 12)
        train = [wav(note_source(4, position, t))[int(.3 * SR):] for t in (1, 3)]
        pitches = [estimate_pitch(x, expected) for x in train]
        pitch = float(np.median(pitches))
        model = synthesize(base, residual, pitch)
        base_profile = early_profile(*harmonic_envelope(model, pitch))
        target = np.median([early_profile(*harmonic_envelope(x, f))
                            for x, f in zip(train, pitches)], axis=0)
        difference = target - base_profile
        gain_db = ndimage.gaussian_filter1d(difference - difference[0], .45)
        gain_db -= gain_db[0]
        gain_db = np.clip(gain_db, -100, 30)
        old_anchor = next(x for x in anchors if x["string"] == 4 and x["position"] == position)
        # Keep the prior decay correction to isolate the spectral change.
        trial = candidate_preset(base, gain_db, np.asarray(old_anchor["decay_db_per_second"]),
                                 old_anchor["slow_gain"])
        target_level = float(np.median([rms(x) for x in train]))
        target_hf = float(np.median([hf_ratio(x) for x in train]))
        variants = []
        for residual_scale in (0, .03, .1, .3, 1):
            candidate_residual = residual * residual_scale
            sound = synthesize(trial, candidate_residual, pitch, 4.1)
            level = np.clip(target_level / max(rms(sound), 1e-10), .05, 100)
            variants.append((abs(hf_ratio(sound) - target_hf), residual_scale, level))
        _, residual_scale, gain = min(variants)
        trial["output_gain"] *= gain
        held = wav(note_source(4, position, 2))[int(.3 * SR):]
        held_pitch = estimate_pitch(held, expected)
        current = candidate_preset(base, np.asarray(old_anchor["gain_db"]),
                                   np.asarray(old_anchor["decay_db_per_second"]),
                                   old_anchor["slow_gain"])
        old_sound = synthesize(current, residual, held_pitch, 5.0)
        new_sound = synthesize(trial, residual * residual_scale, held_pitch, 5.0)
        frames = int(5 * SR)
        sections = [prepare(x, frames) for x in (held, old_sound, new_sound)]
        # Shared peak safety only. The new candidate's absolute level was fitted
        # on train takes; no arbitrary per-section loudness matching.
        shared = min(1, .85 / max(float(np.max(np.abs(x))) for x in sections))
        gap = np.zeros((int(.45 * SR), 2), np.float32)
        name = f"s4_{position}_real_current_spectral.wav"
        dest = DEST / name
        sf.write(dest, np.concatenate([sections[0] * shared, gap, sections[1] * shared,
                                       gap, sections[2] * shared]), SR, subtype="PCM_24")
        row = {"position": position, "gain_db": np.round(gain_db, 3).tolist(),
               "global_gain": round(float(gain), 5),
               "open_residual_scale": residual_scale,
               "heldout_hf_db": {"real": round(hf_ratio(held), 2),
                                 "current": round(hf_ratio(old_sound), 2),
                                 "candidate": round(hf_ratio(new_sound), 2)},
               "heldout_body_rms": {"real": round(rms(held), 7),
                                    "candidate": round(rms(new_sound), 7)},
               "output": name, "sha256": hashlib.sha256(dest.read_bytes()).hexdigest()}
        rows.append(row)
        print(position, row["heldout_hf_db"], 'global', gain, flush=True)
    (DEST / "parameters-and-evaluation.json").write_text(json.dumps(rows, ensure_ascii=False, indent=2) + "\n")


if __name__ == "__main__":
    main()
