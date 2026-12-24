# Created by Zehui Wu (吴泽荟) on 2026/12/18.

import config as cfg  # centralized paths (env: ARP_REC_ROOT / ARP_KIT_CLEAN / ARP_WORK)
import wave, numpy as np, os

def read24(path):
    w=wave.open(path,'rb'); sr=w.getframerate(); ch=w.getnchannels(); raw=w.readframes(w.getnframes()); w.close()
    a=np.frombuffer(raw,dtype=np.uint8).reshape(-1,3).astype(np.int64)
    v=a[:,0]|(a[:,1]<<8)|(a[:,2]<<16)
    v=np.where(v&0x800000,v-0x1000000,v).astype(np.float64)/8388608.0
    return v.reshape(-1,ch),sr

def write24(x,sr,path):
    x=np.clip(x,-1,1)
    q=(x*8388607).astype(np.int32)&0xFFFFFF
    b=np.empty(len(x)*3,dtype=np.uint8)
    b[0::3]=(q&0xFF).astype(np.uint8); b[1::3]=((q>>8)&0xFF).astype(np.uint8); b[2::3]=((q>>16)&0xFF).astype(np.uint8)
    w=wave.open(path,'wb'); w.setnchannels(1); w.setsampwidth(3); w.setframerate(sr); w.writeframes(b.tobytes()); w.close()

REC=cfg.STAGE3 + "/"
dur=3.0
for tag,v20tag in [("s1","s1_a3_220"),("s4","s4_A2_110")]:
    segs=[]
# Real-instrument take 1
    d,sr=read24(f"{REC}pipa01_{tag}_open_tan_medium_01.wav"); x=d[:,0]
    pk=np.abs(x).max(); x=x/pk*0.7
# Start slightly before the onset
    hop=int(sr*0.001); e=np.sqrt((x[:len(x)//hop*hop].reshape(-1,hop)**2).mean(axis=1))
    on=np.where(e>e.max()*0.03)[0][0]*0.001
    segs.append(x[int(max(0,on-0.05)*sr):int((on-0.05+dur)*sr)])
    # App
    d,sr=read24(f"{cfg.APP}/{v20tag}.wav"); x=d[:,0]
    segs.append(x[:int(dur*sr)]/np.abs(x).max()*0.7)
    # V20
    d,sr=read24(f"{cfg.V20}/{v20tag}.wav"); x=d[:,0]
    segs.append(x[:int(dur*sr)]/np.abs(x).max()*0.7)
    gap=np.zeros(int(0.2*sr))
    out=segs[0]
    for s in segs[1:]: out=np.concatenate([out,gap,s])
    path=f"{cfg.WORK}/AB_{tag}_recording-app-measured-v20.wav"
    write24(out,sr,path)
    print("wrote",path,round(len(out)/sr,1),"s  段顺序: 0-3录音 / 3.2-6.2 App / 6.4-9.4 V2.0")
