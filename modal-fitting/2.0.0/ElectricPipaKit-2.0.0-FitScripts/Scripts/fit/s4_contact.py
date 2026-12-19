# Created by Zehui Wu (吴泽荟) on 2026/12/18.

"""Pin 18: transient resonators and time-varying filtered excitation."""
import json
import numpy as np
import soundfile as sf
from scipy import signal
from s4_beating import folder, rows, load, OUT, SR, rms
from s4_dynamic_pairs import dynamic

PRE = 960
KNOTS = np.array([-20,-14,-10,-7,-4,-2,0,1,2,3,4,5,7,9,12,16,21,28,36,45,58,75,95,115])
EDGES = [140, 340, 580, 760, 1010, 1190, 1500, 1920, 2450, 3200,
         4100, 5200, 6800, 8800, 11500, 15500, 19000]


def aligned(i):
    raw = sf.read(folder/rows[i]["file"])[0].mean(axis=1)
    start = len(raw)-len(load(folder, rows[i]))
    return raw[start-PRE:start+8*SR]


def band(x, lo, hi):
    return signal.sosfilt(signal.butter(2, [lo,hi], fs=SR, btype="bandpass", output="sos"), x)


def profile(x):
    values = []
    for lo,hi in zip(EDGES,EDGES[1:]):
        y = band(x,lo,hi)
        radius = round(SR*min(.003, max(.00065,1.2/lo)))
        values.append([rms(y[max(0,PRE+48*k-radius):PRE+48*k+radius]) for k in KNOTS])
    return np.array(values)


def fit(base):
    takes = [aligned(i)[:7000] for i in (1,3)]
    # Fit the spectral envelope of the contact above the tonal component.
    tonal = profile(base[:7000])
    measured = np.mean([profile(x)**2 for x in takes], axis=0)
    excess = np.sqrt(np.maximum(measured-tonal**2,0))
    excess[:,0] = 0
    return dict(knots_ms=KNOTS.tolist(), edges_hz=EDGES, rms=excess.tolist())


def excitation(params):
    rng = np.random.default_rng(1816)
    t = (np.arange(6500)-PRE)/48
    result = np.zeros(len(t))
    for lo,hi,levels in zip(EDGES,EDGES[1:],params["rms"]):
        # A short impulse excites ringing bands, then stochastic friction.
        impulse = np.zeros(len(t))
        impulse[PRE+round(.0015*SR)] = 1
        hit = band(impulse,lo,hi)
        hit /= np.max(abs(hit))
        grain = band(rng.normal(size=len(t)),lo,hi)
        grain /= rms(grain)
        result += np.interp(t,KNOTS,levels)*(grain+.85*hit)
    return result


def main():
    pairs = json.loads((OUT/"pin18-pairs.json").read_text())
    modes = json.loads((OUT/"pin18-dynamic.json").read_text())
    base = np.pad(dynamic(modes,pairs),(PRE,0))
    params = fit(base)
    (OUT/"pin18-contact.json").write_text(json.dumps(params,indent=2))
    sound = excitation(params)
    t = (np.arange(len(sound))-PRE)/48
    sections = [aligned(2),base]
    for start,end in [(7,16),(75,115)]:
        y = base.copy()
        fade = .5+.5*np.cos(np.pi*np.clip((t-start)/(end-start),0,1))
        y[:len(t)] += sound*fade
        # Compare timbre at matched attack energy, with a smooth return.
        window = slice(PRE, PRE+480)
        match = rms(base[window])/rms(y[window])
        y[:len(t)] *= 1+(match-1)*(.5+.5*np.cos(np.pi*np.clip((t-8)/8,0,1)))
        sections.append(y)
    for x in sections:
        x *= .03/rms(x[PRE+7200:PRE+96000])
    gain = .85/max(np.max(abs(x)) for x in sections)
    for duration in (1,8):
        parts = []
        for x in sections:
            if parts:
                parts.append(np.zeros(SR//2))
            part = x[:PRE+duration*SR].copy()*gain
            part[:96] *= np.linspace(0,1,96)
            part[-4800:] *= np.linspace(1,0,4800)
            parts.append(part)
        path = OUT/f"pin18-contact-{duration}s.wav"
        sf.write(path,np.concatenate(parts),SR,subtype="PCM_24")
        check,rate = sf.read(path)
        assert rate==SR and np.max(abs(check))<.86 and len(check)==4*(PRE+duration*SR)+3*SR//2
    for x in sections:
        high = band(x,3500,15000)
        print([round(20*np.log10(rms(high[PRE+48*a:PRE+48*b])+1e-10),1)
               for a,b in [(-10,0),(0,10),(15,45),(45,90)]])
    assert np.allclose(sections[1][PRE+6000:],sections[3][PRE+6000:],atol=1e-5)


if __name__ == "__main__":
    main()
