# Created by Zehui Wu (吴泽荟) on 2026/12/19.

import config as cfg  # centralized paths (env: ARP_REC_ROOT / ARP_KIT_CLEAN / ARP_WORK)
"""直接测原始录音本身的品质，区分「录音本身差」与「处理引入削波」。"""
import wave, numpy as np, json

SR = 48000
ROOT = cfg.REC_ROOT
ZOOMS = range(41, 47)
man = json.load(open(f"{cfg.ALL_NOTES}/manifest.json"))
idx = {(e['string'], e['pos']): e for e in man}

def rd(p):
    w = wave.open(p)
    a = np.frombuffer(w.readframes(w.getnframes()), dtype=np.uint8).reshape(-1, 3).astype(np.int64)
    w.close()
    v = a[:, 0] | (a[:, 1] << 8) | (a[:, 2] << 16)
    return (np.where(v & 0x800000, v - 0x1000000, v).astype(np.float64) / 8388608).reshape(-1, 2)

def locate(s, pos):
    for z in ZOOMS:
        p = f'{ROOT}/ZOOM00{z}/split/pipa01_{s}_{pos}_tan_medium_01.wav'
        try:
            with open(p, 'rb'):
                return p
        except OSError:
            continue
    return None

def db(x):
    return 20 * np.log10(max(x, 1e-12))

def onset(x, frac=0.20):
    h = int(SR * 0.0005)
    e = np.sqrt((x[:len(x)//h*h].reshape(-1, h)**2).mean(1))
    return int(np.where(e > e.max() * frac)[0][0]) * 0.0005

def dec40(x, on):
    seg = x[int(on*SR):]
    h = int(SR * 0.005)
    e = np.sqrt((seg[:len(seg)//h*h].reshape(-1, h)**2).mean(1))
    i = np.where(e < e.max() * 0.01)[0]
    return float(i[0]) * 0.005 if len(i) else None

def harmonics(x, on, f0):
    seg = x[int((on+0.4)*SR):int((on+0.8)*SR)]
    if len(seg) < 1024:
        seg = x[int(on*SR):int(on*SR)+int(0.4*SR)]
    if len(seg) < 1024:
        return 0, 0.0
    N = 1 << int(np.log2(len(seg)))
    sp = np.abs(np.fft.rfft(seg * np.hanning(len(seg)), n=N))
    fr = np.fft.rfftfreq(N, 1/SR)
    def pk(f, tol=0.035):
        m = (fr > f*(1-tol)) & (fr < f*(1+tol))
        return sp[m].max() if m.any() else 0.0
    p1 = pk(f0)
    if p1 <= 0:
        return 0, 0.0
    cnt = sum(1 for k in range(2, 13) if pk(f0*k) > p1*0.1)
    return cnt, float(p1/sp.max())

targets = [('s1','pin21'),('s2','pin21'),('s3','pin21'),('s4','pin21'),('s3','pin09'),
           ('s1','open'),('s1','pin12'),('s1','pin18'),('s3','open'),('s3','pin12'),('s4','open')]
print('音          时长   峰值dBFS  稳态RMS  起音峰/稳态  -40dB(s)  谐波数  基频/最大峰')
for s, pos in targets:
    p = locate(s, pos)
    if not p:
        print(s, pos, 'MISSING'); continue
    x = rd(p)[:, 0]
    on = onset(x)
    pk = np.abs(x).max()
    st = x[int((on+0.4)*SR):int((on+0.8)*SR)]
    r = float(np.sqrt((st**2).mean())) if len(st) else 0.0
    a0, a1 = int(on*SR), int(on*SR)+int(0.02*SR)
    apk = np.abs(x[a0:a1]).max() if len(x) > a1 else 0.0
    d = dec40(x, on)
    f0 = idx.get((s, pos), {}).get('f0', 0)
    hc, ratio = harmonics(x, on, f0) if f0 else (0, 0.0)
    print(f'{s} {pos:7s} {len(x)/SR:5.2f} {db(pk):8.1f} {db(r):8.1f} '
          f'{apk/max(r,1e-9):10.2f} {d if d else -1:8.2f} {hc:7d} {ratio:10.3f}')
