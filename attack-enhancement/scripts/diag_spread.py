# Created by Zehui Wu (吴泽荟) on 2026/12/19.

import config as cfg  # centralized paths (env: ARP_REC_ROOT / ARP_KIT_CLEAN / ARP_WORK)
"""判断 pin21 四弦 + s3 pin09 的坏残差是否会污染扩展音。

分两步：
 A. 录音衰减时间（RMS 包络降到 -40dB 的秒数）—— 判断"短"是不是真实物理特性
 B. 残差起音段/尾音段的能量与谱特征 —— 判断残差本身有没有可传播的缺陷
 C. 与邻音（pin18/pin24, s3 pin06/pin12）对比
"""
import wave, numpy as np, json, glob
SR = 48000
REC = cfg.REC_ROOT
ZOOMS = ["ZOOM0041", "ZOOM0042", "ZOOM0043", "ZOOM0044", "ZOOM0045", "ZOOM0046"]


def rd(p, ch=1):
    w = wave.open(p, "rb")
    a = np.frombuffer(w.readframes(w.getnframes()), dtype=np.uint8).reshape(-1, 3).astype(np.int64)
    w.close()
    v = a[:, 0] | (a[:, 1] << 8) | (a[:, 2] << 16)
    return (np.where(v & 0x800000, v - 0x1000000, v).astype(np.float64) / 8388608.0).reshape(-1, ch)


def rms(x):
    return float(np.sqrt((np.asarray(x) ** 2).mean()))


def decay40(x, on):
    """Time from onset until the 10 ms-window RMS envelope stays below peak -40 dB."""
    seg = x[int(on * SR):]
    hop = int(0.01 * SR)
    e = np.sqrt((seg[:len(seg) // hop * hop].reshape(-1, hop) ** 2).mean(1))
    pk = e.max()
    thr = pk * 10 ** (-40 / 20)
    below = np.where(e < thr)[0]
# Require 5 consecutive frames below the threshold before counting decay as complete
    for i in below:
        if i + 5 < len(e) and np.all(e[i:i + 5] < thr):
            return i * 0.01
    return len(e) * 0.01


def onset20(x):
    hop = int(SR * 0.0005)
    e = np.sqrt((x[:len(x) // hop * hop].reshape(-1, hop) ** 2).mean(1))
    return float(np.where(e > e.max() * 0.20)[0][0] * 0.0005)


m = json.load(open(f"{cfg.ALL_NOTES}/manifest.json"))
print("=== A. 录音物理衰减时间（是否真的短） ===")
targets = [(s, p) for s in ["s1", "s2", "s3", "s4"] for p in ["pin18", "pin21", "pin24"]]
targets += [("s3", "pin06"), ("s3", "pin09"), ("s3", "pin12")]
for s, pos in targets:
    g = [p for z in ZOOMS for p in glob.glob(f"{REC}/{z}/split/pipa01_{s}_{pos}_tan_medium_01.wav")]
    if not g:
        print(f"{s} {pos}: MISSING"); continue
    x = rd(g[0], 2)[:, 0]
    on = onset20(x)
    d40 = decay40(x, on)
    print(f"  {s} {pos:7s}: 衰减到-40dB={d40:.2f}s  录音总长={len(x)/SR:.1f}s")

print("\n=== B. 残差能量结构（起音/尾音/稳态）===")
print("  音         起音RMS  稳态RMS  尾音RMS  尾/稳   起/稳")
for e in m:
    if e["pos"] in ("pin18", "pin21", "pin24") or (e["string"] == "s3" and e["pos"] in ("pin06", "pin09", "pin12")):
# Split from the all_notes wav: first half = recording, second half = mix (with residual). The transient is not directly available,
# so use tail_ratio from the manifest and recompute the mix onset/steady ratio
        import os
        wav = f"{cfg.ALL_NOTES}/{e['out']}"
        z = rd(wav, 2)[:, 0]
        mix = z[int(6.25 * SR) - int(3 * SR):] if False else z[int((3 + 0.25) * SR):]
        a = rms(mix[:int(0.02 * SR)])
        st = rms(mix[int(0.4 * SR):int(0.8 * SR)])
        t = rms(mix[int(1.5 * SR):int(2.8 * SR)])
        print(f"  {e['string']} {e['pos']:7s}: {a:.5f}   {st:.5f}   {t:.5f}   {t/st:.3f}  {a/st:.2f}")

print("\n=== C. 全 44 音衰减时间分布（看 pin21 是不是系统性离群）===")
all_d = []
for e in m:
    s, pos = e["string"], e["pos"]
    g = [p for z in ZOOMS for p in glob.glob(f"{REC}/{z}/split/pipa01_{s}_{pos}_tan_medium_01.wav")]
    if not g: continue
    x = rd(g[0], 2)[:, 0]
    d = decay40(x, onset20(x))
    all_d.append((s, pos, d))
for s in ["s1", "s2", "s3", "s4"]:
    ds = sorted([d for ss, p, d in all_d if ss == s])
    print(f"  {s}: 最短={ds[0]:.2f}s 中位={ds[len(ds)//2]:.2f}s 最长={ds[-1]:.2f}s")
    for ss, p, d in all_d:
        if ss == s and p in ("pin09", "pin21"):
            print(f"       {p}: {d:.2f}s")
