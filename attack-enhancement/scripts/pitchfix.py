# Created by Zehui Wu (吴泽荟) on 2026/12/19.

import config as cfg  # centralized paths (env: ARP_REC_ROOT / ARP_KIT_CLEAN / ARP_WORK)
import wave, numpy as np, json, os
SR=48000
OUT=cfg.FINAL3 + "/"; os.makedirs(OUT,exist_ok=True)
meta=json.load(open(f"{cfg.TRANSIENT}/meta.json"))
v20_f0={"s1":220.00,"s2":164.81,"s3":146.83,"s4":110.00}
REC=cfg.STAGE3 + "/"

def rd(p,ch=1):
    w=wave.open(p,'rb'); a=np.frombuffer(w.readframes(w.getnframes()),dtype=np.uint8).reshape(-1,3).astype(np.int64); w.close()
    v=a[:,0]|(a[:,1]<<8)|(a[:,2]<<16); return (np.where(v&0x800000,v-0x1000000,v).astype(np.float64)/8388608).reshape(-1,ch)
def wr(st,sr,p):
    x=np.clip(np.asarray(st).reshape(-1),-1,1); q=(x*8388607).astype(np.int64)&0xFFFFFF
    b=np.empty(q.size*3,dtype=np.uint8); b[0::3]=(q&0xFF).astype(np.uint8); b[1::3]=((q>>8)&0xFF).astype(np.uint8); b[2::3]=((q>>16)&0xFF).astype(np.uint8)
    w=wave.open(p,'wb'); w.setnchannels(2); w.setsampwidth(3); w.setframerate(sr); w.writeframes(b.tobytes()); w.close()
def rms(x): return np.sqrt((x**2).mean())
def align(x): return x*0.025/rms(x[int(0.4*SR):int(0.8*SR)])

def pitch_shift(x, ratio):
    """ratio=target_f0/source_f0. ratio<1 lowers pitch via time stretch."""
    n=int(len(x)/ratio)
    idx=np.arange(n)*ratio
    return np.interp(idx,np.arange(len(x)),x)

K=1.5; N=int(3*SR)
print("=== 残差重采样到 V2.0 音高后叠加 ===")
for tag in ["s1","s2","s3","s4"]:
    on=meta[tag]['onset']; ratio=v20_f0[tag]/meta[tag]['f0']
    rec=rd(f"{REC}pipa01_{tag}_open_tan_medium_01.wav",2)[:,0]
    vname={"s1":"s1_a3_220","s2":"s2_e3_165","s3":"s3_d3_147","s4":"s4_A2_110"}[tag]
    v=rd(f"{cfg.V20_V10}/{vname}.wav")[:,0]
    r=np.load(f"{cfg.TRANSIENT}/{tag}_residual.npy")
    rs=np.stack([pitch_shift(r[:,c],ratio) for c in range(2)],axis=1)
    rec3=align(rec[int(on*SR):int(on*SR)+N]); v3=align(v[:N])
    mix=v3.copy(); n=min(N,len(rs)); mix[:n]+=K*rs[:n,0]*1.6; mix=align(mix)
    seg=lambda s: np.stack([s,s],axis=1); gap=np.zeros((int(0.25*SR),2))
    wr(np.concatenate([seg(rec3),gap,seg(v3),gap,seg(mix)],axis=0),SR,
       f"{OUT}ABC_{tag}_recording-V2.0-pitch-aligned-added-transient.wav")
    print(f"  {tag}: 重采样比={ratio:.5f}  峰={np.abs(mix).max():.3f}")
print("文件:",sorted(os.listdir(OUT)))
