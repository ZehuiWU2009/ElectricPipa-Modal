# Created by Zehui Wu (吴泽荟) on 2026/12/19.

import config as cfg  # centralized paths (env: ARP_REC_ROOT / ARP_KIT_CLEAN / ARP_WORK)
"""Extract the attack transient from stage 3 (ZOOM0041) open-string takes.

Mirrors the App's residual method (fit_modal_string.py): joint least-squares
fit of the harmonic stack on the steady window, then recording minus rebuild.
What is left is the broadband pluck noise the sine model cannot express.
"""
import wave, os, json
import numpy as np

SR = 48000
REC = cfg.STAGE3 + "/"
OUT = cfg.TRANSIENT + "/"
os.makedirs(OUT, exist_ok=True)


def load24(path):
    w = wave.open(path, "rb")
    sr, ch, n = w.getframerate(), w.getnchannels(), w.getnframes()
    raw = w.readframes(n); w.close()
    a = np.frombuffer(raw, dtype=np.uint8).reshape(-1, 3).astype(np.int64)
    v = a[:, 0] | (a[:, 1] << 8) | (a[:, 2] << 16)
    v = np.where(v & 0x800000, v - 0x1000000, v).astype(np.float64) / 8388608.0
    return v.reshape(-1, ch), sr


def write24(stereo, sr, path):
    x = np.clip(np.asarray(stereo).reshape(-1), -1, 1)
    q = (x * 8388607).astype(np.int64) & 0xFFFFFF
    b = np.empty(q.size * 3, dtype=np.uint8)
    b[0::3] = (q & 0xFF).astype(np.uint8)
    b[1::3] = ((q >> 8) & 0xFF).astype(np.uint8)
    b[2::3] = ((q >> 16) & 0xFF).astype(np.uint8)
    w = wave.open(path, "wb"); w.setnchannels(2); w.setsampwidth(3); w.setframerate(sr)
    w.writeframes(b.tobytes()); w.close()


def onset(x, sr):
    hop = int(sr * 0.001)
    e = np.sqrt((x[:len(x)//hop*hop].reshape(-1, hop) ** 2).mean(axis=1))
    idx = np.where(e > e.max() * 0.05)[0]
    return idx[0] * 0.001 if len(idx) else 0.0


def self_f0(x, sr, lo, hi):
    seg = x[int(0.4*sr):int(1.2*sr)]; seg = seg - seg.mean()
    N = 1 << int(np.log2(len(seg)))
    sp = np.abs(np.fft.rfft(seg * np.hanning(len(seg)), n=N))
    ac = np.fft.irfft(np.abs(sp) ** 2)
    lag = ac[1:len(ac)//2]
    f = sr / np.arange(1, len(lag) + 1)
    m = (f >= lo) & (f <= hi)
    return float(f[m][np.argmax(lag[m])])


def harmonic_freqs(seg, sr, f0, K=26):
    N = 1 << 18
    sp = np.abs(np.fft.rfft(seg * np.hanning(len(seg)), n=N))
    fr = np.fft.rfftfreq(N, 1/sr)
    out = []
    for k in range(1, K+1):
        fc = k * f0
        if fc > sr/2 - 200: break
        band = (fr > fc*0.97) & (fr < fc*1.03)
        out.append(float(fr[band][np.argmax(sp[band])]) if band.any() else fc)
    return np.array(out)


def extract(residual_seconds=1.5, attack_s=0.003):
    specs = [
        ("s1", 220.0, 208, 232, "01"),
        ("s2", 164.8, 156, 175, "01"),
        ("s3", 146.8, 139, 156, "01"),
        ("s4", 110.0, 103, 118, "01"),
    ]
    meta = {}
    for tag, f0nom, lo, hi, take in specs:
        path = f"{REC}pipa01_{tag}_open_tan_medium_{take}.wav"
        st, sr = load24(path)
        L, R = st[:, 0], st[:, 1]
        on = onset(L, sr)
        start = int(on * sr)
        n = int(residual_seconds * sr)
        segL = L[start:start+n]; segR = R[start:start+n]
        f0 = self_f0(L[start:start+int(2*sr)], sr, lo, hi)

        # steady window for the least-squares fit
        a, b = int(0.15*sr), int(1.20*sr)
        freqs = harmonic_freqs(segL[a:b], sr, f0)
        tt = np.arange(a, b)/sr
        cols = []
        for f in freqs:
            cols.append(np.cos(2*np.pi*f*tt)); cols.append(np.sin(2*np.pi*f*tt))
        M = np.column_stack(cols)
        cl, *_ = np.linalg.lstsq(M, segL[a:b], rcond=None)
        cr, *_ = np.linalg.lstsq(M, segR[a:b], rcond=None)

        # rebuild over the whole residual span, with the App's attack ramp
        Tall = np.arange(n)/sr
        ramp = 1.0 - np.exp(-Tall/attack_s)
        cols_full = []
        for f in freqs:
            cols_full.append(np.cos(2*np.pi*f*Tall)*ramp)
            cols_full.append(np.sin(2*np.pi*f*Tall)*ramp)
        MF = np.column_stack(cols_full)
        rebL = MF @ cl; rebR = MF @ cr

        resL = segL - rebL; resR = segR - rebR
        # gentle tail fade so the layer never clicks off at 1.5 s
        fade = np.ones(n); fi = int(1.35*sr)
        fade[fi:] = np.linspace(1, 0, n-fi)
        resL *= fade; resR *= fade

        peak = max(np.abs(resL).max(), np.abs(resR).max())
        e_att = np.sqrt((resL[:int(0.02*sr)]**2).mean())
        e_sus = np.sqrt((resL[int(0.5*sr):int(1.0*sr)]**2).mean())
        st_out = np.stack([resL, resR], axis=1)
        np.save(f"{OUT}{tag}_residual.npy", st_out.astype(np.float32))
        write24(st_out/peak, sr, f"{OUT}{tag}_residual.wav")
        meta[tag] = dict(f0=f0, onset=on, peak=peak,
                         attack_rms=float(e_att), sustain_rms=float(e_sus),
                         ratio=float(e_att/max(e_sus,1e-12)), n_modes=len(freqs))
        print(f"{tag}: f0={f0:.2f}Hz onset={on:.3f}s modes={len(freqs)} "
              f"peak={peak:.4f} 起音20ms/稳态RMS={e_att/max(e_sus,1e-12):.1f}x")
    json.dump(meta, open(f"{OUT}meta.json", "w"), indent=2)


if __name__ == "__main__":
    extract()
