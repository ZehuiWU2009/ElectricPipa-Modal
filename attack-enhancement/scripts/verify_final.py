# Created by Zehui Wu (吴泽荟) on 2026/12/19.

import config as cfg  # centralized paths (env: ARP_REC_ROOT / ARP_KIT_CLEAN / ARP_WORK)
import wave, numpy as np, json, os
SR=48000
OUT=cfg.FINAL + "/"; os.makedirs(OUT,exist_ok=True)
meta=json.load(open(f"{cfg.TRANSIENT}/meta.json"))
def read24(p):
    w=wave.open(p,'rb'); raw=w.readframes(w.getnframes()); w.close()
    a=np.frombuffer(raw,dtype=np.uint8).reshape(-1,3).astype(np.int64)
    v=a[:,0]|(a[:,1]<<8)|(a[:,2]<<16); v=np.where(v&0x800000,v-0x1000000,v).astype(np.float64)/8388608.0
    return v.reshape(-1,2)
def write24(st,sr,p):
    x=np.clip(np.asarray(st).reshape(-1),-1,1); q=(x*8388607).astype(np.int64)&0xFFFFFF
    b=np.empty(q.size*3,dtype=np.uint8); b[0::3]=(q&0xFF).astype(np.uint8); b[1::3]=((q>>8)&0xFF).astype(np.uint8); b[2::3]=((q>>16)&0xFF).astype(np.uint8)
    w=wave.open(p,'wb'); w.setnchannels(2); w.setsampwidth(3); w.setframerate(sr); w.writeframes(b.tobytes()); w.close()
def norm3(x): # Align the onset, take 3 s, peak-normalise to 1 (unified convention)
    x=x/max(np.abs(x).max(),1e-9)
    return x[:int(3*SR)]
def sharp(x): return np.abs(np.diff(x[:int(0.01*SR)])).max()
def flat(seg):
    N=1<<int(np.log2(len(seg))); sp=np.abs(np.fft.rfft(seg*np.hanning(len(seg)),n=N))+1e-12
    return np.exp(np.log(sp).mean())/sp.mean()
def trans_ratio(x): # First 20 ms RMS / 0.4-0.8 s RMS
    return np.sqrt((x[:int(0.02*SR)]**2).mean())/max(np.sqrt((x[int(0.4*SR):int(0.8*SR)]**2).mean()),1e-12)

REC=cfg.STAGE3 + "/"
K=1.5
mapping={"s1":("s1_a3_220","一弦220Hz"),"s2":("s2_e3_165","二弦165Hz"),"s3":("s3_d3_147","三弦147Hz"),"s4":("s4_A2_110","四弦110Hz")}
rows=[]
for tag,(v20,label) in mapping.items():
    on=meta[tag]["onset"]
    rec=read24(f"{REC}pipa01_{tag}_open_tan_medium_01.wav")[:,0]
    rec3=norm3(rec[int(on*SR):]) # Recording: take 3 s from the onset
    v=read24(f"{cfg.V20}/{v20}.wav")[:,0]
    v3=norm3(v) # V2.0: onset at 0
    r=np.load(f"{cfg.TRANSIENT}/{tag}_residual.npy")[:,0]
    raw_mix=v3.copy()
    n=min(len(v3),len(r)); raw_mix[:n]+=K*r[:n] # The residual covers only the first 1.5 s
    mix3=norm3(raw_mix)
# Measure with the unified convention (all peak-normalised to 1)
    stats={n:dict(sharp=sharp(s),flat=flat(s[:int(0.015*SR)]),tr=trans_ratio(s)) for n,s in [("录音",rec3),("V2.0",v3),("加瞬态",mix3)]}
    rows.append((tag,label,stats))
    print(f"\n{label}  (三信号均: 起音对齐+3秒窗+峰值归一=1)")
    print(f"  {'':8} {'锐度':>8} {'起音平坦度':>10} {'瞬态能量比':>10}")
    for n in ["录音","V2.0","加瞬态"]:
        s=stats[n]; print(f"  {n:8} {s['sharp']:8.3f} {s['flat']:10.3f} {s['tr']:10.2f}")
# Generate a listenable three-segment comparison (each normalised to 0.6, with 0.25 s of silence between segments)
    seg=lambda s: np.stack([s*0.6,s*0.6],axis=1)
    gap=np.zeros((int(0.25*SR),2))
    out=np.concatenate([seg(rec3),gap,seg(v3),gap,seg(mix3)],axis=0)
    write24(out,SR,f"{OUT}ABC_{tag}_recording-V2.0-added-transient.wav")
json.dump({t:{"label":l,"stats":s} for t,l,s in rows},open(f"{OUT}stats.json","w"),indent=2,ensure_ascii=False)
print("\n文件:", sorted(os.listdir(OUT)))
