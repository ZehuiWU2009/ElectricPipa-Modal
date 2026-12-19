# Created by Zehui Wu (吴泽荟) on 2026/12/18.

"""Transfer the approved pin 18 gesture to two other high positions."""
import json
import numpy as np
import soundfile as sf
from scipy.signal import find_peaks
from fit_s4_high_positions import SOURCE, OUT, SR, load, render, rms
from s4_pick_test import PRE, PICK_MODES, strike


def fit_contact(training):
    # Geometric mean rewards peaks shared between both attacks.
    spectra = []
    for x in training:
        y = x[:1440]*np.hanning(1440)
        spectra.append(abs(np.fft.rfft(y,8192))/rms(y))
    shared = np.prod(spectra, axis=0)**(1/len(spectra))
    frequencies = np.fft.rfftfreq(8192,1/SR)
    edges = [720,1100,1750,2450,3400,5600]
    peaks = find_peaks(shared)[0]
    modes = []
    for (fallback,gain,tau),lo,hi in zip(PICK_MODES,edges,edges[1:]):
        indices = peaks[(frequencies[peaks]>=lo)&(frequencies[peaks]<hi)]
        if not len(indices):
            modes.append([fallback,gain,tau])
            continue
        peak = indices[np.argmax(shared[indices])]
        modes.append([float(frequencies[peak]),gain,tau])
    return modes


def main():
    quick = []
    for pin,batch in [(18,44),(21,45),(24,46)]:
        if pin == 18:
            clip,rate = sf.read(OUT/'pin18-pick-quick.wav')
            assert rate == SR
            quick.append(clip)
            continue
        folder = SOURCE/f'ZOOM00{batch}/split'
        rows = {r['take']:r for r in json.loads((folder/'manifest.json').read_text())['files']
                if r['string']=='s4' and r['pin']==f'pin{pin}'}
        modes = fit_contact([load(folder,rows[i]) for i in (1,3)])
        params = json.loads((OUT/f'pin{pin}-model.json').read_text())
        (OUT/f'pin{pin}-pick.json').write_text(json.dumps(modes,indent=2))
        dry = np.pad(render(params,8),(PRE,0))
        wet = strike(dry,modes)
        end = PRE+4800
        assert np.isclose(rms(dry[:end]),rms(wet[:end]))
        assert np.array_equal(dry[end:],wet[end:])
        raw = sf.read(folder/rows[2]['file'])[0].mean(axis=1)
        start = len(raw)-len(load(folder,rows[2]))-PRE
        real = raw[start:start+len(dry)]
        real *= rms(dry[PRE+7200:PRE+96000])/rms(real[PRE+7200:PRE+96000])
        sections = (real,dry,wet)
        scale = .85/max(np.max(abs(x)) for x in sections)
        for name,n in [('quick',PRE+SR),('full',len(real))]:
            parts = []
            for x in sections:
                y = x[:n]*scale
                y[:96] *= np.linspace(0,1,96)
                y[-2400:] *= np.linspace(1,0,2400)
                if parts:
                    parts.append(np.zeros(SR//3))
                parts.append(y)
            path = OUT/f'pin{pin}-pick-{name}.wav'
            sf.write(path,np.concatenate(parts),SR,subtype='PCM_24')
            clip,rate = sf.read(path)
            assert rate==SR and len(clip)==3*n+2*(SR//3) and max(abs(clip))<.86
            if name=='quick':
                quick.append(clip)
        print(pin,len(real)/SR,[round(m[0]) for m in modes])
    gap = np.zeros(SR)
    sf.write(OUT/'s4-high-pick-quick.wav',np.concatenate([quick[0],gap,quick[1],gap,quick[2]]),
             SR,subtype='PCM_24')


if __name__ == '__main__':
    main()
