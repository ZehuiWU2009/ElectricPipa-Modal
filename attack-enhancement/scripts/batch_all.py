# Created by Zehui Wu (吴泽荟) on 2026/12/19.

import config as cfg  # centralized paths (env: ARP_REC_ROOT / ARP_KIT_CLEAN / ARP_WORK)
"""批量对第三批全部实测音跑 final6 链路。

对每个 (弦 × 音位) 的 take01：
  1. 20% 峰值阈值测 onset（修掉 s2/s3 的假起音）
  2. 从录音 0.3-1.0s 实测 f0，在 V2.0 同弦 32 音格里找最接近的 fret
  3. 3s 分段最小二乘残差（50ms 窗/25ms hop，保留时变共鸣）+ 2.85s 淡出
  4. 残差按 ratio=V2.0f0/录音f0 重采样对齐音高
  5. 叠到 V2.0 渲染音上，稳态 RMS(0.4-0.8s) 统一到 0.025
  6. 输出两段对比：录音 / final6（中间不再放 V2.0）
"""
import wave, os, json, glob, re
import numpy as np

SR = 48000
REC_ROOT = cfg.REC_ROOT
V20_DIR = cfg.V20_ALL
OUT = cfg.ALL_NOTES + "/"
os.makedirs(OUT, exist_ok=True)
clean = json.load(open(cfg.KIT_CLEAN))
POS_ORDER = ["open", "xiang5", "pin01", "pin03", "pin06", "pin09", "pin12", "pin15", "pin18", "pin21", "pin24"]
# note -> expected fret (from the recording annotations, used as an f0 hint to avoid octave jumps)
# pin24 was measured at fret31 (a semitone above the README "pin + 6" rule; a known offset, trust the measurement)
POS_FRET = {"open": 0, "xiang5": 5, "pin01": 7, "pin03": 9, "pin06": 12,
            "pin09": 15, "pin12": 18, "pin15": 21, "pin18": 24, "pin21": 27, "pin24": 31}
BATCH_ZOOMS = ["ZOOM0041", "ZOOM0042", "ZOOM0043", "ZOOM0044", "ZOOM0045", "ZOOM0046"]


def rd(p, ch=1):
    w = wave.open(p, "rb")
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
    w = wave.open(p, "wb"); w.setnchannels(2); w.setsampwidth(3); w.setframerate(sr)
    w.writeframes(b.tobytes()); w.close()


def rms(x):
    return float(np.sqrt((np.asarray(x) ** 2).mean()))


def align(x):
    return x * 0.025 / rms(x[int(0.4 * SR):int(0.8 * SR)])


