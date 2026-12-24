# Created by Zehui Wu (吴泽荟) on 2026/12/19.

import config as cfg  # centralized paths (env: ARP_REC_ROOT / ARP_KIT_CLEAN / ARP_WORK)
"""用相邻健康音的残差补 5 个坏音位，输出干净对照。

坏音位 -> 供体（相邻且 f0 纯、稳态强的健康音）：
  s1 pin21(fret27) <- s1 pin18(fret24)   snr47.4 frac0.995 dec1.15
  s2 pin21(fret27) <- s2 pin24(fret31)   snr26.6 frac0.994 dec0.90
  s3 pin21(fret27) <- s3 pin18(fret24)   snr26.3 frac0.979 dec0.94
  s4 pin21(fret27) <- s4 pin18(fret24)   snr30.6 frac0.994 dec1.80
  s3 pin09(fret15) <- s3 pin06(fret12)   snr37.8 frac0.999 dec1.96

链路：供体录音提 3s 分段残差 -> 按 target标称f0/供体实测f0 重采样对齐
      -> 叠到目标音 V2.0 -> 稳态归一 0.025 -> 输出「目标录音 / 补后」
"""
import wave, os, glob, json
import numpy as np

SR = 48000
REC_ROOT = cfg.REC_ROOT
V20_DIR = cfg.V20_ALL
OUT = cfg.CLEAN_SUB + '/'
os.makedirs(OUT, exist_ok=True)
clean = json.load(open(cfg.KIT_CLEAN))
POS_FRET = {"open": 0, "xiang5": 5, "pin01": 7, "pin03": 9, "pin06": 12,
            "pin09": 15, "pin12": 18, "pin15": 21, "pin18": 24, "pin21": 27, "pin24": 31}
BATCH_ZOOMS = ['ZOOM0041', 'ZOOM0042', 'ZOOM0043', 'ZOOM0044', 'ZOOM0045', 'ZOOM0046']
SUB = {('s1','pin21'):('s1','pin18'), ('s2','pin21'):('s2','pin24'),
       ('s3','pin21'):('s3','pin18'), ('s4','pin21'):('s4','pin18'),
       ('s3','pin09'):('s3','pin06')}
K = 1.5
N = int(3 * SR)

def rd(p, ch=1):
    w = wave.open(p, 'rb')
    a = np.frombuffer(w.readframes(w.getnframes()), dtype=np.uint8).reshape(-1, 3).astype(np.int64)
    w.close()
    v = a[:, 0] | (a[:, 1] << 8) | (a[:, 2] << 16)
    return (np.where(v & 0x800000, v - 0x1000000, v).astype(np.float64) / 8388608.0).reshape(-1, ch)

def wr(st, sr, p):
    x = np.clip(np.asarray(st).reshape(-1), -1, 1)
    q = (x * 8388607).astype(np.int64) & 0xFFFFFF
    b = np.empty(q.size * 3, dtype=np.uint8)
    b[0::3] = (q & 0xFF).astype(np.uint8)
    b[1::3] = ((q >> 8) & 0xFF).astype(np.uint8)
    b[2::3] = ((q >> 16) & 0xFF).astype(np.uint8)
    w = wave.open(p, 'wb'); w.setnchannels(2); w.setsampwidth(3); w.setframerate(sr)
    w.writeframes(b.tobytes()); w.close()

