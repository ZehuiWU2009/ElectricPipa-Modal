# Created by Zehui Wu (吴泽荟) on 2026/12/18.

"""Fourth string anchors: fit modal dynamics and render matched comparisons."""
import json
import numpy as np
import soundfile as sf
from scipy import signal
from fit_s4_high_positions import SOURCE, OUT, SR, TIMES, analyze, load, render, rms
from s4_pick_test import PRE, strike
from s4_high_pick import fit_contact
from s4_dynamic_pairs import dynamic
from s4_contact import excitation

DEST = OUT/'complete'
GRID = np.r_[np.arange(.08,2.601,.02),np.arange(2.7,8.01,.1)]


def read(name):
    return json.loads((OUT/name).read_text())


def track(x, f):
    # Narrow-band quadrature detector, 50 envelope observations per second.
    carrier = np.exp(-2j*np.pi*f*np.arange(len(x))/SR)
    z = signal.resample_poly(2*x*carrier,1,480)
    z = signal.sosfiltfilt(signal.butter(3,17,fs=100,output='sos'),z)
    return np.interp(GRID,np.arange(len(z))/100,abs(z),right=np.nan)


def fit(notes, expected, name, floor, string=4):
    data = [analyze(x,expected,0) for x in notes]
    if string == 4 and name in ('pin21','pin24'):
        model = read(name+'-model.json')
    else:
        amps = np.stack([d[1] for d in data])
        levels = np.nansum(amps,axis=0)/np.maximum(1,np.isfinite(amps).sum(axis=0))
        model = dict(frequency_hz=np.mean([d[0] for d in data],axis=0).tolist(),
                     amplitudes=levels.tolist(),phase=data[0][2].tolist(),
                     noise_rms=np.mean([d[3] for d in data],axis=0).tolist())
    tracks = {}
    for k in np.argsort(-np.max(np.array(model['amplitudes'])[:,20:28],axis=1))[:6]:
        values = np.stack([track(x,d[0][k]) for x,d in zip(notes,data)])
        power = np.nansum(values**2,axis=0)/np.maximum(1,np.isfinite(values).sum(axis=0))
        tracks[str(k)] = np.round(np.sqrt(np.maximum(power-floor**2,0)),8).tolist()
    return dict(model=model,tracks=tracks,pick=fit_contact(notes))


def play(p):
    model = p['model']
    dry = np.pad(render(model,8),(PRE,0))
    before = strike(dry,p['pick'])
    t = np.arange(8*SR)/SR
    fade = .5-.5*np.cos(np.pi*np.clip((t-.1)/.065,0,1))
    y = before.copy()
    for key,values in p['tracks'].items():
        k = int(key)
        if model['frequency_hz'][k] >= SR/2-500:
            continue
        original = np.interp(t,TIMES,model['amplitudes'][k])
        new = np.interp(t,GRID,values)
        wave = np.cos(2*np.pi*model['frequency_hz'][k]*t+model['phase'][k])
        y[PRE:] += fade*(new-original)*wave
    return before,y


def approved():
    base = np.pad(dynamic(read('pin18-dynamic.json'),read('pin18-pairs.json')),(PRE,0))
    noise = excitation(read('pin18-contact.json'))
    t = (np.arange(len(noise))-PRE)/SR
    old = base.copy()
    old[:len(t)] += noise*(.5+.5*np.cos(np.pi*np.clip((t-.075)/.04,0,1)))
    window = slice(PRE,PRE+480)
    match = rms(base[window])/rms(old[window])
    old[:len(t)] *= 1+(match-1)*(.5+.5*np.cos(np.pi*np.clip((t-.008)/.008,0,1)))
    return old,strike(old)


def save(name,parts):
    joined = np.concatenate([piece for x in parts for piece in (x,np.zeros(SR//3))])[:-SR//3]
    path = DEST/(name+'.wav')
    sf.write(path,joined,SR,subtype='PCM_24')
    check,rate = sf.read(path)
    assert rate==SR and len(check)==len(joined) and np.max(abs(check))<.96


if __name__=='__main__':
    DEST.mkdir(exist_ok=True)
    groups = {}
    for manifest in sorted(SOURCE.glob('*/split/manifest.json')):
        for row in json.loads(manifest.read_text())['files']:
            if row['string']=='s4':
                groups.setdefault(row['pin_n'],{})[row['take']] = (manifest.parent,row)
    assert len(groups)==11
    room = sf.read(SOURCE/'ZOOM0044/split/pipa01_room.wav')[0].mean(axis=1)
    floor = np.median([np.nanmedian(track(room,f)) for f in (110,220,440,880,1760)])
    demos,high,bank = [],[],{}
    for n,rows in sorted(groups.items()):
        folder,row = rows[2]
        name = row['pin']
        if n==24:
            before,y = approved()
        else:
            notes = [load(*rows[i]) for i in (1,3) if i in rows]
            bank[name] = fit(notes,110*2**(n/12),name,floor)
            before,y = play(bank[name])
        raw = sf.read(folder/row['file'])[0].mean(axis=1)
        start = len(raw)-len(load(folder,row))-PRE
        real = raw[start:start+len(y)]
        parts = [x[:len(real)].copy() for x in (real,before,y)]
        for x in parts:
            x *= .025/rms(x[PRE+7200:PRE+SR])
            x[-9600:] *= np.linspace(1,0,9600)
        scale = .85/max(max(abs(x)) for x in parts)
        parts = [x*scale for x in parts]
        save(name,parts)
        short = [x[:PRE+2*SR].copy() for x in parts]
        for x in short:
            x[-2400:] *= np.linspace(1,0,2400)
        demos.append(short[-1])
        if n>=24:
            high.extend(short)
        print(name,round(len(real)/SR,2),flush=True)
    (DEST/'anchors.json').write_text(json.dumps(dict(grid=GRID.tolist(),anchors=bank,
        pin18='s4_complete.approved'),allow_nan=False))
    save('s4-all',demos)
    save('s4-high',high)
