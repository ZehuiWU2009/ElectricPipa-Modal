# Created by Zehui Wu (吴泽荟) on 2026/12/19.

import config as cfg  # centralized paths (env: ARP_REC_ROOT / ARP_KIT_CLEAN / ARP_WORK)
import wave, numpy as np, json, os
SR=48000
OUT=cfg.FINAL + "/"; os.makedirs(OUT,exist_ok=True)
def read24(p):
    w=wave.open(p,'rb'); raw=w.readframes(w.getnframes()); w.close()
    a=np.frombuffer(raw,dtype=np.uint8).reshape(-1,3).astype(np.int64)
    v=a[:,0]|(a[:,1]<<8)|(a[:,2]<<16); v=np.where(v&0x800000,v-0x1000000,v).astype(np.float64)/8388608.0
    return v.reshape(-1,2)
def write24(st,sr,p):
    x=np.clip(np.asarray(st).reshape(-1),-1,1); q=(x*8388607).astype(np.int64)&0xFFFFFF
    b=np.empty(q.size*3,dtype=np.uint8); b[0::3]=(q&0xFF).astype(np.uint8); b[1::3]=((q>>8)&0xFF).astype(np.uint8); b[2::3]=((q>>16)&0xFF).astype(np.uint8)
    w=wave.open(p,'wb'); w.setnchannels(2); w.setsampwidth(3); w.setframerate(sr); w.writeframes(b.tobytes()); w.close()
def rms(x): return np.sqrt((x**2).mean())
def tr(x): return rms(x[:int(0.02*SR)])/rms(x[int(0.4*SR):int(0.8*SR)]) # Level-independent
def peaknorm(x,t=0.6): return x/max(np.abs(x).max(),1e-9)*t

REC=cfg.STAGE3 + "/"
K=1.5
meta=json.load(open(f"{cfg.TRANSIENT}/meta.json"))
mapping={"s1":("s1_a3_220","一弦220Hz"),"s2":("s2_e3_165","二弦165Hz"),"s3":("s3_d3_147","三弦147Hz"),"s4":("s4_A2_110","四弦110Hz")}
N=int(3*SR)
print("残差按原始录音尺度直接叠加（App 口径），指标为电平无关的瞬态能量比:")
for tag,(v20,label) in mapping.items():
    on=meta[tag]["onset"]
    rec=read24(f"{REC}pipa01_{tag}_open_tan_medium_01.wav")[:,0]
    v=read24(f"{cfg.V20}/{v20}.wav")[:,0]
    r=np.load(f"{cfg.TRANSIENT}/{tag}_residual.npy")[:,0]
    rec3=rec[int(on*SR):int(on*SR)+N]
    v3=v[:N]
    mix=v3.copy(); n=min(N,len(r)); mix[:n]+=K*r[:n] # Add at the original scale
    print(f"  {label}: 录音={tr(rec3):.2f}  V2.0={tr(v3):.2f}  加瞬态={tr(mix):.2f}")
    seg=lambda s: np.stack([peaknorm(s),peaknorm(s)],axis=1)
    gap=np.zeros((int(0.25*SR),2))
    write24(np.concatenate([seg(rec3),gap,seg(v3),gap,seg(mix)],axis=0),SR,
            f"{OUT}ABC_{tag}_recording-V2.0-added-transient.wav")
# Also render a K=2.0 version of the first string for an intensity comparison
tag="s1"; v20="s1_a3_220"; on=meta[tag]["onset"]
rec=read24(f"{REC}pipa01_{tag}_open_tan_medium_01.wav")[:,0]
v=read24(f"{cfg.V20}/{v20}.wav")[:,0]
r=np.load(f"{cfg.TRANSIENT}/{tag}_residual.npy")[:,0]
rec3=rec[int(on*SR):int(on*SR)+N]; v3=v[:N]
mix=v3.copy(); mix[:len(r)]+=2.0*r
seg=lambda s: np.stack([peaknorm(s),peaknorm(s)],axis=1); gap=np.zeros((int(0.25*SR),2))
write24(np.concatenate([seg(rec3),gap,seg(v3),gap,seg(mix)],axis=0),SR,f"{OUT}ABC_s1_K20_recording-V2.0-added-transient-strong.wav")
print("\n最终文件:"); [print(" ",f) for f in sorted(os.listdir(OUT)) if f.startswith("ABC")]
