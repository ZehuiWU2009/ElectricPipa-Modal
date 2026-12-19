# Created by Zehui Wu (吴泽荟) on 2026/12/18.

"""Fit repeatable near-frequency pairs for string four, pin 18."""
import json
import numpy as np
import soundfile as sf
from scipy import signal
from fit_s4_high_positions import SOURCE, OUT, SR, TIMES, load, render, rms

folder = SOURCE / "ZOOM0044/split"
rows = {r["take"]: r for r in json.loads((folder/"manifest.json").read_text())["files"]
        if r["string"] == "s4" and r["pin"] == "pin18"}
model = json.loads((OUT/"pin18-model.json").read_text())


def measure(x, center):
    start = int(.1*SR)
    y = x[start:start+2*SR]
    window = np.hanning(len(y))
    spectrum = abs(np.fft.rfft(y*window, 524288))
    freq = np.fft.rfftfreq(524288, 1/SR)
    peaks = signal.find_peaks(spectrum)[0]
    nearby = peaks[abs(freq[peaks]-center) < 12]
    main, partner = freq[nearby[np.argsort(-spectrum[nearby])[:2]]]
    t = (start+np.arange(len(y)))/SR
    coeff = [np.sum(y*window*np.exp(-2j*np.pi*f*t)) for f in (main, partner)]
    return main, partner-main, coeff[1]/coeff[0]


def fit():
    training = [load(folder, rows[i]) for i in (1, 3)]
    pairs = []
    for k, center in enumerate(model["frequency_hz"][:4]):
        measurements = [measure(x, center) for x in training]
        main, split, ratio = map(np.asarray, zip(*measurements))
        if np.ptp(split) > .5 or min(abs(split)) < 1.3 or min(abs(ratio)) < .1:
            continue
        pairs.append(dict(index=k, main=float(main.mean()), split=float(split.mean()),
                          ratio=float(np.mean(abs(ratio))), phase=float(np.angle(ratio.sum()))))
    return pairs


def paired_sound(pairs, seconds):
    result = render(model, seconds)
    t = np.arange(len(result))/SR
    blend = np.clip((t-.055)/.1, 0, 1)
    for pair in pairs:
        k = pair["index"]
        phase = model["phase"][k]
        levels = np.interp(t, TIMES, model["amplitudes"][k])
        old = levels*np.cos(2*np.pi*model["frequency_hz"][k]*t+phase)
        # Remove existing sparse beat fluctuations before introducing a pair.
        smooth = signal.sosfiltfilt(signal.butter(2, 1, fs=200, output="sos"),
                                    np.log(levels[::240]+1e-9))
        envelope = np.exp(np.interp(t, t[::240], smooth))
        angle = 2*np.pi*pair["main"]*t+phase
        new = envelope*(np.cos(angle)+pair["ratio"]*np.cos(
            angle+2*np.pi*pair["split"]*t+pair["phase"]))
        body = slice(int(.15*SR), 2*SR)
        new *= rms(old[body])/rms(new[body])
        result += blend*(new-old)
    return result


def variation(x):
    t = np.arange(len(x))/SR
    z = signal.resample_poly(x*np.exp(-2j*np.pi*440*t), 1, 240)
    db = 20*np.log10(abs(signal.sosfiltfilt(signal.butter(3, 8, fs=200, output="sos"), z))+1e-10)
    return round(float(np.std(signal.detrend(db[30:400]))), 2)


if __name__ == "__main__":
    pairs = fit()
    print(pairs)
    (OUT/"pin18-pairs.json").write_text(json.dumps(pairs, indent=2))
    sections = [load(folder, rows[2])[:8*SR], render(model, 8), paired_sound(pairs, 8)]
    print("fundamental modulation dB", [variation(x) for x in sections])
    for x in sections:
        x *= .03/rms(x[4800:96000])
    gain = .85/max(np.max(abs(x)) for x in sections)
    for duration in (2, 8):
        parts = [x[:duration*SR].copy()*gain for x in sections]
        for x in parts:
            x[-4800:] *= np.linspace(1, 0, 4800)
        gap = np.zeros(SR//2)
        audio = np.concatenate([parts[0], gap, parts[1], gap, parts[2]])
        path = OUT/f"pin18-beat-{duration}s.wav"
        sf.write(path, audio, SR, subtype="PCM_24")
        check, rate = sf.read(path)
        assert rate == SR and len(check) == (3*duration+1)*SR and np.max(abs(check)) < .86
