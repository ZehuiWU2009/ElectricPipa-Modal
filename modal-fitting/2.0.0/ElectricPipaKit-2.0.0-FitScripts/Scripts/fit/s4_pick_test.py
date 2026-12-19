# Created by Zehui Wu (吴泽荟) on 2026/12/18.

"""Exaggerated pick-contact listening test, with equal early energy."""
import numpy as np
import soundfile as sf
from scipy import signal
from s4_contact import OUT, PRE, SR, rms


PICK_MODES = [(891,.6,.006),(1365,1,.004),(2203,.95,.0035),
              (2689,.8,.0028),(4547,.45,.0017)]


def strike(original, modes=PICK_MODES):
    t = np.arange(PRE+4800)/SR - PRE/SR
    # Audition hypothesis: a separate hard contact precedes release by 12 ms.
    u = np.maximum(t+.009, 0)
    hit = sum(a*np.cos(2*np.pi*f*u)*np.exp(-u/tau)
              for f,a,tau in modes)
    hit *= 1-np.exp(-u/.00012)
    noise = np.random.default_rng(18).standard_normal(len(t))
    scrape = signal.sosfilt(signal.butter(2,[1800,8500],fs=SR,btype='bandpass',
                                          output='sos'),noise)
    hit += .34*scrape*np.exp(-u/.006)*(1-np.exp(-u/.0003))
    dry = original[:len(t)]
    release = np.interp(t,[-.02,0,.003,.006,.012,.035,.1],[.2,.2,.14,1.1,1.1,1,1])
    wet = dry*release + hit*(.68*rms(dry[PRE:PRE+1440])/rms(hit[528:1008]))
    fade = np.clip((.1-t)/.04,0,1)
    # Match first 100 ms including the pre-contact, preserving later samples.
    fixed = (1-fade)*dry
    scaled = fade*wet
    gain = max(np.roots([scaled@scaled,2*(fixed@scaled),fixed@fixed-dry@dry]))
    result = original.copy()
    result[:len(t)] = fixed+gain*scaled
    return result


def main():
    audio,rate = sf.read(OUT/'pin18-contrast-8s.wav')
    n = PRE+8*SR
    assert rate == SR and len(audio)==3*n+SR
    real,old,prior = [audio[i*(n+SR//2):i*(n+SR//2)+n] for i in range(3)]
    new = strike(old)
    end = PRE+4800
    assert np.array_equal(old[end:],new[end:])
    for x in (old,prior,new):
        print('early RMS, difference RMS',rms(x[:end]),rms(x[:end]-old[:end]))
    for name,samples,speed in [('quick',PRE+SR,1),('slow',PRE+9600,4),('full',n,1)]:
        parts = []
        for x in (real,old,new):
            y = signal.resample_poly(x[:samples],speed,1)
            y[-2400:] *= np.linspace(1,0,2400)
            if parts:
                parts.append(np.zeros(SR//3))
            parts.append(y)
        out = np.concatenate(parts)
        out *= .85/max(abs(out))
        path = OUT/f'pin18-pick-{name}.wav'
        sf.write(path,out,SR,subtype='PCM_24')
        check,rate = sf.read(path)
        assert rate==SR and len(check)==3*samples*speed+2*(SR//3) and max(abs(check))<.86


if __name__ == '__main__':
    main()
