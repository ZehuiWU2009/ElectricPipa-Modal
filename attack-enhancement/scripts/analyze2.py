# Created by Zehui Wu (吴泽荟) on 2026/12/18.

import config as cfg  # centralized paths (env: ARP_REC_ROOT / ARP_KIT_CLEAN / ARP_WORK)
import wave, numpy as np, glob, json

def read24(path):
    w=wave.open(path,'rb'); sr=w.getframerate(); ch=w.getnchannels(); n=w.getnframes()
    raw=w.readframes(n); w.close()
    a=np.frombuffer(raw,dtype=np.uint8).reshape(-1,3).astype(np.int64)
    v=a[:,0]|(a[:,1]<<8)|(a[:,2]<<16)
    v=np.where(v&0x800000,v-0x1000000,v).astype(np.float64)/8388608.0
    return v.reshape(-1,ch),sr

def onset(x,sr):
# First point above the -30 dBFS peak
    hop=int(sr*0.001); m=len(x)//hop
    e=np.sqrt((x[:m*hop].reshape(m,hop)**2).mean(axis=1))
    pk=e.max()
    idx=np.where(e>pk*0.03)[0]
    return idx[0]*0.001 if len(idx) else 0

def self_f0(x,sr,lo,hi):
# Autocorrelation peak within the lo-hi fundamental range
    seg=x[int(sr*0.4):int(sr*1.2)]
    seg=seg-seg.mean()
    N=1<<int(np.log2(len(seg)))
    sp=np.fft.rfft(seg*np.hanning(len(seg)),n=N)
    ac=np.fft.irfft(np.abs(sp)**2)
    lag=ac[1:len(ac)//2]
    f=sr/np.arange(1,len(lag)+1)
    m=(f>=lo)&(f<=hi)
    return f[m][np.argmax(lag[m])]

def harm(x,sr,f0,t0,t1,K=12):
    seg=x[int(t0*sr):int(t1*sr)]
    N=1<<int(np.log2(len(seg)))
    sp=np.abs(np.fft.rfft(seg*np.hanning(len(seg)),n=N))/N*2
    f=np.fft.rfftfreq(N,1/sr)
    out=[]
    for k in range(1,K+1):
        fc=k*f0
        if fc>sr/2-100: break
        bw=min(fc*0.02,30)
        mm=(f>=fc-bw)&(f<=fc+bw)
        out.append(sp[mm].max() if mm.any() else 0)
    return np.array(out)

def todb(v): return 20*np.log10(v/v.max()+1e-12)

REC=cfg.STAGE3 + "/"
mapping={"s1":(220,210,235,"s1_a3_220"),"s4":(110,103,118,"s4_A2_110")}
for tag,(f0nom,lo,hi,v20tag) in mapping.items():
    print(f"\n========== {tag} ==========")
    refs=[]
# Three real-instrument takes
    for t in [1,2,3]:
        d,sr=read24(f"{REC}pipa01_{tag}_open_tan_medium_{t:02d}.wav")
        x=d[:,0]
        on=onset(x,sr)
        f0=self_f0(x,sr,lo,hi)
        h=harm(x,sr,f0,on+0.3,on+1.3)
        refs.append((f0,todb(h)))
        print(f" 录音{t} on={on:.2f}s f0={f0:.2f}")
# Use the take closest to nominal pitch as the reference
    ref=min(refs,key=lambda r:abs(r[0]-f0nom))[1]
    rmsref=np.mean([r[1] for r in refs],axis=0)

    # App
    d,sr=read24(f"{cfg.APP}/{v20tag}.wav"); x=d[:,0]
    f0a=self_f0(x,sr,lo,hi); ha=todb(harm(x,sr,f0a,0.4,1.4))
    # V20
    d2,sr2=read24(f"{cfg.V20}/{v20tag}.wav"); x2=d2[:,0]
    f0v=self_f0(x2,sr2,lo,hi); hv=todb(harm(x2,sr2,f0v,0.4,1.4))
    print(f" App f0={f0a:.2f}  V2.0 f0={f0v:.2f}")
    print(" 谐波1-8 相对最强(dB), 每格 = 录音 / App / V2.0:")
    for k in range(8):
        print(f"  h{k+1}: {rmsref[k]:6.1f} / {ha[k]:6.1f} / {hv[k]:6.1f}")
    def dist(h):
        m=(rmsref>-35)|(h>-35)
        return np.sqrt(np.mean((rmsref[m]-h[m])**2))
    print(f" 距离录音(dB): App={dist(ha):.2f}  V2.0={dist(hv):.2f}")
