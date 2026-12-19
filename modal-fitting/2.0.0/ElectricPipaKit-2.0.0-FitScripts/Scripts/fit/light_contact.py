# Created by Zehui Wu (吴泽荟) on 2026/12/18.

"""Fit a single low-level contact envelope per anchor; keep the sustained modes."""
import json
import numpy as np
import soundfile as sf
from all_positions import DEST, OPEN, groups, interpolate, play, approved, load, rms, clip, SR, PRE
from fit_s4_high_positions import render
from s4_complete import dynamic, read

OUT = DEST/'light-contact'
MS = SR//1000
KNOTS = np.array([-16,-12,-9,-6,-4,-2,-1,0,1,2,3,5,8,12,18,25,35,50,70])
END = PRE+100*MS


def recording(entry):
    folder,row = entry
    raw = sf.read(folder/row['file'])[0].mean(axis=1)
    start = len(raw)-len(load(folder,row))-PRE
    return raw[start:start+PRE+8*SR]


def profile(x):
    ref = rms(x[PRE:PRE+30*MS])
    return np.array([rms(x[PRE+(k-1)*MS:PRE+(k+1)*MS])/ref for k in KNOTS])


def fit_contact(rows):
    profiles = [profile(recording(rows[i])) for i in (1,3) if i in rows]
    levels = np.exp(np.mean(np.log(np.maximum(profiles,1e-6)),axis=0))
    # Reject isolated pre-note movement and avoid reproducing the room floor.
    levels[KNOTS<0] = np.minimum(levels[KNOTS<0],.09)
    levels[0] = 0
    return levels


def voices(p,levels,special):
    if special:
        _,old = approved()
        attack = dynamic(read('pin18-dynamic.json'),read('pin18-pairs.json'))[:END-PRE]
    else:
        _,old = play(p)
        attack = render(p['model'],8)[:END-PRE]
    dry = old.copy()
    dry[:END] = np.pad(attack,(PRE,0))
    t = (np.arange(END)-PRE)/MS
    # A quiet, continuous modal precursor, without a separate scrape generator.
    carrier = sum(a*np.sin(2*np.pi*f*t/1000) for f,a,_ in p['pick'])
    carrier /= rms(carrier[:PRE])
    env = np.interp(t,KNOTS,levels)
    precursor = carrier*env*rms(attack[:30*MS])*np.clip(1-t/3,0,1)
    ratio = levels/np.maximum(profile(dry),1e-6)
    gain = np.interp(t,np.r_[KNOTS,100],np.r_[np.clip(ratio,.25,1.35),1])
    new = dry.copy()
    new[:END] = dry[:END]*gain+precursor
    assert np.array_equal(new[END:],old[END:])
    return old,dry,new


def level(x):
    return 20*np.log10(max(rms(x[PRE-9*MS:PRE]),1e-10)/rms(x[PRE:PRE+30*MS]))


def save(path,parts):
    gap = np.zeros(SR//3)
    audio = np.concatenate([v for x in parts for v in (x,gap)])[:-len(gap)]
    assert np.isfinite(audio).all() and np.max(abs(audio))<.96
    sf.write(path,audio,SR,subtype='PCM_24')
    assert sf.info(path).frames==len(audio)


def export(s):
    out = OUT/f's{s}'
    out.mkdir(parents=True,exist_ok=True)
    anchors = {int(k):v for k,v in json.loads((DEST/f's{s}/anchors.json').read_text()).items()}
    rows = groups(s)
    curves = {k:fit_contact(v) for k,v in rows.items()}
    (out/'contact.json').write_text(json.dumps(dict(ms=KNOTS.tolist(),levels={k:v.tolist() for k,v in curves.items()})))
    scale,comparisons,report = [],[],[]
    for n in range(32):
        p = interpolate(anchors,n,OPEN[s]*2**(n/12))
        curve = np.array([np.interp(n,sorted(curves),[curves[k][i] for k in sorted(curves)]) for i in range(len(KNOTS))])
        special = s==4 and n==24
        y = voices(p,curve,special)[2]
        y *= min(.025/rms(y[PRE+7200:PRE+SR]),.85/np.max(abs(y)))
        save(out/f'step-{n:02}.wav',[clip(y,8)])
        scale.append(clip(y,1))
        if n not in rows:
            continue
        real = recording(rows[n][2])
        old,dry,new = voices(anchors[n],curve,special)
        report.append([n,*[round(float(level(x)),2) for x in (real,old,new)]])
        parts = [x[:len(real)].copy() for x in (real,old,dry,new)]
        for x in parts:
            x *= .025/rms(x[PRE+7200:PRE+SR])
            x[-9600:] *= np.linspace(1,0,9600)
        gain = .85/max(np.max(abs(x)) for x in parts)
        parts = [x*gain for x in parts]
        comparisons.extend([parts[0],parts[3]])
        if n=={1:0,2:12,3:5,4:24}[s]:
            save(out/'test.wav',[clip(x,1.5) for x in parts])
    save(out/'scale.wav',scale)
    save(out/'real-new.wav',comparisons)
    (out/'levels.json').write_text(json.dumps(report))
    print(s,np.median(report,axis=0),flush=True)


if __name__=='__main__':
    import sys
    export(int(sys.argv[1]))
