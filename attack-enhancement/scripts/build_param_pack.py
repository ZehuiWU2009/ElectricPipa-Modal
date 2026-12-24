# Created by Zehui Wu (吴泽荟) on 2026/12/19.

import config as cfg  # centralized paths (env: ARP_REC_ROOT / ARP_KIT_CLEAN / ARP_WORK)
"""参数包生成器：从 44 音实测里提三类参数，剔除 6 个坏音，输出紧凑参数包。

输入（均已在前序步骤生成）：
  - param_smooth.json : atk_loud / atk_cen / atk_noise（起音头特征）
  - audit_all44.json  : dec(衰减τ) / snr / frac / ok（音源质量）
  - all_notes/manifest.json : f0 / fret（实测音高与音格）
  - clean.json        : 模型 128 音音高（作为合成端唯一音高依据）

输出：param_pack.json（KB 级，不含任何逐音波形）

设计（见 README 0.7）：
  - 起音亮度/噪声度 = 弦级常数（组内/组间方差 0.04 / 0.20）-> 4 套
  - 共鸣衰减 τ      = 逐 fret 连续量（单调 3.0->0.3s）-> 44 个标量，坏音邻位插值
  - 起音强度 loud   = 由 τ 预测（r=-0.846）：loud = a*ln(τ)+b

关键：合成端只用 (string, fret) 查这张表，不读任何逐音录音/残差。
"""
import json
import numpy as np

BASE = cfg.DATA
POS_ORDER = ["open", "xiang5", "pin01", "pin03", "pin06", "pin09", "pin12", "pin15", "pin18", "pin21", "pin24"]
POS_FRET = {"open": 0, "xiang5": 5, "pin01": 7, "pin03": 9, "pin06": 12,
            "pin09": 15, "pin12": 18, "pin15": 21, "pin18": 24, "pin21": 27, "pin24": 31}

# Bad notes: steady state near the noise floor, unusable as anchors (README 4.4/4.5)
BAD = {("s1", "pin21"), ("s2", "pin21"), ("s3", "pin21"),
       ("s4", "pin21"), ("s3", "pin09"), ("s1", "pin15")}


def med_iqr(v):
    return [round(float(np.median(v)), 4),
            round(float(np.percentile(v, 25)), 4),
            round(float(np.percentile(v, 75)), 4)]


def main():
    smooth = json.load(open(f"{cfg.DATA}/param_smooth.json"))
    audit = json.load(open(f"{cfg.DATA}/audit_all44.json"))
    man = json.load(open(f"{cfg.ALL_NOTES}/manifest.json"))
    clean = json.load(open(cfg.KIT_CLEAN))

    sm = {(r["string"], r["pos"]): r for r in smooth}
    au = {(r["string"], r["pos"]): r for r in audit}
    mf = {(r["string"], r["pos"]): r for r in man}

    pack = {
        "version": "param-v1",
        "source": "stage3 ZOOM0041-0046, 44 anchors, 6 bad excluded -> 38",
        "note": "合成端只查 (string,fret)，不读逐音录音/残差",
        "global": {},
        "strings": {},
        "positions": {},
        "model_f0": {}, # The only pitch source on the synthesis side: 32 frets per string in clean.json
    }

# Model pitch table
    for si, s in enumerate(["s1", "s2", "s3", "s4"]):
        pack["model_f0"][s] = [round(clean[si * 32 + f]["modes"][0]["hz"], 3) for f in range(32)]

# Fit loud = a*ln(tau) + b (38 anchors)
    xs, ys = [], []
    for s in ["s1", "s2", "s3", "s4"]:
        for p in POS_ORDER:
            if (s, p) in BAD or (s, p) not in sm or (s, p) not in au:
                continue
            xs.append(np.log(au[(s, p)]["dec"]))
            ys.append(sm[(s, p)]["atk_loud"])
    xs, ys = np.array(xs), np.array(ys)
    a, b = np.polyfit(xs, ys, 1)
    pred = a * xs + b
    r = float(np.corrcoef(xs, ys)[0, 1])
    pack["global"] = {
        "loud_model": {
            "form": "loud_db = a*ln(tau_s) + b",
            "a": round(float(a), 4), "b": round(float(b), 4),
            "r": round(r, 4), "mae_db": round(float(np.abs(ys - pred).mean()), 3),
            "n": int(len(xs)),
        },
        "attack_rise_ms": 1.0, # Fast rise: the pluck hits on frame 0 (the first 4 ms error is corrected here; the original 12 ms ramp was artificial)
        "attack_decay_cap_s": 0.03, # Upper bound on the onset-head decay; the tail is governed by tau
        "n_harmonics": 24, # Number of harmonics in the onset comb (aligned with the V2.0 modal count)
        "sr": 48000,
    }

# Per string: onset brightness / noisiness (median + IQR), excluding bad notes
    for s in ["s1", "s2", "s3", "s4"]:
        cen = [sm[(s, p)]["atk_cen"] for p in POS_ORDER if (s, p) in sm and (s, p) not in BAD]
        noi = [sm[(s, p)]["atk_noise"] for p in POS_ORDER if (s, p) in sm and (s, p) not in BAD]
        pack["strings"][s] = {
            "centroid_khz": med_iqr(cen)[0],
            "centroid_iqr": med_iqr(cen)[1:],
            "noise_ratio": med_iqr(noi)[0],
            "noise_iqr": med_iqr(noi)[1:],
        }

# Per note: tau (linearly interpolated from healthy neighbours on the same string for bad notes); f0 is measured and recorded only, not used for synthesis
    for s in ["s1", "s2", "s3", "s4"]:
        pack["positions"][s] = {}
        good_fret = []
        for p in POS_ORDER:
            if (s, p) in au and (s, p) not in BAD:
                good_fret.append((POS_FRET[p], au[(s, p)]["dec"]))
        good_fret.sort()
        for p in POS_ORDER:
            fret = POS_FRET[p]
            if (s, p) in au and (s, p) not in BAD:
                tau = au[(s, p)]["dec"]
                status = "measured"
            else:
# Linear interpolation between neighbouring frets
                tau = float(np.interp(fret, [x[0] for x in good_fret], [x[1] for x in good_fret]))
                status = "interpolated"
            pack["positions"][s][str(fret)] = {
                "pos": p, "tau_s": round(tau, 4), "status": status,
                "measured_f0": round(mf[(s, p)]["f0"], 2) if (s, p) in mf else None,
            }

    out = f"{BASE}/param_pack.json"
    json.dump(pack, open(out, "w"), indent=2, ensure_ascii=False)
    import os
    print(f"参数包 -> {out}  ({os.path.getsize(out)} bytes)")
    print(f"loud 模型: a={a:.4f} b={b:.4f} r={r:.4f} MAE={np.abs(ys-pred).mean():.2f}dB n={len(xs)}")
    print("\n每弦模板:")
    for s in pack["strings"]:
        v = pack["strings"][s]
        print(f"  {s}: 质心={v['centroid_khz']}kHz IQR{v['centroid_iqr']} 噪声={v['noise_ratio']} IQR{v['noise_iqr']}")
    print("\n坏音 τ 插值结果:")
    for s, p in sorted(BAD):
        e = pack["positions"][s][str(POS_FRET[p])]
        print(f"  {s} {p}: τ={e['tau_s']}s ({e['status']})")
    return pack


if __name__ == "__main__":
    main()
