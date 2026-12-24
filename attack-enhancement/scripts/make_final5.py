# Created by Zehui Wu (吴泽荟) on 2026/12/19.

import config as cfg  # centralized paths (env: ARP_REC_ROOT / ARP_KIT_CLEAN / ARP_WORK)
"""final4: 把残差延长到 3s，用分段最小二乘保留尾音的时变共振。

对比 final4 的唯一变化：
  - 重建层加回 3ms attack ramp：s2/s3 的 onset 检测偏早，无 ramp 时会把
    满幅正弦前沿误当瞬态提取，叠出假起音（前5ms 11x/8x）
  - 其余同 final4（3s 时变残差 + 音高对齐）
"""
import wave, os, json
import numpy as np

SR = 48000
REC = cfg.STAGE3 + "/"
OUT = cfg.FINAL5 + "/"
os.makedirs(OUT, exist_ok=True)
meta = json.load(open(f"{cfg.TRANSIENT}/meta.json"))
v20_f0 = {"s1": 220.00, "s2": 164.81, "s3": 146.83, "s4": 110.00}
vname = {"s1": "s1_a3_220", "s2": "s2_e3_165", "s3": "s3_d3_147", "s4": "s4_A2_110"}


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


def pitch_shift(x, ratio):
    n = int(len(x) / ratio)
    return np.interp(np.arange(n) * ratio, np.arange(len(x)), x)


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
    """Piecewise least squares: fit harmonic amplitudes independently in each segment and
    reconstruct the time-varying sinusoidal layer.

    What remains in the residual is 1) broadband onset noise, 2) fast harmonic-amplitude
    fluctuation (body resonance / beating), and 3) inharmonic sympathetic resonance —
    rather than negative residuals caused by constant-coefficient mismatch.
    """
    freqs = harmonic_freqs(seg[int(0.15 * sr):int(0.6 * sr)], sr, f0)
    n = len(seg)
    reb = np.zeros(n)
    wgt = np.zeros(n)
    win = int(win_s * sr); hop = int(hop_s * sr)
    wnd = np.hanning(win)
# Restore the original attack ramp: the reconstruction layer rises from 0 over 3 ms so a fake sinusoidal front is not extracted as a transient
    ramp = 1.0 - np.exp(-np.arange(n) / sr / 0.003)
    tt = np.arange(win) / sr
    cols = np.column_stack([f(t) for f in (np.cos, np.sin) for t in [2 * np.pi * freqs[:, None] * tt[None, :]]][0]) if False else None
# Explicitly build the basis functions: [cos(2pi f1 t), sin(2pi f1 t), cos(2pi f2 t), ...]
    M = np.empty((win, 2 * len(freqs)))
    for i, f in enumerate(freqs):
        M[:, 2 * i] = np.cos(2 * np.pi * f * tt)
        M[:, 2 * i + 1] = np.sin(2 * np.pi * f * tt)
    for s in range(0, n - win + 1, hop):
        c, *_ = np.linalg.lstsq(M, seg[s:s + win], rcond=None)
        reb[s:s + win] += (M @ c) * wnd * ramp[s:s + win]
        wgt[s:s + win] += wnd * ramp[s:s + win]
    wgt[wgt < 1e-6] = 1
    reb /= wgt
    res = seg - reb
# Fade out only over the last 0.15 s to avoid a click at the 3 s boundary
    fi = int(2.85 * sr)
    if fi < n:
        res[fi:] *= np.linspace(1, 0, n - fi)
    return res


K = 1.5
N = int(3 * SR)
print("=== final5: 恢复 attack ramp，消除 s2/s3 假起音 ===")
for tag in ["s1", "s2", "s3", "s4"]:
    on = meta[tag]["onset"]
    ratio = v20_f0[tag] / meta[tag]["f0"]
    rec = rd(f"{REC}pipa01_{tag}_open_tan_medium_01.wav", 2)[:, 0]
    v = rd(f"{cfg.V20_V10}/{vname[tag]}.wav")[:, 0]
    seg = rec[int(on * SR):int(on * SR) + N]
    rL = varying_residual(seg, SR, meta[tag]["f0"])
    rR = varying_residual(rec[int(on * SR):int(on * SR) + N] if False else rd(f"{REC}pipa01_{tag}_open_tan_medium_01.wav", 2)[int(on * SR):int(on * SR) + N, 1], SR, meta[tag]["f0"])

    rs = np.stack([pitch_shift(rL, ratio), pitch_shift(rR, ratio)], axis=1)
    rec3 = align(seg)
    v3 = align(v[:N])
    mix = v3.copy(); n = min(N, len(rs)); mix[:n] += K * rs[:n, 0] * 1.6; mix = align(mix)
    seg2 = lambda s: np.stack([s, s], axis=1)
    gap = np.zeros((int(0.25 * SR), 2))
    wr(np.concatenate([seg2(rec3), gap, seg2(v3), gap, seg2(mix)], axis=0), SR,
       f"{OUT}ABC_{tag}_recording-V2.0-tail-resonance-v2.wav")
    t2 = rms(mix[int(1.5 * SR):int(2.8 * SR)]) / rms(mix[int(0.4 * SR):int(0.8 * SR)])
    print(f"  {tag}: 重采样比={ratio:.5f} 尾音/稳态={t2:.3f}")
print("文件:", sorted(os.listdir(OUT)))
