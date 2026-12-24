# Created by Zehui Wu (吴泽荟) on 2026/12/19.

import config as cfg  # centralized paths (env: ARP_REC_ROOT / ARP_KIT_CLEAN / ARP_WORK)
import wave, numpy as np, json, os
from scipy.signal import find_peaks

SR=48000
OUT=cfg.BLEND + "/"
os.makedirs(OUT,exist_ok=True)
def read24(path):
    w=wave.open(path,'rb'); sr=w.getframerate(); ch=w.getnchannels(); raw=w.readframes(w.getnframes()); w.close()
    a=np.frombuffer(raw,dtype=np.uint8).reshape(-1,3).astype(np.int64)
    v=a[:,0]|(a[:,1]<<8)|(a[:,2]<<16); v=np.where(v&0x800000,v-0x1000000,v).astype(np.float64)/8388608.0
    return v.reshape(-1,ch),sr
def write24(st,sr,path):
    x=np.clip(np.asarray(st).reshape(-1),-1,1); q=(x*8388607).astype(np.int64)&0xFFFFFF
    b=np.empty(q.size*3,dtype=np.uint8); b[0::3]=(q&0xFF).astype(np.uint8); b[1::3]=((q>>8)&0xFF).astype(np.uint8); b[2::3]=((q>>16)&0xFF).astype(np.uint8)
    w=wave.open(path,'wb'); w.setnchannels(2); w.setsampwidth(3); w.setframerate(sr); w.writeframes(b.tobytes()); w.close()
def flatness(seg):
    N=1<<int(np.log2(len(seg))); sp=np.abs(np.fft.rfft(seg*np.hanning(len(seg)),n=N))+1e-12
    return np.exp(np.log(sp).mean())/sp.mean()
def sharp(x): # First 10 ms first-difference peak / overall peak
    return np.abs(np.diff(x[:int(0.01*SR)])).max()/np.abs(x).max()

mapping={"s1":"s1_a3_220","s4":"s4_A2_110"}
print("V2.0 稳态 peak 与 residual peak:")
for tag in mapping:
    v,_=read24(f"{cfg.V20}/{mapping[tag]}.wav")
    r=np.load(f"{cfg.TRANSIENT}/{tag}_residual.npy")
    print(f"  {tag}: v20peak={np.abs(v[:,0]).max():.4f} respk={np.abs(r).max():.4f}")

print("\n比例扫描（residual 乘系数 k，叠到 V2.0）:")
for tag in mapping:
    v,sr=read24(f"{cfg.V20}/{mapping[tag]}.wav"); base=v[:,0]
    r=np.load(f"{cfg.TRANSIENT}/{tag}_residual.npy")[:,0]
    L=len(base)
    print(f"\n  {tag}  (真实录音 sharp≈0.32起, 起音平坦度≈0.4)")
    print(f"  {'k':>5} {'sharp':>7} {'起音平坦':>8} {'稳态平坦':>8} {'前10ms峰':>9}")
    for k in [0,0.5,1.0,1.5,2.0,3.0]:
        mix=base.copy()
        n=min(L,len(r)); mix[:n]+=k*r[:n]
        pk=np.abs(mix).max()
        f_att=flatness(mix[:int(0.015*SR)]/max(np.abs(mix[:int(0.05*SR)]).max(),1e-9))
        f_sus=flatness(mix[int(0.3*SR):int(0.315*SR)])
        print(f"  {k:5.1f} {sharp(mix):7.3f} {f_att:8.3f} {f_sus:8.3f} {np.abs(mix[:int(0.01*SR)]).max():9.3f}")
