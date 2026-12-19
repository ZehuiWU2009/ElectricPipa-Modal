# Created by Zehui Wu (吴泽荟) on 2026/12/18.

"""Fit measured partials and a synthetic attack on takes 01/03."""
import json
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy import ndimage, signal

from fit_fretted_modal import ROOT, SR, candidate_preset, synthesize, wav
from prototype_s4_spectrum import hf_ratio

SOURCE = ROOT.parent.parent / "Pipa-sample/20261216"
OUT = ROOT / "Recordings/s4-modal-20261216"
TIMES = np.r_[np.arange(0, .101, .005), .13, .17, .22, .3, .45, .65,
              .9, 1.25, 1.7, 2.3, 3, 4, 5, 6, 7, 8]
BANDS = [(180, 1000), (1000, 3000), (3000, 7000), (7000, 15000)]


def load(folder, row):
    x = wav(folder / row["file"]).mean(axis=1)
    marker = round((row["onset"] - row["start"]) * SR)
    envelope = ndimage.uniform_filter1d(x*x, 96)
    first = max(0, marker - 1200)
    last = marker + 1200
    hits = np.flatnonzero(envelope[first:last] > .0025 * envelope[first:last].max())
    return x[first + hits[0]:]


def peaks(x, expected):
    y = x[int(.055*SR):int(.55*SR)]
    freq = np.fft.rfftfreq(131072, 1/SR)
    power = abs(np.fft.rfft(y*np.hanning(len(y)), 131072))
    candidates = freq[(freq > .94*expected) & (freq < 1.08*expected)]
    def strength(c):
        return sum(np.interp(c*k, freq, power)/k**.5 for k in range(1, 5))
    f0 = max(candidates, key=strength)
    result = []
    for k in range(1, 25):
        if k*f0 >= SR/2-500:
            result.append(k*f0)
            continue
        indices = np.flatnonzero(abs(freq-k*f0) < min(.018*k*f0, .3*f0))
        peak = indices[np.argmax(power[indices])]
        left, center, right = np.log(np.maximum(power[peak-1:peak+2], 1e-12))
        adjustment = .5*(left-right)/min(left-2*center+right, -1e-10)
        result.append(freq[peak] + np.clip(adjustment, -.5, .5)*SR/131072)
    return np.array(result)


def filtered(x, band):
    return signal.sosfilt(signal.butter(2, band, btype="bandpass", fs=SR, output="sos"), x)


def analyze(x, expected, floor):
    frequencies = peaks(x, expected)
    t = np.arange(len(x))/SR
    residual = x.copy()
    amplitudes, phases = [], []
    kernel = signal.windows.gaussian(1153, .003*SR)
    kernel /= kernel.sum()
    for f in frequencies:
        if f >= SR/2-500:
            amplitudes.append(np.zeros_like(TIMES))
            phases.append(0.)
            continue
        carrier = np.exp(2j*np.pi*f*t)
        demod = 2*signal.oaconvolve(x*carrier.conj(), kernel, mode="same")
        envelope = abs(demod)
        phase = np.angle(np.mean(demod[int(.005*SR):int(.035*SR)]))
        levels = np.interp(TIMES, t, envelope)
        levels = np.maximum(levels - 3*floor, 0)
        levels[TIMES >= t[-1]] = np.nan
        amplitudes.append(levels)
        phases.append(phase)
        residual[:4800] -= np.real(carrier[:4800]*demod[:4800])
    noise = [[float(np.sqrt(np.mean(b[i:i+480]**2))) for i in range(0, 3840, 480)]
             for b in (filtered(residual[:4800], band) for band in BANDS)]
    return frequencies, np.array(amplitudes), np.array(phases), noise


def render(params, seconds):
    t = np.arange(round(seconds*SR))/SR
    y = np.zeros_like(t)
    for f, levels, phase in zip(params["frequency_hz"], params["amplitudes"], params["phase"]):
        if f >= SR/2-500:
            continue
        y += np.interp(t, TIMES, levels)*np.cos(2*np.pi*f*t + phase)
    n = min(len(t), 4320)
    rng = np.random.default_rng(104)
    for band, levels in zip(BANDS, params["noise_rms"]):
        noise = filtered(rng.standard_normal(n), band)
        noise /= np.sqrt(np.mean(noise**2))
        y[:n] += noise * np.interp(t[:n], np.r_[0, np.arange(.005,.08,.01), .09],
                                  np.r_[0, levels, 0])
    y[:96] *= np.linspace(0, 1, 96)
    return y


