# Created by Zehui Wu (吴泽荟) on 2026/12/19.

import config as cfg  # centralized paths (env: ARP_REC_ROOT / ARP_KIT_CLEAN / ARP_WORK)
"""诊断：为什么 final3 尾音的同频共振比录音少。"""
import wave, numpy as np, json
SR = 48000
REC = cfg.STAGE3 + "/"
meta = json.load(open(f"{cfg.TRANSIENT}/meta.json"))
v20_f0 = {"s1": 220.00, "s2": 164.81, "s3": 146.83, "s4": 110.00}
vname = {"s1": "s1_a3_220", "s2": "s2_e3_165", "s3": "s3_d3_147", "s4": "s4_A2_110"}


def rd(p, ch=1):
    w = wave.open(p, "rb")
    a = np.frombuffer(w.readframes(w.getnframes()), dtype=np.uint8).reshape(-1, 3).astype(np.int64)
    w.close()
    v = a[:, 0] | (a[:, 1] << 8) | (a[:, 2] << 16)
    return (np.where(v & 0x800000, v - 0x1000000, v).astype(np.float64) / 8388608.0).reshape(-1, ch)


def rms(x):
    return float(np.sqrt((np.asarray(x) ** 2).mean()))


def corr(a, b):
    a, b = np.asarray(a), np.asarray(b)
    n = min(len(a), len(b))
    a, b = a[:n] - a[:n].mean(), b[:n] - b[:n].mean()
    return float((a * b).sum() / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-12))


def peaks(x, f0, label):
    """List the most prominent peaks in the tail and mark whether they are harmonics of the target string."""
    x = np.asarray(x)
    N = 1 << 16
    sp = np.abs(np.fft.rfft(x * np.hanning(len(x)), n=N))
    fr = np.fft.rfftfreq(N, 1 / SR)
    out = []
    for i in range(2, len(sp) - 2):
        if sp[i] > sp[i - 1] and sp[i] > sp[i + 1] and fr[i] > 60 and fr[i] < 1200:
            ratio = fr[i] / f0
            harm = abs(ratio - round(ratio)) < 0.03
            out.append((sp[i], fr[i], harm))
    out.sort(reverse=True)
    s = ", ".join(f"{f:.0f}{'H' if h else '*'}" for _, f, h in out[:9])
    print(f"    {label} 尾音峰(前9): {s}   [H=目标弦谐波, *=非谐波/疑似同情共振]")
    non = [p for p in out if not p[2]]
    print(f"    非谐波峰能量占比: {sum(p[0] for p in non)/sum(p[0] for p in out):.1%}")


print("=== 1. 残差覆盖长度与 f0 ===")
for tag in ["s1", "s2", "s3", "s4"]:
    r = np.load(f"{cfg.TRANSIENT}/{tag}_residual.npy")
    print(f"  {tag}: 录音f0={meta[tag]['f0']:.2f}Hz  V2.0f0={v20_f0[tag]:.2f}Hz  "
          f"差={(1200*np.log2(v20_f0[tag]/meta[tag]['f0'])):+.1f}音分  "
          f"残差长度={len(r)/SR:.2f}s (音长3.0s)")

print("\n=== 2. 残差各时段 RMS + 与 V2.0 同频成分的相关性 ===")
for tag in ["s1", "s4"]:
    on = meta[tag]["onset"]
    rec = rd(f"{REC}pipa01_{tag}_open_tan_medium_01.wav", 2)[:, 0]
    v = rd(f"{cfg.V20_V10}/{vname[tag]}.wav")[:, 0]
    r = np.load(f"{cfg.TRANSIENT}/{tag}_residual.npy")[:, 0]
    print(f"  --- {tag} ---")
    for a, b in [(0, .02), (.02, .15), (.15, .4), (.4, .8), (.8, 1.2), (1.2, 1.35), (1.35, 1.5)]:
        i, j = int(a * SR), min(int(b * SR), len(r))
        vr = v[i:j]
        print(f"    {a:.2f}-{b:.2f}s 残差RMS={rms(r[i:j]):.5f}  与V2.0相关={corr(r[i:j], vr):+.3f}")

print("\n=== 3. 录音尾音频谱：目标弦谐波 vs 同情共振 ===")
for tag in ["s1", "s4"]:
    on = meta[tag]["onset"]
    rec = rd(f"{REC}pipa01_{tag}_open_tan_medium_01.wav", 2)[:, 0]
    peaks(rec[int(on * SR) + int(1.6 * SR):int(on * SR) + int(2.8 * SR)], meta[tag]["f0"], f"{tag} 录音 1.6-2.8s")
    v = rd(f"{cfg.V20_V10}/{vname[tag]}.wav")[:, 0]
    peaks(v[int(1.6 * SR):int(2.8 * SR)], v20_f0[tag], f"{tag} V2.0  1.6-2.8s")

print("\n=== 4. final2 / final3 尾音能量对比（C段 6.5-9.5s）===")
for tag in ["s1", "s4"]:
    for dn, fn in [("final2", f"{tag}_recording-V2.0-v1.0-added-transient.wav"),
                   ("final3", f"{tag}_recording-V2.0-pitch-aligned-added-transient.wav")]:
        p = f"{cfg.WORK}/{dn}/ABC_{fn}"
        x = rd(p, 2)[:, 0]
        mix = x[int(6.5 * SR):]
        r2 = rms(mix[int(1.5 * SR):int(2.8 * SR)])
        r1 = rms(mix[int(0.4 * SR):int(0.8 * SR)])
        print(f"  {tag} {dn}: 稳态RMS={r1:.5f} 尾音(1.5-2.8s)RMS={r2:.5f}  尾/稳={r2/r1:.3f}")
