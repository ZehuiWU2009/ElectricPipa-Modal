# Created by Zehui Wu (吴泽荟) on 2026/12/19.

import config as cfg  # centralized paths (env: ARP_REC_ROOT / ARP_KIT_CLEAN / ARP_WORK)
"""运行时合成器：只用参数包 (string,fret) 重建起音层，做三方对比。

严格约束：本脚本不读任何逐音录音、不读 final6 残差、不读 clean.json 之外的音高。
合成端唯一输入 = param_pack.json + v20_all/*.wav（V2.0 正弦基底）。

对每个音输出三段对比：原录音 / final6(逐音残差) / 参数化重建
  3s + 0.25s 静音 + 3s + 0.25s 静音 + 3s = 9.5s

合成模型（两层残差，叠在 V2.0 正弦基底上）：
  1. 起音头 transient：0-60ms，linear rise(rise_ms) -> 指数快衰；
     谐波梳(基频=模型f0，n_harmonics)按质心做 tilt + 带外噪声按比例混入。
     幅度由 loud 模型(由τ推出)决定，目标 = 起音RMS/稳态RMS 的 dB。
  2. 共鸣层 resonance：全程，exp(-t/τ) 慢衰减的窄带噪声（模拟琴体/邻弦共鸣），
     τ 直接来自参数包。
"""
import wave, os, json, glob
import numpy as np

