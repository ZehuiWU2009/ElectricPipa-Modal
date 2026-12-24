# Created by Zehui Wu (吴泽荟) on 2026/12/18.

import config as cfg  # centralized paths (env: ARP_REC_ROOT / ARP_KIT_CLEAN / ARP_WORK)
import wave, numpy as np, os

def read24(path):
    w=wave.open(path,'rb'); sr=w.getframerate(); n=w.getnframes(); ch=w.getnchannels()
    raw=w.readframes(n); w.close()
    a=np.frombuffer(raw,dtype=np.uint8).reshape(-1,3).astype(np.int64)
    v=a[:,0]|(a[:,1]<<8)|(a[:,2]<<16)
    v=np.where(v&0x800000, v-0x1000000, v).astype(np.float64)/8388608.0
    return v.reshape(-1,ch), sr

def harmonic_peaks(x, sr, f0, t0=0.5, dur=1.0, K=12):
    seg=x[int(t0*sr):int((t0+dur)*sr)]
    N=1<<int(np.log2(len(seg)))
    sp=np.abs(np.fft.rfft(seg*np.hanning(len(seg)),n=N))/N*2
    f=np.fft.rfftfreq(N,1/sr)
    out=[]
    for k in range(1,K+1):
        fc=k*f0
        if fc>sr/2: break
        bw=min(fc*0.025, 30) # +/-2.5% narrow window
        m=(f>=fc-bw)&(f<=fc+bw)
        out.append(sp[m].max() if m.any() else 0)
    return np.array(out)

def decay_t(x, sr, ref=None):
    hop=int(sr*0.002)  # 2ms
    m=len(x)//hop
    e=np.sqrt((x[:m*hop].reshape(m,hop)**2).mean(axis=1))
    pk=e.max(); pki=e.argmax()
    thr=pk*0.01  # -40dB
    idx=np.where(e[pki:]<thr)[0]
    return (pki+idx[0])*0.002 if len(idx) else None, pk

def attack(x, sr):
# Time from 10% to 90% of peak
    w=x[:int(0.02*sr)]
    a=np.abs(w)
    if a.max()==0: return None
    lo=a.max()*0.1; hi=a.max()*0.9
    i10=np.where(a>=lo)[0]; i90=np.where(a>=hi)[0]
    if not len(i10) or not len(i90): return None
    return (i90[0]-i10[0])/sr*1000  # ms

strings=[("s4_A2_110",110.0),("s3_d3_147",146.83),("s2_e3_165",164.81),("s1_a3_220",220.0)]
print("口径: 双侧 velocity=0.62, 48kHz, 6s; 谐波取 0.5–1.5s 稳态窄窗(±2.5%)峰值, 衰减=-40dB, 起音=10%→90%")
for tag,f0 in strings:
    print(f"\n===== {tag} (f0={f0}) =====")
    for label,d in [("APP",cfg.APP),("V20",cfg.V20)]:
        data,sr=read24(f"{d}/{tag}.wav")
        left=data[:,0]
        hp=harmonic_peaks(left,sr,f0)
        ref=hp[0] if hp[0]>0 else 1
        rel=hp/ref
# List only harmonics with energy (dB relative to the fundamental)
        hstr=" ".join(f"{20*np.log10(r+1e-12):5.1f}" for r in rel[:8])
        dec,pk=decay_t(left,sr)
        atk=attack(left,sr)
        extra=""
        if data.shape[1]==2:
            corr=np.corrcoef(data[:int(sr),0],data[:int(sr),1])[0,1]
            lr=np.sqrt((data[:,1]**2).mean()/max((data[:,0]**2).mean(),1e-12))
            extra=f" L/R相关={corr:.3f} R/L={lr:.2f}"
        print(f" {label}: peak={pk:.3f} 衰减-40dB={dec:.2f}s 起音={atk:.2f}ms{extra}")
        print(f"      谐波1-8相对基频(dB): {hstr}")
