# Created by Zehui Wu (吴泽荟) on 2026/12/18.

"""Compare pre-pick synthesis and a modal-only attack at matched sustain levels."""
import json
from pathlib import Path
import numpy as np
import soundfile as sf
from all_positions import DEST, OPEN, groups, interpolate, clip, SR, PRE, rms, play
from s4_complete import dynamic, read
from fit_s4_high_positions import render
from light_contact import recording, save, voices

OUTPUT = DEST/'clean-attack'


def variants(p, special):
    if special:
        base = np.pad(dynamic(read('pin18-dynamic.json'),read('pin18-pairs.json')),(PRE,0))
        model = read('pin18-model.json')
    else:
        model = p['model']
        _,base = play(p)
        base[:PRE] = 0
        base[PRE:PRE+4800] = render(model,.1)
    # Isolate exactly the seeded noise used by the original renderer.
    noise = render(dict(model,frequency_hz=[]),.09)
    clean = base.copy()
    clean[PRE:PRE+len(noise)] -= noise
    # Smooth the initial modal ramp to avoid an abrupt edge.
    clean[PRE:PRE+192] *= np.sin(np.linspace(0,np.pi/2,192))**2
    assert np.array_equal(clean[PRE+4320:],base[PRE+4320:])
    return base,clean


def export(s):
    out = OUTPUT/f's{s}'
    out.mkdir(parents=True,exist_ok=True)
    anchors = {int(k):v for k,v in json.loads((DEST/f's{s}/anchors.json').read_text()).items()}
    curves = json.loads((DEST/f'light-contact/s{s}/contact.json').read_text())['levels']
    measured = groups(s)
    comparisons, scale, fallback, stats = [],[],[],[]
    for n in range(32):
        special = s==4 and n==24
        base,clean = variants(interpolate(anchors,n,OPEN[s]*2**(n/12)),special)
        gain = min(.025/rms(clean[PRE+7200:PRE+SR]),.85/max(np.max(abs(x)) for x in (base,clean)))
        for name,x,seq in [('clean',clean,scale),('pre-pick',base,fallback)]:
            save(out/f'{name}-{n:02}.wav',[clip(x*gain,8)])
            seq.append(clip(x*gain,1))
        if n not in measured:
            continue
        real = recording(measured[n][2])
        base,clean = variants(anchors[n],special)
        _,_,previous = voices(anchors[n],np.array(curves[str(n)]),special)
        assert np.allclose(previous[PRE+5520:],clean[PRE+5520:],atol=1e-10)
        stats.append(20*np.log10(rms((base-clean)[PRE+192:PRE+4320])/rms(base[PRE+192:PRE+4320])))
        parts = [x[:len(real)].copy() for x in (real,previous,base,clean)]
        for x in parts:
            x *= .025/rms(x[PRE+7200:PRE+SR])
            x[-9600:] *= np.linspace(1,0,9600)
        gain = .85/max(np.max(abs(x)) for x in parts)
        parts = [x*gain for x in parts]
        comparisons.extend([parts[0],parts[-1]])
        if n=={1:0,2:12,3:5,4:24}[s]:
            save(out/'test.wav',[clip(x,1.5) for x in parts])
    save(out/'real-clean.wav',comparisons)
    save(out/'scale.wav',scale)
    save(out/'pre-pick.wav',fallback)
    print(s,len(stats),round(float(np.median(stats)),2))


if __name__=='__main__':
    import sys
    export(int(sys.argv[1]))