SR = 48000
BASE = cfg.DATA
V20_DIR = cfg.V20_ALL
F6_DIR = cfg.ALL_NOTES
REC = cfg.REC_ROOT
Z = ["ZOOM0041", "ZOOM0042", "ZOOM0043", "ZOOM0044", "ZOOM0045", "ZOOM0046"]
OUT = cfg.PARAM_TRIO
os.makedirs(OUT, exist_ok=True)
N = int(3 * SR)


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
    h = int(SR * 0.0005)
    e = np.sqrt((x[:len(x) // h * h].reshape(-1, h) ** 2).mean(1))
    return int(np.where(e > e.max() * 0.20)[0][0]) * 0.0005


def synth_residual(s, fret, pack, rng):
    """Query the parameter pack only and render one note's residual (onset head + resonance layer)."""
    g = pack["global"]
    st = pack["strings"][s]
    tau = pack["positions"][s][str(fret)]["tau_s"]
    f0 = pack["model_f0"][s][fret]
    n = N
    t = np.arange(n) / SR

# --- Onset head ---
    rise = int(g["attack_rise_ms"] / 1000 * SR)
    dec = g["attack_decay_cap_s"]
# Envelope: fast linear rise -> exponential decay (capped at a 30 ms time constant, then handed to the resonance layer)
    env = np.zeros(n)
    env[:rise] = np.linspace(0, 1, rise)
    if rise < n:
        env[rise:] = np.exp(-(t[rise:] - t[rise]) / dec)
    env[int(0.06 * SR):] *= np.exp(-(t[int(0.06 * SR):] - 0.06) / 0.02) # Accelerated fade-out after 60 ms

# Harmonic comb, amplitudes tilted by spectral centroid: higher centroid -> more weight on upper harmonics
    nh = g["n_harmonics"]
    cen_hz = st["centroid_khz"] * 1000
# k_scale: brings the harmonic energy centroid close to the target. Roughly cen_hz/f0, clamped to [2, nh]
    k_scale = np.clip(cen_hz / f0, 2, nh)
    harm = np.zeros(n)
    for k in range(1, nh + 1):
        w = np.exp(-k / k_scale) / k ** 0.5
        ph = rng.uniform(0, 2 * np.pi)
        harm += w * np.sin(2 * np.pi * k * f0 * t + ph)
    harm = harm / (rms(harm) + 1e-12)

# Out-of-band noise: a higher noise_ratio means more broadband content
    noise = rng.standard_normal(n)
# High-pass approximated by a first-order difference (removes low frequencies overlapping the harmonics), then normalise
    noise = noise - np.concatenate([[0], noise[:-1]])
    noise = noise / (rms(noise) + 1e-12)
    nr = st["noise_ratio"]
    atk = (1 - nr) * harm + nr * noise
    atk = atk * env

# Onset amplitude: loud model
    loud_db = g["loud_model"]["a"] * np.log(tau) + g["loud_model"]["b"]
    atk = atk * (0.025 * 10 ** (loud_db / 20))

# --- Resonance layer: slowly decaying narrow-band noise, exp(-t/tau) ---
    res = rng.standard_normal(n)
# Low-pass smoothed into a "body resonance" texture (moving average ~2 ms)
    w = int(0.002 * SR)
    res = np.convolve(res, np.ones(w) / w, mode="same")
    res = res / (rms(res) + 1e-12)
    res = res * np.exp(-t / tau)
# Resonance amplitude: a small fixed fraction of the onset; longer tau gives more total energy (natural)
    res = res * 0.025 * 0.09

    mix = atk + res
# Peak limiting: constrained directly on the synthesis side so align() cannot blow up the onset by using steady state as the denominator
    pk = np.abs(mix).max()
    if pk > 0.95:
        mix = mix / pk * 0.95
    return mix


def main():
    pack = json.load(open(f"{BASE}/param_pack.json"))
    man = json.load(open(f"{cfg.ALL_NOTES}/manifest.json"))
    mf = {(r["string"], r["pos"]): r for r in man}
    rng = np.random.default_rng(20261219) # Fixed seed for reproducibility

    n_out = 0
    rows = []
    for s in ["s1", "s2", "s3", "s4"]:
        for fret in range(32):
# Only process frets with measured note annotations on this string (44 anchors)
            entry = None
            pos = None
            for fr, e in pack["positions"][s].items():
                if int(fr) == fret:
                    entry, pos = e, e["pos"]
                    break
            if entry is None:
                continue
            vp = f"{V20_DIR}/{s}_f{fret}.wav"
            fp = f"{F6_DIR}/{s}_{pos}_final6.wav"
            g = [q for z in Z for q in glob.glob(f"{REC}/{z}/split/pipa01_{s}_{pos}_tan_medium_01.wav")]
            if not (os.path.exists(vp) and os.path.exists(fp) and g):
                continue

# 1. Original recording (onset-aligned, 3 s, align)
            x = rd(g[0], 2)[:, 0]
            on = onset20(x)
            st = int(on * SR)
            seg = x[st:st + N]
            if len(seg) < N:
                seg = np.pad(seg, (0, N - len(seg)))
            rec = align(seg)

# 2. final6 (second half)
            z = rd(fp, 2)[:, 0][int(3.25 * SR):int(3.25 * SR) + N]
            f6 = align(z)

# 3. Parameterised: V2.0 base + parameterised residual
            v = rd(vp)[:, 0][:N]
            v3 = align(v.copy())
            res = synth_residual(s, fret, pack, rng)
            pmix = align(v3 + res)

# Concatenate the three segments
            gap = np.zeros((int(0.25 * SR), 2))
            seg2 = lambda q: np.stack([q, q], axis=1)
            out = np.concatenate([seg2(rec), gap, seg2(f6), gap, seg2(pmix)], axis=0)
            op = f"{OUT}/{s}_{pos}_f{fret}_trio.wav"
            wr(out, SR, op)
            n_out += 1

# Metrics: first 15 ms onset relative to steady state + tail ratio
            def q15(q):
                return rms(q[:int(0.015 * SR)]) / rms(q[int(0.4 * SR):int(0.8 * SR)])
            rows.append(dict(string=s, pos=pos, fret=fret, tau=entry["tau_s"],
                             status=entry["status"],
                             rec15=round(float(q15(rec)), 4),
                             f615=round(float(q15(f6)), 4),
                             pm15=round(float(q15(pmix)), 4),
                             rec_pk=round(float(np.abs(rec).max()), 3),
                             f6_pk=round(float(np.abs(f6).max()), 3),
                             pm_pk=round(float(np.abs(pmix).max()), 3)))

    json.dump(rows, open(f"{OUT}/metrics.json", "w"), indent=2)
    print(f"三方对比 {n_out} 个 -> {OUT}")

# First 15 ms onset statistics: does the parameterised version land near the recording / final6?
    print("\n=== 起音前15ms RMS/稳态（中位）===")
    for key in ["rec15", "f615", "pm15"]:
        v = [r[key] for r in rows]
        print(f"  {key}: med={np.median(v):.3f} [IQR {np.percentile(v,25):.3f}-{np.percentile(v,75):.3f}]")
    print("\n=== 削波检查（peak>0.99 的音数）===")
    for key in ["rec_pk", "f6_pk", "pm_pk"]:
        c = sum(1 for r in rows if r[key] > 0.99)
        print(f"  {key}: {c}/{len(rows)}")
# Largest per-note deviation
    print("\n=== 参数化 vs final6 前15ms 偏差最大 8 个 ===")
    dev = sorted(rows, key=lambda r: abs(r["pm15"] - r["f615"]), reverse=True)[:8]
    for r in dev:
        print(f"  {r['string']} {r['pos']:7s} τ={r['tau']:.2f} rec={r['rec15']:.3f} f6={r['f615']:.3f} pm={r['pm15']:.3f}")


if __name__ == "__main__":
    main()
