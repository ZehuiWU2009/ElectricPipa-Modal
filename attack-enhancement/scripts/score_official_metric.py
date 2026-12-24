# Created by Zehui Wu (吴泽荟) on 2026/12/19.

import config as cfg  # centralized paths (env: ARP_REC_ROOT / ARP_KIT_CLEAN / ARP_WORK)
"""
按我拟合报告 6.1 节的口径，给 final6 / V2.0 打分，与我报告第 6.2 节的表格直接可比。
口径：
  - onset_ratio(t) = 20*log10( RMS[0:t ms] / RMS[50:150ms] )
  - 频谱平坦度：前 15ms 单声道加 Hann 窗、去直流，幅度谱几何均值/算术均值
  - 逐位置对实录取绝对误差，44 项取中位数
final6 文件结构：3s 录音 + 0.25s 静音 + 3s final6（48kHz/24bit/stereo）
"""
import wave, glob, json, numpy as np, os

SR = 48000
MAN = json.load(open(f"{cfg.ALL_NOTES}/manifest.json"))
V20 = cfg.V20_ALL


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


rows = []
for e in MAN:
    f = f"{cfg.ALL_NOTES}/{e['out']}"
    if not os.path.exists(f):
        continue
    z = rd24(f)
    rec = z[:3 * SR, 0]
    fin = z[int(3.25 * SR):, 0]
    tag, pos = e['string'], e['pos']
# Original V2.0 render: fret snapped according to the manifest
    v20 = rd24(f'{V20}/{tag}_f{e["fret"]}.wav')[:, 0]
# In my reporting convention the pre-onset should already be aligned to the recording start; V2.0 plucks from frame 0.
    rec_r4, rec_r15 = ratio_db(rec, 4), ratio_db(rec, 15)
    fin_r4, fin_r15 = ratio_db(fin, 4), ratio_db(fin, 15)
    v_r4, v_r15 = ratio_db(v20, 4), ratio_db(v20, 15)
    rec_f, fin_f, v_f = flatness(rec), flatness(fin), flatness(v20)
    rows.append(dict(string=tag, pos=pos, fret=e['fret'],
                     rec=(rec_r4, rec_r15, rec_f),
                     final6=(fin_r4, fin_r15, fin_f),
                     v20=(v_r4, v_r15, v_f)))


def med_err(key, idx):
    return float(np.median([abs(r[key][idx] - r['rec'][idx]) for r in rows]))


print(f'样本数 {len(rows)}（我报告为 44）')
print(f'{"方案":12s} {"前4ms误差":>10s} {"前15ms误差":>11s} {"平坦度误差":>11s}')
for key, name in [('v20', 'V2.0 我的报告测得'), ('final6', 'final6')]:
    print(f'{name:12s} {med_err(key,0):10.2f} {med_err(key,1):11.2f} {med_err(key,2):11.4f}')
print()
print('我报告第 6.2 节对照：')
print(f'{"2.0.0 B版":12s} {7.57:10.2f} {2.16:11.2f} {0.1089:11.4f}')
print(f'{"短残差试验":12s} {2.66:10.2f} {1.08:11.2f} {0.0783:11.4f}')
print(f'{"方案6":12s} {2.43:10.2f} {0.92:11.2f} {0.0295:11.4f}')
print(f'{"纯包络候选":12s} {2.72:10.2f} {1.14:11.2f} {0.1091:11.4f}')
json.dump(rows, open(f"{cfg.DATA}/official_score.json", 'w'), indent=2)
