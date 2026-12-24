# Created by Zehui Wu (吴泽荟) on 2026/12/19.

import config as cfg  # centralized paths (env: ARP_REC_ROOT / ARP_KIT_CLEAN / ARP_WORK)
"""按我拟合报告 6.1 节的口径，给 V2.0 / final6 / 参数化 三方打分。
口径与 score_official_metric.py 完全一致，可与我报告 6.2 节的表格直接横比。
参数化三段文件：3s 录音 / 0.25s 静音 / 3s final6 / 0.25s 静音 / 3s 参数化 = 9.5s
"""
import wave, json, numpy as np, os

SR = 48000
BAD = {("s1", "pin21"), ("s2", "pin21"), ("s3", "pin21"),
       ("s4", "pin21"), ("s3", "pin09"), ("s1", "pin15")}
import os
TRIO = os.environ.get("ARP_TRIO", cfg.AUDIO_TRIO)  # defaults to shipped curated trio


def rd24(p):
    w = wave.open(p)
    raw = np.frombuffer(w.readframes(w.getnframes()), dtype=np.uint8).reshape(-1, 3).astype(np.int64)
    w.close()
    v = raw[:, 0] | (raw[:, 1] << 8) | (raw[:, 2] << 16)
    return (np.where(v & 0x800000, v - 0x1000000, v).astype(np.float64) / 8388608.0).reshape(-1, 2)


def ratio_db(x, t_ms):
    a = x[:int(t_ms / 1000 * SR)]
    b = x[int(0.05 * SR):int(0.15 * SR)]
    return 20 * np.log10(np.sqrt((a ** 2).mean()) / max(np.sqrt((b ** 2).mean()), 1e-12))


def flatness(x, t_ms=15):
    a = x[:int(t_ms / 1000 * SR)].copy()
    if len(a) < 16:
        return 0.0
    a -= a.mean()
    if np.sqrt((a ** 2).mean()) < 1e-9:
        return 0.0
    sp = np.abs(np.fft.rfft(a * np.hanning(len(a)))) + 1e-12
    return float(np.exp(np.log(sp).mean()) / sp.mean())


def metrics(x):
    return (ratio_db(x, 4), ratio_db(x, 15), flatness(x))


rows = []
for f in sorted(os.listdir(TRIO)):
    if not f.endswith("_trio.wav"):
        continue
    s = f.split("_")[0]
    pos = "_".join(f.split("_")[1:-2])
    z = rd24(os.path.join(TRIO, f))[:, 0]
    rec = z[:3 * SR]
    fin = z[int(3.25 * SR):int(6.25 * SR)]
    pm = z[int(6.5 * SR):]
    rows.append(dict(string=s, pos=pos, bad=(s, pos) in BAD,
                     rec=metrics(rec), final6=metrics(fin), param=metrics(pm)))


def med_err(key, idx, subset):
    return float(np.median([abs(r[key][idx] - r["rec"][idx]) for r in subset]))


print(f"样本 {len(rows)}（健康 {sum(1 for r in rows if not r['bad'])} / 坏音 {sum(1 for r in rows if r['bad'])}）")
for label, subset in [("全部44", rows), ("38健康", [r for r in rows if not r["bad"]])]:
    print(f"\n=== {label}：对录音绝对误差中位数 ===")
    print(f"{'方案':10s} {'前4ms(dB)':>11s} {'前15ms(dB)':>12s} {'平坦度':>9s}")
    for key, name in [("final6", "final6"), ("param", "参数化")]:
        print(f"{name:10s} {med_err(key,0,subset):11.2f} {med_err(key,1,subset):12.2f} {med_err(key,2,subset):9.4f}")
# V2.0 is not among the three files; use the recording itself as the baseline reference (the value in my report)
    print(f"{'V2.0报告值':10s} {7.57:11.2f} {2.16:12.2f} {0.1089:9.4f}")

print("\n=== 我报告 6.2 节里其余候选（口径相同，供横比参考）===")
print("短残差试验  2.66  1.08  0.0783")
print("方案6       2.43  0.92  0.0295  (指标最好但被我否决)")
print("纯包络候选  2.72  1.14  0.1091")
json.dump(rows, open(f"{cfg.DATA}/trio_score.json", "w"), indent=2)
