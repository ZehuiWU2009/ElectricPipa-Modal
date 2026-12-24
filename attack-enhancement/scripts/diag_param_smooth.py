# Created by Zehui Wu (吴泽荟) on 2026/12/19.

import config as cfg  # centralized paths (env: ARP_REC_ROOT / ARP_KIT_CLEAN / ARP_WORK)
"""诊断：44音残差里可参数化的标量，沿 fret 是否平滑到能插值。
输出三类参数的平滑度，判断"参数化起音头+可插值共鸣标量"是否成立。
"""
import wave, json, glob, os
import numpy as np

SR = 48000
REC = cfg.REC_ROOT
Z = ["ZOOM0041", "ZOOM0042", "ZOOM0043", "ZOOM0044", "ZOOM0045", "ZOOM0046"]
POS = ["open", "xiang5", "pin01", "pin03", "pin06", "pin09", "pin12", "pin15", "pin18", "pin21", "pin24"]
POS_FRET = {"open": 0, "xiang5": 5, "pin01": 7, "pin03": 9, "pin06": 12,
            "pin09": 15, "pin12": 18, "pin15": 21, "pin18": 24, "pin21": 27, "pin24": 31}


def rd(p):
    w = wave.open(p, "rb")
    a = np.frombuffer(w.readframes(w.getnframes()), dtype=np.uint8).reshape(-1, 3).astype(np.int64)
    w.close()
    v = a[:, 0] | (a[:, 1] << 8) | (a[:, 2] << 16)
    return (np.where(v & 0x800000, v - 0x1000000, v).astype(np.float64) / 8388608.0).reshape(-1, 2)


def rms(x):
    return float(np.sqrt((np.asarray(x) ** 2).mean()))


def onset20(x):
    h = int(SR * 0.0005)
    e = np.sqrt((x[:len(x) // h * h].reshape(-1, h) ** 2).mean(1))
    return int(np.where(e > e.max() * 0.20)[0][0]) * 0.0005


def centroid(x, sr, f0):
    """Spectral centroid in kHz, skipping DC; measures brightness"""
    N = 1 << 16
    sp = np.abs(np.fft.rfft(x * np.hanning(len(x)), n=N))
    fr = np.fft.rfftfreq(N, 1 / sr)
    m = fr > 100
    return float((fr[m] * sp[m]).sum() / sp[m].sum() / 1000)


def noise_ratio(x, sr, f0, K=8):
    """Out-of-band harmonic energy fraction: higher means more broadband touch noise, lower means more purely harmonic"""
    N = 1 << 17
    sp = np.abs(np.fft.rfft(x * np.hanning(len(x)), n=N)) ** 2
    fr = np.fft.rfftfreq(N, 1 / sr)
    harm = np.zeros_like(sp)
    for k in range(1, K + 1):
        fc = k * f0
        if fc > sr / 2 - 200: break
        b = (fr > fc * 0.96) & (fr < fc * 1.04)
        harm[b] = sp[b]
    tot = sp[fr > 100].sum()
    return float(1 - harm.sum() / max(tot, 1e-12))


man = json.load(open(f"{cfg.ALL_NOTES}/manifest.json"))
idx = {(e["string"], e["pos"]): e for e in man}

rows = []
for s in ["s1", "s2", "s3", "s4"]:
    for p in POS:
        e = idx.get((s, p))
        if not e: continue
        g = [q for z in Z for q in glob.glob(f"{REC}/{z}/split/pipa01_{s}_{p}_tan_medium_01.wav")]
        if not g: continue
        x = rd(g[0])[:, 0]
        on = onset20(x)
        st = int(on * SR)
        seg = x[st:]
        f0 = e["f0"]
# Onset-head window (0-40 ms after onset)
        atk = seg[:int(0.04 * SR)]
# Steady-state window (0.4-0.8 s after onset), relative reference only
        sus = seg[int(0.4 * SR):int(0.8 * SR)]
        if rms(sus) < 1e-8: continue
        rows.append(dict(
            string=s, pos=p, fret=POS_FRET[p],
            atk_rms=rms(atk), sus_rms=rms(sus),
            atk_loud=20 * np.log10(rms(atk) / rms(sus)), # Relative onset strength in dB
            atk_cen=centroid(atk, SR, f0), # Onset brightness in kHz
            atk_noise=noise_ratio(atk, SR, f0), # Onset noisiness
            atk_flat=float(np.std(atk) / (rms(atk) + 1e-12)),
        ))

json.dump(rows, open(f"{cfg.DATA}/param_smooth.json", "w"), indent=2)

print("=== 起音头参数沿 fret（每行一弦，看单调性/跳变）===")
for key, unit in [("atk_loud", "dB"), ("atk_cen", "kHz"), ("atk_noise", "比")]:
    print(f"\n--- {key} ({unit}) ---")
    for s in ["s1", "s2", "s3", "s4"]:
        seq = [(r["fret"], r[key]) for r in rows if r["string"] == s]
        vals = " ".join(f"f{f}:{v:.2f}" for f, v in seq)
        print(f"  {s}: {vals}")

print("\n=== 平滑度量化：相邻fret一阶差分的绝对值/参数量程 ===")
for key in ["atk_loud", "atk_cen", "atk_noise"]:
    print(f"\n{key}:")
    ratios = []
    for s in ["s1", "s2", "s3", "s4"]:
        seq = [r[key] for r in rows if r["string"] == s]
        rng = max(seq) - min(seq)
        dif = [abs(seq[i + 1] - seq[i]) for i in range(len(seq) - 1)]
        norm = [d / rng for d in dif] if rng > 0 else dif
        ratios.extend(norm)
        print(f"  {s}: 量程={rng:.3f} 最大单步跳变={max(norm):.2%} 中位跳变={np.median(norm):.2%}")
    print(f"  全弦平均单步跳变={np.mean(ratios):.2%}")

# Compare the smoothness of decay (dec) and cents
audit = json.load(open(f"{cfg.DATA}/audit_all44.json"))
aidx = {(e["string"], e["pos"]): e for e in audit}
print("\n=== 对照：共鸣衰减 dec 与音高偏差 cents 的平滑度 ===")
for field in ["dec", "cents"]:
    print(f"\n{field}:")
    allr = []
    for s in ["s1", "s2", "s3", "s4"]:
        seq = []
        for p in POS:
            e1 = idx.get((s, p)); e2 = aidx.get((s, p))
            if not e1 or not e2: continue
            v = e2[field] if field == "dec" else e1["cents"]
            seq.append(v)
        rng = max(seq) - min(seq)
        dif = [abs(seq[i + 1] - seq[i]) for i in range(len(seq) - 1)]
        norm = [d / rng for d in dif] if rng > 0 else dif
        allr.extend(norm)
        print(f"  {s}: 量程={rng:.2f} 最大单步={max(norm):.2%} 中位={np.median(norm):.2%}")
    print(f"  全弦平均单步跳变={np.mean(allr):.2%}")