def onset20(x):
    hop = int(SR * 0.0005)
    e = np.sqrt((x[:len(x) // hop * hop].reshape(-1, hop) ** 2).mean(axis=1))
    idx = np.where(e > e.max() * 0.20)[0]
    return float(idx[0] * 0.0005) if len(idx) else 0.0


def detect_f0(x, hint):
    seg = x[int(0.3 * SR):int(1.0 * SR)]
    seg = seg - seg.mean()
    N = 1 << int(np.log2(len(seg)))
    sp = np.abs(np.fft.rfft(seg * np.hanning(len(seg)), n=N))
    ac = np.fft.irfft(np.abs(sp) ** 2)
    lag = ac[1:len(ac) // 2]
    f = SR / np.arange(1, len(lag) + 1)
    m = (f >= hint * 0.85) & (f <= hint * 1.15)
    return float(f[m][np.argmax(lag[m])])


def harmonic_freqs(seg, sr, f0, K=26):
    N = 1 << 18
    sp = np.abs(np.fft.rfft(seg * np.hanning(len(seg)), n=N))
    fr = np.fft.rfftfreq(N, 1 / sr)
    out = []
    for k in range(1, K + 1):
        fc = k * f0
        if fc > sr / 2 - 200: break
        band = (fr > fc * 0.97) & (fr < fc * 1.03)
        out.append(float(fr[band][np.argmax(sp[band])]) if band.any() else fc)
    return np.array(out)


def varying_residual(seg, sr, f0, win_s=0.05, hop_s=0.025):
    freqs = harmonic_freqs(seg[int(0.15 * sr):int(0.6 * sr)], sr, f0)
    n = len(seg)
    reb = np.zeros(n); wgt = np.zeros(n)
    win = int(win_s * sr); hop = int(hop_s * sr); wnd = np.hanning(win)
    tt = np.arange(win) / sr
    M = np.empty((win, 2 * len(freqs)))
    for i, f in enumerate(freqs):
        M[:, 2 * i] = np.cos(2 * np.pi * f * tt)
        M[:, 2 * i + 1] = np.sin(2 * np.pi * f * tt)
    for s in range(0, n - win + 1, hop):
        c, *_ = np.linalg.lstsq(M, seg[s:s + win], rcond=None)
        reb[s:s + win] += (M @ c) * wnd
        wgt[s:s + win] += wnd
    wgt[wgt < 1e-6] = 1
    res = seg - reb / wgt
    fi = int(2.85 * sr)
    if fi < n:
        res[fi:] *= np.linspace(1, 0, n - fi)
    return res


def pitch_shift(x, ratio):
    n = int(len(x) / ratio)
    return np.interp(np.arange(n) * ratio, np.arange(len(x)), x)


manifest = []
K = 1.5
N = int(3 * SR)
for si in range(1, 5):
    tag = f"s{si}"
# Preload f0 for all 32 notes of this string
    vhz = [clean[(si - 1) * 32 + f]["modes"][0]["hz"] for f in range(32)]
    for pos in POS_ORDER:
        g = [p for z in BATCH_ZOOMS
             for p in glob.glob(f"{REC_ROOT}/{z}/split/pipa01_{tag}_{pos}_tan_medium_01.wav")]
        if not g:
            print(f"MISSING {tag} {pos}"); continue
        st = rd(g[0], 2)
        L, R = st[:, 0], st[:, 1]
        on = onset20(L)
        start = int(on * SR)
        avail = len(L) - start
        n = min(N, avail)
# Hint from the annotated expected fret; autocorrelation in a +/-15% window avoids octave jumps
        hint_fret = POS_FRET[pos]
        f0 = detect_f0(L, vhz[hint_fret])
# Snap the measured f0 to the nearest semitone on this string (usually hint_fret)
        fret = int(np.argmin([abs(1200 * np.log2(h / f0)) for h in vhz]))
        vf0 = vhz[fret]
        ratio = vf0 / f0
        if abs(fret - hint_fret) > 1:
            print(f"  WARN {tag} {pos}: hint fret{hint_fret} 实测吸附到 fret{fret}")

        vp = f"{V20_DIR}/{tag}_f{fret}.wav"
        if not os.path.exists(vp):
            print(f"NO V20 {vp}"); continue
        v = rd(vp)[:, 0]

        segL = L[start:start + n]; segR = R[start:start + n]
        rL = varying_residual(segL, SR, f0)
        rR = varying_residual(segR, SR, f0)
        rs = np.stack([pitch_shift(rL, ratio), pitch_shift(rR, ratio)], axis=1)

        rec3 = align(segL)
        v3 = align(v[:n])
        mix = v3.copy(); m = min(n, len(rs)); mix[:m] += K * rs[:m, 0] * 1.6; mix = align(mix)

        seg2 = lambda s: np.stack([s, s], axis=1)
        gap = np.zeros((int(0.25 * SR), 2))
        outp = f"{OUT}{tag}_{pos}_final6.wav"
        wr(np.concatenate([seg2(rec3), gap, seg2(mix)], axis=0), SR, outp)

        cents = 1200 * np.log2(vf0 / f0)
        tail = rms(mix[int(1.5 * SR):int(2.8 * SR)]) / rms(mix[int(0.4 * SR):int(0.8 * SR)])
        manifest.append(dict(string=tag, pos=pos, take="01", f0=round(f0, 2), fret=fret,
                             vhz=round(vf0, 2), cents=round(cents, 1), ratio=round(ratio, 5),
                             onset=round(on, 4), n=int(n / SR), tail_ratio=round(tail, 3),
                             src=os.path.relpath(g[0], REC_ROOT), out=os.path.basename(outp)))
        print(f"{tag:3s} {pos:7s} f0={f0:7.1f} fret={fret:2d} {cents:+6.1f}音分 onset={on:.3f}s 尾/稳={tail:.3f}")

json.dump(manifest, open(f"{OUT}manifest.json", "w"), indent=2, ensure_ascii=False)
print(f"\n完成 {len(manifest)} 个音 -> {OUT}")
