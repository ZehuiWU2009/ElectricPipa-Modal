# Created by Zehui Wu (吴泽荟) on 2026/12/18.

"""Bake only oscillator parameters. WAV references are used solely for validation."""
from all_positions import DEST, OPEN, interpolate, TIMES, GRID, SR
from s4_complete import read
from clean_attack import variants
from scipy import signal
from pathlib import Path
import numpy as np
import json

root = Path(__file__).resolve().parents[3]/'Distribution/ElectricPipaKit-2.0.0'
refs = Path('/tmp/pipa2refs')
refs.mkdir(exist_ok=True)
import soundfile as sf


def special_modes(m):
    t = np.arange(8*SR)/SR
    p = read('pin18-dynamic.json')
    phase = m['phase'][0]
    f = m['frequency_hz'][0]
    a,b = p['frequencies']
    u,v = p['rates']
    z = np.exp((2j*np.pi*a-u)*.08)+p['ratio']*np.exp((2j*np.pi*b-v)*.08+1j*p['phase'])
    phi = phase+2*np.pi*f*.08-np.angle(z)
    fade = .5-.5*np.cos(np.pi*np.clip((t-.04)/.08,0,1)*np.clip((2.6-t)/.6,0,1))
    yield 0,fade,[(a,phi,p['level']*fade*np.exp(-u*t)),(b,phi+p['phase'],p['level']*p['ratio']*fade*np.exp(-v*t))]
    for pair in read('pin18-pairs.json'):
        k = pair['index']
        if not k:
            continue
        levels = np.interp(t,TIMES,m['amplitudes'][k])
        smooth = signal.sosfiltfilt(signal.butter(2,1,fs=200,output='sos'),np.log(levels[::240]+1e-9))
        env = np.exp(np.interp(t,t[::240],smooth))
        a = pair['main']
        b = a+pair['split']
        phi = m['phase'][k]
        psi = phi+pair['phase']
        old = levels*np.cos(2*np.pi*m['frequency_hz'][k]*t+phi)
        new = env*(np.cos(2*np.pi*a*t+phi)+pair['ratio']*np.cos(2*np.pi*b*t+psi))
        body = slice(7200,96000)
        fade = np.clip((t-.055)/.1,0,1)
        env *= fade*np.linalg.norm(old[body])/np.linalg.norm(new[body])
        yield k,fade,[(a,phi,env),(b,psi,env*pair['ratio'])]


def export(s,n,p):
    special = s==4 and n==24
    m = read('pin18-model.json') if special else p['model']
    modes = []
    def add(f,phase,frames,levels):
        if f<23500:
            modes.append(dict(hz=f,phase=phase,frames=frames.tolist(),levels=levels.tolist()))
    changes = {}
    if special:
        grid = np.arange(0,8*SR,48)
        for k,fade,extras in special_modes(m):
            changes[k] = fade
            for f,phi,amp in extras:
                add(f,phi,grid,amp[grid])
    for k,f in enumerate(m['frequency_hz']):
        times = TIMES
        if k in changes:
            times = grid/SR
        elif not special and str(k) in p['tracks']:
            times = np.unique(np.round(np.r_[TIMES,GRID,np.arange(.1,.166,.0005)],6))
        frames = np.rint(times*SR).astype(int)
        amp = np.interp(times,TIMES,m['amplitudes'][k])
        if k in changes:
            amp *= 1-changes[k][grid]
        elif not special and str(k) in p['tracks']:
            fade = .5-.5*np.cos(np.pi*np.clip((times-.1)/.065,0,1))
            amp += fade*(np.interp(times,GRID,p['tracks'][str(k)])-amp)
        add(f,m['phase'][k],frames,amp)
    base, clean = variants(p,special)
    gain = min(.025/np.sqrt(np.mean(clean[960+7200:960+SR]**2)),
               .85/max(np.max(abs(base)),np.max(abs(clean))))
    return dict(gain=gain,modes=modes)


bank = []
for s,hz in OPEN.items():
    anchors = {int(k):v for k,v in json.loads((DEST/f's{s}/anchors.json').read_text()).items()}
    for n in range(32):
        bank.append(export(s,n,interpolate(anchors,n,hz*2**(n/12))))
        ref,sr = sf.read(DEST/f'clean-attack/s{s}/clean-{n:02}.wav',dtype='float32')
        assert sr==SR
        ref[960:].tofile(refs/f'{s}-{n}.f32')
(root/'Sources/ElectricPipaKit/Resources/clean.json').write_text(json.dumps(bank,separators=(',',':'),allow_nan=False))
