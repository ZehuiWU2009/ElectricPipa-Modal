# Created by Zehui Wu (吴泽荟) on 2026/12/19.

import config as cfg  # centralized paths (env: ARP_REC_ROOT / ARP_KIT_CLEAN / ARP_WORK)
"""对比 s1..s4 起音区：幅度、谱平坦度、与录音的比例。"""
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


def rms(x): return float(np.sqrt((np.asarray(x) ** 2).mean()))


def flatness(x):
    sp = np.abs(np.fft.rfft(x * np.hanning(len(x)))) ** 2 + 1e-12
    return float(np.exp(np.log(sp).mean()) / (sp.mean()))


def crest(x):
    return float(np.abs(x).max() / (rms(x) + 1e-12))


def band_rms(x):
    """High-frequency (>2 kHz) energy ratio"""
    N = 1 << 15
    sp = np.abs(np.fft.rfft(x * np.hanning(len(x)), n=N)) ** 2
    fr = np.fft.rfftfreq(N, 1 / SR)
    return float(sp[fr > 2000].sum() / sp.sum())


for tag in ["s1", "s2", "s3", "s4"]:
    on = meta[tag]["onset"]
    rec = rd(f"{REC}pipa01_{tag}_open_tan_medium_01.wav", 2)[:, 0]
    rec3 = rec[int(on * SR):int(on * SR) + int(3 * SR)]
    z = rd(f"{cfg.FINAL4}/ABC_{tag}_recording-V2.0-tail-resonance.wav", 2)[:, 0]
    mix = z[int(6.5 * SR):]
# Normalise by steady-state RMS onto a common scale before comparing onsets
    rs = rms(rec3[int(.4*SR):int(.8*SR)]); ms = rms(mix[int(.4*SR):int(.8*SR)])
    ra = rec3 / rs; ma = mix / ms
    print(f"--- {tag} (归一化到稳态RMS=1) ---")
    for a, b in [(0, .005), (.005, .015), (.015, .03), (.03, .06), (.06, .1)]:
        i, j = int(a*SR), int(b*SR)
        print(f"  {a*1000:.0f}-{b*1000:.0f}ms  录音RMS={rms(ra[i:j]):.3f} final4RMS={rms(ma[i:j]):.3f} "
              f"比={rms(ma[i:j])/rms(ra[i:j]):.2f}x  录音峰={np.abs(ra[i:j]).max():.2f} final4峰={np.abs(ma[i:j]).max():.2f}")
    x = ma[:int(.02*SR)]
    print(f"  20ms窗: 谱平坦度={flatness(x):.4f} 高频>2k占比={band_rms(x):.1%} 波峰因数={crest(x):.2f}")
