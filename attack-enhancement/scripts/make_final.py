# Created by Zehui Wu (吴泽荟) on 2026/12/19.

import config as cfg  # centralized paths (env: ARP_REC_ROOT / ARP_KIT_CLEAN / ARP_WORK)
import wave, numpy as np, os
SR=48000
OUT=cfg.FINAL + "/"; os.makedirs(OUT,exist_ok=True)
def read24(p):
    w=wave.open(p,'rb'); sr=w.getframerate(); raw=w.readframes(w.getnframes()); w.close()
    a=np.frombuffer(raw,dtype=np.uint8).reshape(-1,3).astype(np.int64)
    v=a[:,0]|(a[:,1]<<8)|(a[:,2]<<16); v=np.where(v&0x800000,v-0x1000000,v).astype(np.float64)/8388608.0
    return v.reshape(-1,2),sr
def write24(st,sr,p):
    x=np.clip(np.asarray(st).reshape(-1),-1,1); q=(x*8388607).astype(np.int64)&0xFFFFFF
    b=np.empty(q.size*3,dtype=np.uint8); b[0::3]=(q&0xFF).astype(np.uint8); b[1::3]=((q>>8)&0xFF).astype(np.uint8); b[2::3]=((q>>16)&0xFF).astype(np.uint8)
    w=wave.open(p,'wb'); w.setnchannels(2); w.setsampwidth(3); w.setframerate(sr); w.writeframes(b.tobytes()); w.close()
def onset(x):
    hop=48; e=np.sqrt((x[:len(x)//hop*hop].reshape(-1,hop)**2).mean(axis=1))
    return np.where(e>e.max()*0.05)[0][0]*0.001
def sharp(x): return np.abs(np.diff(x[:int(0.01*SR)])).max()/np.abs(x).max()
def trans_ratio(x,on):
    a=x[int(on*SR):]; 
    return np.sqrt((a[:int(0.02*SR)]**2).mean())/max(np.sqrt((a[int(0.4*SR):int(0.8*SR)]**2).mean()),1e-12)

REC=cfg.STAGE3 + "/"
K=1.5
mapping={"s1":("s1_a3_220","一弦 220Hz"),"s2":("s2_e3_165","二弦 165Hz"),"s3":("s3_d3_147","三弦 147Hz"),"s4":("s4_A2_110","四弦 110Hz")}
dur=3.0
for tag,(v20,label) in mapping.items():
# Real-instrument recording
    d,sr=read24(f"{REC}pipa01_{tag}_open_tan_medium_01.wav"); x=d[:,0]
    on=onset(x); seg_rec=x[int(max(0,on-0.02)*SR):int((on-0.02+dur)*SR)]
    seg_rec=seg_rec/max(np.abs(seg_rec).max(),1e-9)*0.6
# Original V2.0 (mono -> stereo)
    v,_=read24(f"{cfg.V20}/{v20}.wav"); vb=v[:int(dur*SR),0]
    vb=vb/max(np.abs(vb).max(),1e-9)*0.6
# V2.0 + transient
    r=np.load(f"{cfg.TRANSIENT}/{tag}_residual.npy")
    mix=np.stack([vb,vb],axis=1).copy()
    n=min(len(mix),len(r)); mix[:n]+=K*r[:n]
    mix=np.clip(mix/max(np.abs(mix).max(),1e-9)*0.6,-1,1)
# Concatenate the three segments with 0.25 s of silence between them
    gap=np.zeros((int(0.25*SR),2))
    A=np.stack([seg_rec,seg_rec],axis=1)
    B=np.stack([vb,vb],axis=1)
    out=np.concatenate([A,gap,B,gap,mix],axis=0)
    p=f"{OUT}AB_{tag}_recording-V2.0-v2.0-added-transient.wav"; write24(out,sr,p)
# Metrics
    r0=np.load(f"{cfg.TRANSIENT}/{tag}_residual.npy")[:,0]
    print(f"{label}: 录音sharp={sharp(x[int(on*SR):]):.3f} V2.0={sharp(vb):.3f} "
          f"加瞬态={sharp(mix[:,0]):.3f} | 瞬态能量比(录音/残差)={trans_ratio(x,on):.1f}/{trans_ratio(r0,0):.1f} "
          f"→ {round(len(out)/SR,1)}s")
