# Created by Zehui Wu (吴泽荟) on 2026/12/18.

"""Pin 18: estimate separate damping and phase for the two fundamental modes."""
import json
import numpy as np
import soundfile as sf
from scipy import signal, optimize
from s4_beating import OUT, SR, TIMES, folder, rows, load, model, paired_sound, variation, rms

CENTER = 440.0


def estimate(x):
    time = np.arange(len(x))/SR
    z = signal.resample_poly(2*x*np.exp(-2j*np.pi*CENTER*time), 1, 240)
    z = signal.sosfiltfilt(signal.butter(3, 8, fs=200, output="sos"), z)[20:400]
    t = np.arange(20, 400)/200
    weights = 1/np.maximum(abs(z), .045*max(abs(z)))

    def solve(params):
        basis = np.exp(t[:, None]*(2j*np.pi*params[:2]-params[2:]))
        c = np.linalg.lstsq(weights[:, None]*basis, weights*z, rcond=None)[0]
        return basis@c, c

    def error(params):
        return ((solve(params)[0]-z)*weights).view(float)

    fit = optimize.least_squares(error, [-.3, 1.3, 2.2, 1.6],
                                 bounds=([-1,.5,.3,.3], [.4,2.4,6,6]))
    _, c = solve(fit.x)
    return fit.x, c[1]/c[0], abs(c[0])


def parameters():
    estimates = [estimate(load(folder, rows[i])) for i in (1, 3)]
    modes, ratios, levels = zip(*estimates)
    f1, f2, rate1, rate2 = np.mean(modes, axis=0)
    return dict(frequencies=[CENTER+f1, CENTER+f2], rates=[rate1, rate2],
                ratio=float(np.mean(np.abs(ratios))), phase=float(np.angle(sum(ratios))),
                level=float(np.mean(levels)))


def dynamic(p, pairs):
    y = paired_sound([a for a in pairs if a["index"] != 0], 8)
    t = np.arange(len(y))/SR
    old_phase = model["phase"][0]+2*np.pi*model["frequency_hz"][0]*t
    old = np.interp(t, TIMES, model["amplitudes"][0])*np.cos(old_phase)
    carrier = sum(level*np.exp((-rate+2j*np.pi*f)*t)
                  for f, rate, level in zip(p["frequencies"], p["rates"],
                                            [1, p["ratio"]*np.exp(1j*p["phase"])]))
    pivot = round(.08*SR)
    phase = old_phase[pivot]-np.angle(carrier[pivot])
    new = p["level"]*(carrier*np.exp(1j*phase)).real
    # Preserve the measured attack and return to the original late resonance.
    fade = np.clip((t-.04)/.08, 0, 1)*np.clip((2.6-t)/.6, 0, 1)
    return y + (.5-.5*np.cos(np.pi*fade))*(new-old)


def main():
    pairs = json.loads((OUT/"pin18-pairs.json").read_text())
    p = parameters()
    print(p)
    (OUT/"pin18-dynamic.json").write_text(json.dumps(p, indent=2))
    sections = [load(folder, rows[2])[:8*SR], paired_sound(pairs,8), dynamic(p,pairs)]
    for x in sections:
        x *= .03/rms(x[4800:96000])
        print(variation(x), np.round([20*np.log10(rms(x[i:i+4800])) for i in range(4800,96000,4800)],1))
    gain = .85/max(np.max(abs(x)) for x in sections)
    for duration in (2, 8):
        parts = [x[:duration*SR].copy()*gain for x in sections]
        for x in parts:
            x[-4800:] *= np.linspace(1,0,4800)
        gap = np.zeros(SR//2)
        audio = np.concatenate([parts[0],gap,parts[1],gap,parts[2]])
        path = OUT/f"pin18-dynamic-{duration}s.wav"
        sf.write(path,audio,SR,subtype="PCM_24")
        check, rate = sf.read(path)
        assert rate == SR and len(check)==(3*duration+1)*SR and np.max(abs(check))<.86


if __name__ == "__main__":
    main()
