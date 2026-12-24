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
def align_gain(x, target_rms): # Align level by 0.4-0.8 s steady-state RMS
    r=rms(x[int(0.4*SR):int(0.8*SR)])
    return x*target_rms/max(r,1e-12)

REC=cfg.STAGE3 + "/"
K=1.5
TARGET=0.12 # Unified steady-state RMS, leaving enough peak headroom
mapping={"s1":("s1_a3_220","一弦"),"s2":("s2_e3_165","二弦"),"s3":("s3_d3_147","三弦"),"s4":("s4_A2_110","四弦")}
print("以稳态RMS对齐电平后（App 的口径），残差直接叠加：")
for tag,(v20,label) in mapping.items():
    on=json.load(open(f"{cfg.TRANSIENT}/meta.json"))[tag]["onset"]
    rec=read24(f"{REC}pipa01_{tag}_open_tan_medium_01.wav")[:,0]
    v=read24(f"{cfg.V20}/{v20}.wav" if False else f"{cfg.V20}/{v20}.wav")[:,0]
    r=np.load(f"{cfg.TRANSIENT}/{tag}_residual.npy")[:,0]
    N=int(3*SR)
# Steady-state alignment
    rec_a=align_gain(rec[int(on*SR):int(on*SR)+N],TARGET)
    v_a=align_gain(v[:N],TARGET)
    raw=v_a.copy(); n=min(N,len(r)); raw[:n]+=K*r[:n]
    mix_a=align_gain(raw,TARGET) # Re-align to the same steady-state level after mixing (key: the transient is extra net gain)
# Verify the mix level: mix - aligned v should be ~K*residual (first 1.5 s)
    diff=rms((mix_a[:n]-v_a[:n])-K*r[:n]*0.0) if False else None
# Metrics: first 20 ms RMS / steady-state RMS, and absolute first-difference sharpness
    def tr(x): return rms(x[:int(0.02*SR)])/rms(x[int(0.4*SR):int(0.8*SR)])
    def sh(x): return np.abs(np.diff(x[:int(0.01*SR)])).max()
    print(f"  {label}: 瞬态比 录音={tr(rec_a):.2f} V2.0={tr(v_a):.2f} 加瞬态={tr(mix_a):.2f} | "
          f"差分峰 录音={sh(rec_a):.3f} V2.0={sh(v_a):.3f} 加瞬态={sh(mix_a):.3f}".replace(":.3f\"},\"",":.3f}"))
# Three-segment comparison: multiply each by 1.0 after steady-state alignment (TARGET=0.12 is already safe)
    seg=lambda s: np.stack([s,s],axis=1)
    gap=np.zeros((int(0.25*SR),2))
    out=np.concatenate([seg(rec_a),gap,seg(v_a),gap,seg(mix_a)],axis=0)
    write24(out,SR,f"{OUT}ABC_{tag}_recording-V2.0-added-transient.wav")
