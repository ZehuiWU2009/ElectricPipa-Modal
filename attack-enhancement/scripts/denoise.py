# Created by Zehui Wu (吴泽荟) on 2026/12/19.

import config as cfg  # centralized paths (env: ARP_REC_ROOT / ARP_KIT_CLEAN / ARP_WORK)
import numpy as np, wave, json
SR=48000
meta=json.load(open(f"{cfg.TRANSIENT}/meta.json"))
v20_f0={"s1":220.00,"s2":164.81,"s3":146.83,"s4":110.00}

def rd(p):
    w=wave.open(p,'rb'); a=np.frombuffer(w.readframes(w.getnframes()),dtype=np.uint8).reshape(-1,3).astype(np.int64); w.close()
    v=a[:,0]|(a[:,1]<<8)|(a[:,2]<<16); return np.where(v&0x800000,v-0x1000000,v).astype(np.float64)/8388608

def wr(st,sr,p):
    x=np.clip(np.asarray(st).reshape(-1),-1,1); q=(x*8388607).astype(np.int64)&0xFFFFFF
    b=np.empty(q.size*3,dtype=np.uint8); b[0::3]=(q&0xFF).astype(np.uint8); b[1::3]=((q>>8)&0xFF).astype(np.uint8); b[2::3]=((q>>16)&0xFF).astype(np.uint8)
    w=wave.open(p,'wb'); w.setnchannels(2); w.setsampwidth(3); w.setframerate(sr); w.writeframes(b.tobytes()); w.close()

def remove_harmonics(x, f0, n_harm=24, width_hz=25):
    """Zero out the bands around each harmonic of f0 in the frequency domain (notches), leaving only broadband noise; process in short windows to preserve local time resolution."""
    out=np.zeros_like(x)
    hop=2048; win=4096
    Nfft=4096
    freqs=np.fft.rfftfreq(Nfft,1/SR)
    notch=np.ones(len(freqs),dtype=bool)
    for k in range(1,n_harm+1):
        fc=k*f0
        if fc>SR/2: break
        notch &= np.abs(freqs-fc)>width_hz
    wnd=np.hanning(win)
    for s in range(0,len(x)-win+1,hop):
        seg=x[s:s+win]
        sp=np.fft.rfft(seg*wnd,n=Nfft)
        sp[~notch]=0
        out[s:s+win]+=np.fft.irfft(sp,n=Nfft)[:win]*wnd
# Normalise for overlapping window gain
    gain=np.zeros(len(x))
    for s in range(0,len(x)-win+1,hop): gain[s:s+win]+=wnd*wnd
    gain[gain<1e-6]=1
    return out/gain

print("=== 陷波滤除谐波后，残差音调占比 ===")
for tag in ["s1","s2","s3","s4"]:
    r=np.load(f"{cfg.TRANSIENT}/{tag}_residual.npy")
    filt=np.stack([remove_harmonics(r[:,c],v20_f0[tag]) for c in range(2)],axis=1)
    np.save(f"{cfg.TRANSIENT}/{tag}_noise.npy",filt.astype(np.float32))
    wr(filt/np.abs(filt).max(),SR,f"{cfg.TRANSIENT}/{tag}_noise.wav")
    seg=filt[:int(0.05*SR),0]
    Nfft=1<<16; sp=np.abs(np.fft.rfft(seg*np.hanning(len(seg)),n=Nfft)); f=np.fft.rfftfreq(Nfft,1/SR)
    tot=(sp**2).sum(); harm=0
    for k in range(1,20):
        fc=k*v20_f0[tag]
        if fc>20000: break
        m=(f>fc*0.97)&(f<fc*1.03); harm+=(sp[m]**2).sum()
    print(f"  {tag}: 谐波占比 {harm/tot:.1%}  峰值={np.abs(filt).max():.4f}")