def rms(x):
    return float(np.sqrt(np.mean(x*x)))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    resources = ROOT / "Core/KitResources"
    base = json.loads((resources / "model.json").read_text())["presets"][3]
    legacy = json.loads((resources / "fretted-fit.json").read_text())["anchors"]
    old = next(a for a in legacy if a["string"] == 4 and a["position"] == "high")
    spectrum_file = ROOT / "Recordings/fretted-modal-fit-20261210/s4-spectrum-prototype/parameters-and-evaluation.json"
    spectrum = next(a for a in json.loads(spectrum_file.read_text()) if a["position"] == "high")
    previous = candidate_preset(base, np.array(spectrum["gain_db"]),
                                np.array(old["decay_db_per_second"]), old["slow_gain"])
    residual = np.fromfile(resources / base["residual_file"], dtype="<f4")
    room = wav(SOURCE / "ZOOM0044/split/pipa01_room.wav").mean(axis=1)
    floor = rms(ndimage.gaussian_filter1d(room*np.cos(2*np.pi*500*np.arange(len(room))/SR), .003*SR))
    report = []
    for pin, batch in [(18, 44), (21, 45), (24, 46)]:
        folder = SOURCE / f"ZOOM00{batch}/split"
        rows = {r["take"]: r for r in json.loads((folder/"manifest.json").read_text())["files"]
                if r["string"] == "s4" and r["pin"] == f"pin{pin}"}
        expected = 110*2**(rows[1]["pin_n"]/12)
        takes = [analyze(load(folder, rows[i]), expected, floor) for i in (1, 3)]
        frequencies = np.median([a[0] for a in takes], axis=0)
        levels = np.stack([a[1] for a in takes])
        count = np.sum(np.isfinite(levels), axis=0)
        amplitudes = np.nansum(levels, axis=0)/np.maximum(count, 1)
        phases = np.angle(np.mean(np.exp(1j*np.array([a[2] for a in takes])), axis=0))
        params = dict(pin=pin, semitones=rows[1]["pin_n"], frequency_hz=frequencies.tolist(),
                      amplitudes=amplitudes.tolist(), phase=phases.tolist(),
                      noise_rms=np.median([a[3] for a in takes], axis=0).tolist())
        (OUT/f"pin{pin}-model.json").write_text(json.dumps(dict(times=TIMES.tolist(), **params), indent=2))
        real = load(folder, rows[2])
        seconds = min(8, len(real)/SR)
        new = render(params, seconds)
        old_sound = synthesize(previous, residual*spectrum["open_residual_scale"],
                               frequencies[0], seconds).mean(axis=1)
        n = min(len(real), len(new), len(old_sound))
        sections = [x[:n].copy() for x in (real, old_sound, new)]
        ratios = [round(hf_ratio(x[:, None]), 1) for x in sections]
        tails = [round(20*np.log10(max(rms(x[3*SR:4*SR]),1e-9)/
                                  max(rms(x[7200:24000]),1e-9)),1) for x in sections]
        for x in sections:
            x *= .025/max(rms(x[7200:24000]), 1e-8)
            x[-12000:] *= np.linspace(1, 0, 12000)
        gain = min(1, .85/max(np.max(abs(x)) for x in sections))
        gap = np.zeros(SR//2)
        audio = gain*np.concatenate([sections[0], gap, sections[1], gap, sections[2]])
        assert np.isfinite(audio).all() and np.max(np.abs(audio)) <= .851
        sf.write(OUT/f"s4-pin{pin}-comparison.wav", audio, SR, subtype="PCM_24")
        row = dict(pin=pin, fitted_fundamental_hz=round(frequencies[0],2),
                   heldout_fundamental_hz=round(peaks(real, expected)[0],2),
                   seconds=round(seconds,2), hf_db=ratios, tail_db=tails)
        report.append(row)
        print(row, flush=True)
    (OUT/"evaluation.json").write_text(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
