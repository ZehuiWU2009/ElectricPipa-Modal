# Created by Zehui Wu (吴泽荟) on 2026/12/19.

import config as cfg  # centralized paths (env: ARP_REC_ROOT / ARP_KIT_CLEAN / ARP_WORK)
import wave, numpy as np, json, os
SR=48000
OUT=cfg.FINAL2 + "/"; os.makedirs(OUT,exist_ok=True)
def rd(p,ch=1):
    w=wave.open(p,'rb'); a=np.frombuffer(w.readframes(w.getnframes()),dtype=np.uint8).reshape(-1,3).astype(np.int64); w.close()
    v=a[:,0]|(a[:,1]<<8)|(a[:,2]<<16); v=np.where(v&0x800000,v-0x1000000,v).astype(np.float64)/8388608
    return v.reshape(-1,ch)
def wr(st,sr,p):
    x=np.clip(np.asarray(st).reshape(-1),-1,1); q=(x*8388607).astype(np.int64)&0xFFFFFF
    b=np.empty(q.size*3,dtype=np.uint8); b[0::3]=(q&0xFF).astype(np.uint8); b[1::3]=((q>>8)&0xFF).astype(np.uint8); b[2::3]=((q>>16)&0xFF).astype(np.uint8)
    w=wave.open(p,'wb'); w.setnchannels(2); w.setsampwidth(3); w.setframerate(sr); w.writeframes(b.tobytes()); w.close()
def rms(x): return np.sqrt((x**2).mean())

REC=cfg.STAGE3 + "/"
meta=json.load(open(f"{cfg.TRANSIENT}/meta.json"))
K=1.5
TARGET=0.025 # Unified steady-state RMS (0.4-0.8 s)
N=int(3*SR)
def align_by_steady(x):
    r=rms(x[int(0.4*SR):int(0.8*SR)])
    return x*TARGET/max(r,1e-12)

mapping={"s1":("s1_a3_220","一弦"),"s2":("s2_e3_165","二弦"),"s3":("s3_d3_147","三弦"),"s4":("s4_A2_110","四弦")}
for tag,(v20,label) in mapping.items():
    on=meta[tag]["onset"]
    rec=rd(f"{REC}pipa01_{tag}_open_tan_medium_01.wav",2)[:,0]
    v=rd(f"{cfg.V20_V10}/{v20}.wav")[:,0] # Default velocity I set: 1.0
    r=np.load(f"{cfg.TRANSIENT}/{tag}_residual.npy")[:,0]
    rec3=align_by_steady(rec[int(on*SR):int(on*SR)+N])
    v3=align_by_steady(v[:N])
    mix=v3.copy(); n=min(N,len(r)); mix[:n]+=K*r[:n]*1.6 # The residual is scaled by velocity=1 as well
    mix=align_by_steady(mix)
    seg=lambda s: np.stack([s,s],axis=1)
    gap=np.zeros((int(0.25*SR),2))
    wr(np.concatenate([seg(rec3),gap,seg(v3),gap,seg(mix)],axis=0),SR,
       f"{OUT}ABC_{tag}_recording-V2.0-v1.0-added-transient.wav")
    print(f"{label}: 稳态对齐RMS={rms(v3[int(0.4*SR):int(0.8*SR)]):.4f} V2.0峰={np.abs(v3).max():.3f}")
print("文件:",sorted(os.listdir(OUT)))
