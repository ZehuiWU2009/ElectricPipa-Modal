# Created by Zehui Wu (吴泽荟) on 2026/12/19.

import config as cfg  # centralized paths (env: ARP_REC_ROOT / ARP_KIT_CLEAN / ARP_WORK)
"""按 4.4 节锚点准入门槛遍历全部 44 个实测音。

门槛（三项全过才算健康锚点）：
  稳态/底噪 > 20×
  稳态窗 f0 峰能量占比 > 0.5
  −40dB 衰减 > 1.0s
"""
import wave, numpy as np, json

SR = 48000
ROOT = cfg.REC_ROOT
ZOOMS = ['ZOOM0041', 'ZOOM0042', 'ZOOM0043', 'ZOOM0044', 'ZOOM0045', 'ZOOM0046']
POS_FRET = {"open": 0, "xiang5": 5, "pin01": 7, "pin03": 9, "pin06": 12,
            "pin09": 15, "pin12": 18, "pin15": 21, "pin18": 24, "pin21": 27, "pin24": 31}

def rd(p):
    w = wave.open(p, 'rb')
    a = np.frombuffer(w.readframes(w.getnframes()), dtype=np.uint8).reshape(-1, 3).astype(np.int64)
    w.close()
    v = a[:, 0] | (a[:, 1] << 8) | (a[:, 2] << 16)
    return (np.where(v & 0x800000, v - 0x1000000, v).astype(np.float64) / 8388608).reshape(-1, 2)

def rms(x): return float(np.sqrt((np.asarray(x) ** 2).mean()))

def on20(x):
    h = int(SR * 0.0005)
    e = np.sqrt((x[:len(x)//h*h].reshape(-1, h) ** 2).mean(1))
    return int(np.where(e > e.max() * 0.20)[0][0]) * 0.0005

def dec40(x, on):
    seg = x[int(on*SR):]
    h = int(SR * 0.005)
    e = np.sqrt((seg[:len(seg)//h*h].reshape(-1, h) ** 2).mean(1))
    i = np.where(e < e.max() * 0.01)[0]
    return float(i[0]) * 0.005 if len(i) else float(len(e) * 0.005)

man = json.load(open(f"{cfg.ALL_NOTES}/manifest.json"))
rows = []
for e in man:
    s, pos = e['string'], e['pos']
    g = [f'{ROOT}/{z}/split/pipa01_{s}_{pos}_tan_medium_01.wav' for z in ZOOMS]
    g = [p for p in g if __import__('os').path.exists(p)]
    if not g: continue
    x = rd(g[0])[:, 0]
    on = on20(x)
    st = x[int((on+0.4)*SR):int((on+0.8)*SR)]
    tail = x[-int(0.5*SR):]
    snr = rms(st) / max(rms(tail), 1e-12)
    f0 = e['f0']
    N = 1 << 17
    sp = np.abs(np.fft.rfft(st * np.hanning(len(st)), n=N))
    fr = np.fft.rfftfreq(N, 1/SR)
    harm = np.zeros_like(sp)
    for k in range(1, 9):
        m = (fr > k*f0*0.97) & (fr < k*f0*1.03)
        harm[m] = sp[m]
    frac = float((harm**2).sum() / max((sp**2).sum(), 1e-12))
    d = dec40(x, on)
    ok_snr = snr > 20
    ok_frac = frac > 0.5
    ok_dec = d > 1.0
    ok = ok_snr and ok_frac and ok_dec
    rows.append(dict(string=s, pos=pos, fret=POS_FRET[pos], f0=f0, snr=snr, frac=frac,
                     dec=d, ok=ok, fail=[] if ok else [n for n, v in
                     [('稳态/底噪', ok_snr), ('f0占比', ok_frac), ('衰减', ok_dec)] if not v]))

print(f'{"音":10s} {"fret":>4s} {"稳态/底噪":>9s} {"f0占比":>7s} {"-40dB":>6s}  判定  未过项')
print('-' * 72)
bad = []
for r in sorted(rows, key=lambda r: (r['string'], r['fret'])):
    flag = 'OK' if r['ok'] else 'FAIL'
    print(f"{r['string']} {r['pos']:7s} {r['fret']:4d} {r['snr']:9.1f} {r['frac']:7.3f} {r['dec']:6.2f}  {flag:4s}  {','.join(r['fail'])}")
    if not r['ok']: bad.append(r)

print('-' * 72)
print(f'总数 {len(rows)}  健康 {sum(r["ok"] for r in rows)}  不达标 {len(bad)}')
print('不达标清单:', ', '.join(f"{r['string']} {r['pos']}({"/".join(r['fail'])})" for r in bad))
json.dump(rows, open(f"{cfg.DATA}/audit_all44.json", 'w'), indent=2, ensure_ascii=False)
