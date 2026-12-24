# Created by Zehui Wu (吴泽荟) on 2026/12/19.

import config as cfg  # centralized paths (env: ARP_REC_ROOT / ARP_KIT_CLEAN / ARP_WORK)
"""验证 final4 是否同时做到：尾音共鸣回来 + 起音叠加感不回潮。"""
import wave, numpy as np, json
SR = 48000
REC = cfg.STAGE3 + "/"
meta = json.load(open(f"{cfg.TRANSIENT}/meta.json"))
v20_f0 = {"s1": 220.00, "s2": 164.81, "s3": 146.83, "s4": 110.00}


def rd(p, ch=1):
    w = wave.open(p, "rb")
    a = np.frombuffer(w.readframes(w.getnframes()), dtype=np.uint8).reshape(-1, 3).astype(np.int64)
    w.close()
    v = a[:, 0] | (a[:, 1] << 8) | (a[:, 2] << 16)
    return (np.where(v & 0x800000, v - 0x1000000, v).astype(np.float64) / 8388608.0).reshape(-1, ch)


def nonharmonic(x, f0):
    """Fraction of non-harmonic energy in the tail: peaks outside +/-3% of the target string's harmonics."""
    x = np.asarray(x)
    N = 1 << 16
    sp = np.abs(np.fft.rfft(x * np.hanning(len(x)), n=N))
    fr = np.fft.rfftfreq(N, 1 / SR)
    tot = 0.0; non = 0.0
    for i in range(2, len(sp) - 2):
        if sp[i] > sp[i - 1] and sp[i] > sp[i + 1] and 60 < fr[i] < 1200:
            tot += sp[i]
            ratio = fr[i] / f0
            if abs(ratio - round(ratio)) >= 0.03:
                non += sp[i]
    return non / max(tot, 1e-12)


def attack_corr(x):
    """Proxy metric for perceived onset layering: phase consistency between the 0-30 ms and 30-80 ms waveforms.
    A true transient is a single impulse (low correlation), whereas beating yields sustained oscillation (high correlation)."""
    a = x[:int(0.03 * SR)]; b = x[int(0.03 * SR):int(0.08 * SR)]
    a = a - a.mean(); b = b - b.mean()
    n = min(len(a), len(b))
    return float((a[:n] * b[:n]).sum() / (np.linalg.norm(a[:n]) * np.linalg.norm(b[:n]) + 1e-12))


names = {
    "录音": None,
    "final2": f"{cfg.FINAL2}/ABC_{t}_recording-V2.0-v1.0-added-transient.wav",
    "final3": f"{cfg.FINAL3}/ABC_{t}_recording-V2.0-pitch-aligned-added-transient.wav",
    "final4": f"{cfg.FINAL4}/ABC_{t}_recording-V2.0-tail-resonance.wav",
}
print("=== 非谐波峰占比 (1.6-2.8s 尾音) / 起音相关性 ===")
for tag in ["s1", "s2", "s3", "s4"]:
    on = meta[tag]["onset"]
    print(f"  --- {tag} (录音f0={meta[tag]['f0']:.1f}Hz) ---")
    rec = rd(f"{REC}pipa01_{tag}_open_tan_medium_01.wav", 2)[:, 0]
    x = rec[int(on * SR):int(on * SR) + int(3 * SR)]
    print(f"    录音   : 非谐波={nonharmonic(x[int(1.6*SR):int(2.8*SR)], meta[tag]['f0']):.1%}  起音相关={attack_corr(x):+.3f}")
    for label, tmpl in list(names.items())[1:]:
        z = rd(tmpl.format(t=tag), 2)[:, 0]
        mix = z[int(6.5 * SR):]
        print(f"    {label:7s}: 非谐波={nonharmonic(mix[int(1.6*SR):int(2.8*SR)], v20_f0[tag]):.1%}  起音相关={attack_corr(mix):+.3f}")
