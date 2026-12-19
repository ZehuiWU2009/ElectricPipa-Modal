# Created by Zehui Wu (吴泽荟) on 2026/12/18.

"""Fit all measured positions and synthesize the full 32-stop neck."""
import json
import numpy as np
import soundfile as sf
from s4_complete import SOURCE, OUT, SR, TIMES, GRID, PRE, track, fit, load, rms, play, approved

DEST = OUT.parent/'all-strings-20261216'
OPEN = {1:220,2:164.813778,3:146.832384,4:110}


def groups(string):
    result = {}
    for path in sorted(SOURCE.glob('*/split/manifest.json')):
        for row in json.loads(path.read_text())['files']:
            if row['string']==f's{string}':
                result.setdefault(row['pin_n'],{})[row['take']] = (path.parent,row)
    assert sorted(result)==[0,5,7,9,12,15,18,21,24,27,30]
    return result


def train():
    room = sf.read(SOURCE/'ZOOM0044/split/pipa01_room.wav')[0].mean(axis=1)
    floor = np.median([np.nanmedian(track(room,f)) for f in (110,220,440,880,1760)])
    for string in OPEN:
        directory = DEST/f's{string}'
        directory.mkdir(parents=True,exist_ok=True)
        anchors = {}
        for n,rows in sorted(groups(string).items()):
            notes = [load(*rows[i]) for i in (1,3) if i in rows]
            anchors[n] = fit(notes,OPEN[string]*2**(n/12),rows[2][1]['pin'],floor,string)
            print(string,n,round(anchors[n]['model']['frequency_hz'][0],2),flush=True)
        (directory/'anchors.json').write_text(json.dumps(anchors,allow_nan=False))





def interpolate(anchors,n,target):
    lo = max(i for i in anchors if i<=n)
    hi = min((i for i in anchors if i>=n),default=lo)
    weight = (n-lo)/(hi-lo) if hi!=lo else 0.
    left,right = anchors[lo],anchors[hi]
    a,b = left['model'],right['model']

    def blend(x,y):
        return (1-weight)*np.asarray(x)+weight*np.asarray(y)

    ratios = [np.array(m['frequency_hz'])/m['frequency_hz'][0] for m in (a,b)]
    phase = np.array(a['phase'])
    phase += weight*np.angle(np.exp(1j*(np.array(b['phase'])-phase)))
    model = dict(frequency_hz=target*blend(*ratios),phase=phase,
                 amplitudes=blend(a['amplitudes'],b['amplitudes']),
                 noise_rms=blend(a['noise_rms'],b['noise_rms']))

    def envelope(anchor,key):
        if key in anchor['tracks']:
            return anchor['tracks'][key]
        return np.interp(GRID,TIMES,anchor['model']['amplitudes'][int(key)])

    keys = left['tracks'].keys() | right['tracks'].keys()
    tracks = {k:blend(envelope(left,k),envelope(right,k)) for k in sorted(keys)}
    return dict(model=model,tracks=tracks,pick=blend(left['pick'],right['pick']))


def write(path,parts):
    gap = np.zeros(SR//4)
    audio = np.concatenate([v for x in parts for v in (x,gap)])[:-len(gap)]
    assert np.isfinite(audio).all() and 0 < max(abs(audio)) < 1
    sf.write(path,audio,SR,subtype='PCM_24')
    assert sf.info(path).frames==len(audio)


def clip(x,seconds):
    y = x[:PRE+round(seconds*SR)].copy()
    y[-2400:] *= np.linspace(1,0,2400)
    return y


def export(string):
    directory = DEST/f's{string}'
    anchors = {int(k):v for k,v in json.loads((directory/'anchors.json').read_text()).items()}
    measured = groups(string)
    quick,scale,index = [],[],[]
    for n in range(32):
        name = 'open' if not n else f'xiang{n}' if n<=6 else f'pin{n-6:02}'
        target = OPEN[string]*2**(n/12)
        special = string==4 and n==24
        if special:
            before,y = approved()
        else:
            before,y = play(interpolate(anchors,n,target))
        assert np.isfinite(y).all() and rms(y[PRE:PRE+SR])>1e-7
        y *= min(.025/rms(y[PRE+7200:PRE+SR]),.85/np.max(abs(y)))
        write(directory/f'{name}-model.wav',[clip(y,8)])
        scale.append(clip(y,1))
        source = 'interpolated' if n<31 else 'extrapolated'
        if n in measured:
            source = 'measured'
            folder,row = measured[n][2]
            raw = sf.read(folder/row['file'])[0].mean(axis=1)
            start = len(raw)-len(load(folder,row))-PRE
            real = raw[start:start+len(y)]
            if not special:
                before,after = play(anchors[n])
            else:
                before,after = approved()
            parts = [x[:len(real)].copy() for x in (real,before,after)]
            for part in parts:
                part *= .025/rms(part[PRE+7200:PRE+SR])
                part[-9600:] *= np.linspace(1,0,9600)
            gain = .85/max(np.max(abs(x)) for x in parts)
            write(directory/f'{name}-compare.wav',[x*gain for x in parts])
            quick.append(clip(y,2))
        index.append(dict(name=name,step=n,source=source,target_hz=target,approved_pin18=special))
    write(directory/'all.wav',scale)
    write(directory/'measured.wav',quick)
    (directory/'positions.json').write_text(json.dumps(index,indent=2))
    print(string,len(scale),len(quick),flush=True)


if __name__=='__main__':
    train()
    for string in OPEN:
        export(string)