def rms(x): return float(np.sqrt((np.asarray(x) ** 2).mean()))
def align(x): return x * 0.025 / rms(x[int(0.4 * SR):int(0.8 * SR)])
def onset20(x):
    hop = int(SR * 0.0005)
    e = np.sqrt((x[:len(x)//hop*hop].reshape(-1, hop) ** 2).mean(axis=1))
    return float(np.where(e > e.max() * 0.20)[0][0] * 0.0005) if True else 0.0

def detect_f0(x, hint):
    seg = x[int(0.3 * SR):int(1.0 * SR)]; seg = seg - seg.mean()
    Nf = 1 << int(np.log2(len(seg)))
    sp = np.abs(np.fft.rfft(seg * np.hanning(len(seg)), n=Nf))
    ac = np.fft.irfft(np.abs(sp) ** 2)
    lag = ac[1:len(ac)//2]; f = SR / np.arange(1, len(lag) + 1)
    m = (f >= hint * 0.85) & (f <= hint * 1.15)
    return float(f[m][np.argmax(lag[m])])

def harmonic_freqs(seg, sr, f0, K2=26):
    Nf = 1 << 18
    sp = np.abs(np.fft.rfft(seg * np.hanning(len(seg)), n=Nf))
    fr = np.fft.rfftfreq(Nf, 1/sr)
    out = []
    for k in range(1, K2+1):
        fc = k * f0
        if fc > sr/2 - 200: break
        band = (fr > fc*0.97) & (fr < fc*1.03)
        out.append(float(fr[band][np.argmax(sp[band])]) if band.any() else fc)
    return np.array(out)

def varying_residual(seg, sr, f0, win_s=0.05, hop_s=0.025):
    freqs = harmonic_freqs(seg[int(0.15*sr):int(0.6*sr)], sr, f0)
    n = len(seg); reb = np.zeros(n); wgt = np.zeros(n)
    win = int(win_s*sr); hop = int(hop_s*sr); wnd = np.hanning(win)
    tt = np.arange(win)/sr
    M = np.empty((win, 2*len(freqs)))
    for i, f in enumerate(freqs):
        M[:, 2*i] = np.cos(2*np.pi*f*tt); M[:, 2*i+1] = np.sin(2*np.pi*f*tt)
    for s in range(0, n-win+1, hop):
        c, *_ = np.linalg.lstsq(M, seg[s:s+win], rcond=None)
        reb[s:s+win] += (M @ c) * wnd; wgt[s:s+win] += wnd
    wgt[wgt < 1e-6] = 1
    res = seg - reb/wgt
    fi = int(2.85*sr)
    if fi < n: res[fi:] *= np.linspace(1, 0, n-fi)
    return res

def pitch_shift(x, ratio):
    n = int(len(x)/ratio)
    return np.interp(np.arange(n)*ratio, np.arange(len(x)), x)

def find(tag, pos):
    g = [p for z in BATCH_ZOOMS for p in glob.glob(f'{REC_ROOT}/{z}/split/pipa01_{tag}_{pos}_tan_medium_01.wav')]
    return g[0]

man = json.load(open(f"{cfg.ALL_NOTES}/manifest.json"))
tidx = {(e['string'], e['pos']): e for e in man}
report = []
for (ts, tp), (ds, dp) in SUB.items():
    ti = tidx[(ts, tp)]
    dfret = POS_FRET[dp]; tfret = ti['fret']
    si = int(ds[1]) - 1
    dhz = clean[si*32 + dfret]['modes'][0]['hz']
    vhz = clean[si*32 + tfret]['modes'][0]['hz']

# Donor residual
    drec = rd(find(ds, dp), 2)
    don = onset20(drec[:, 0])
    df0 = detect_f0(drec[:, 0], dhz)
    dn = min(N, len(drec) - int(don*SR))
    dseg = drec[int(don*SR):int(don*SR)+dn, 0]
    dres = varying_residual(dseg, SR, df0)
    ratio = vhz / df0
    rs = pitch_shift(dres, ratio)

# V2.0 and the residual are added in the raw amplitude domain, then peak-normalised together (not by steady state).
# Reason: V2.0 overshoots badly at high positions (f27 raw peak/steady = 3747x, f24 = 100x),
# so the 0.4-0.8 s steady-state window is dominated by decay; normalising by it would boost the onset to 93x. Peak normalisation is the safe reference.
    RES_K = 1.5 * 1.6
    v = rd(f'{V20_DIR}/{ts}_f{tfret}.wav')[:, 0]
    vv = v[:N]
    d_st = rms(dseg[int(0.4*SR):int(0.8*SR)])
    rs_n = rs / d_st * 0.008 # Normalise the residual to the recording steady-state scale
    mix = vv.copy()
    m = min(N, len(rs_n))
    mix[:m] += RES_K * rs_n[:m]
# Peak-normalise to 0.98 (preserves the relative onset/steady ratio while preventing clipping)
    mix = mix * (0.98 / np.abs(mix).max())

# Target recording (first half of the comparison): peak-normalised the same way
    trec = rd(find(ts, tp), 2)
    ton = onset20(trec[:, 0])
    tn = min(N, len(trec) - int(ton*SR))
    raw_rec = trec[int(ton*SR):int(ton*SR)+tn, 0]
    rec3 = raw_rec * (0.98 / np.abs(raw_rec).max())

    seg2 = lambda s: np.stack([s, s], axis=1)
    gap = np.zeros((int(0.25*SR), 2))
    outp = f'{OUT}{ts}_{tp}_clean.wav'
    wr(np.concatenate([seg2(rec3), gap, seg2(mix)], axis=0), SR, outp)

    pk = np.abs(mix).max(); clip = int((np.abs(mix) > 0.99).sum())
    ar = rms(mix[:int(0.005*SR)]) / rms(mix[int(0.4*SR):int(0.8*SR)])
    print(f'{ts} {tp:7s} <- {ds} {dp:7s} donor f0={df0:7.1f} ratio={ratio:.4f} '
          f'peak={pk:.3f} clip={clip:5d} 起/稳={ar:.3f}')
    report.append(dict(target=f'{ts} {tp}', donor=f'{ds} {dp}', donor_f0=round(df0,1),
                       vhz=round(vhz,1), ratio=round(ratio,5), peak=round(float(pk),3),
                       clip=clip, attack_ratio=round(ar,3), out=os.path.basename(outp)))

json.dump(report, open(f'{OUT}report.json', 'w'), indent=2, ensure_ascii=False)
print(f'\n完成 {len(report)} 个补位对照 -> {OUT}')
