# Created by Zehui Wu (吴泽荟) on 2026/12/18.

import config as cfg  # centralized paths (env: ARP_REC_ROOT / ARP_KIT_CLEAN / ARP_WORK)
import wave, numpy as np, json

def read24(path):
    w=wave.open(path,'rb'); sr=w.getframerate(); ch=w.getnchannels(); raw=w.readframes(w.getnframes()); w.close()
    a=np.frombuffer(raw,dtype=np.uint8).reshape(-1,3).astype(np.int64)
    v=a[:,0]|(a[:,1]<<8)|(a[:,2]<<16)
    v=np.where(v&0x800000,v-0x1000000,v).astype(np.float64)/8388608.0
    return v.reshape(-1,ch),sr

def pcen(x,sr,f0,t0,t1,K=12):
    seg=x[int(t0*sr):int(t1*sr)]
    if len(seg)<100: return None
    N=1<<int(np.log2(len(seg)))
    sp=np.abs(np.fft.rfft(seg*np.hanning(len(seg)),n=N))/N*2
    f=np.fft.rfftfreq(N,1/sr)
    out=[]
    for k in range(1,K+1):
        fc=k*f0
        if fc>sr/2-100: break
        bw=min(fc*0.02,25)
        m=(f>=fc-bw)&(f<=fc+bw)
        out.append(sp[m].max() if m.any() else 0)
    return np.array(out)

def norm(v):
    m=v.max()
    return v/m if m>0 else v

def dist_db(a,b):
# Compare only harmonics with energy in both signals; dB difference after normalising to the strongest
    A=20*np.log10(a+1e-9); B=20*np.log10(b+1e-9)
    m=(a>a.max()*1e-3)|(b>b.max()*1e-3)
    return np.sqrt(np.mean((A[m]-B[m])**2))

fourway=cfg.REC_ROOT + "/compare/"
strings=[("s1",220.0),("s4",110.0)]
for tag,f0 in strings:
    print(f"\n========== {tag} f0={f0} ==========")
    d,sr=read24(fourway+f"{tag}_fourway_recording-old-waveguide-new-waveguide-modal.wav")
    x=d[:,0]
# Four segments, taking the 0.6-1.6 s steady state from each
    segs=[("录音",0.5,1.7),("旧波导",3.5,4.7),("新波导",6.5,7.7),("App实测",9.5,10.7)]
    ref=None
    rows=[]
    for lab,a,b in segs:
        h=pcen(x,sr,f0,a,b)
        rows.append((lab,h))
        if lab=="录音": ref=h
    # V20
    h20=pcen(read24(f"{cfg.V20}/{tag}_"+("a3_220" if tag=="s1" else "A2_110")+".wav")[0][:,0],sr,f0,0.5,1.7)
    rows.append(("V2.0",h20))

    for lab,h in rows:
        hn=norm(h)
        hstr=" ".join(f"{20*np.log10(v+1e-9):5.1f}" for v in hn[:8])
        print(f" {lab:8s} 谐波1-8(相对最强,dB): {hstr}")

    print(" --- 相对真实录音的谐波指纹距离 (dB, 越小越接近) ---")
    for lab,h in rows[1:]:
        print(f"  {lab:8s}: {dist_db(norm(h),norm(ref)):.2f} dB")
