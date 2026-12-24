# Created by Zehui Wu (吴泽荟) on 2026/12/18.

import config as cfg  # centralized paths (env: ARP_REC_ROOT / ARP_KIT_CLEAN / ARP_WORK)
exec(open('analyze2.py').read().split('REC=')[0]) # Reuse helper functions
import numpy as np
REC=cfg.STAGE3 + "/"
mapping={"s1":(220,210,235,"s1_a3_220"),"s4":(110,103,118,"s4_A2_110")}

def decay(x,sr):
    hop=int(sr*0.002); m=len(x)//hop
    e=np.sqrt((x[:m*hop].reshape(m,hop)**2).mean(axis=1))
    pk=e.max(); pki=e.argmax()
    out={}
    for db,thr in [(-20,0.1),(-40,0.01)]:
        idx=np.where(e[pki:]<pk*thr)[0]
        out[db]=(pki+idx[0])*0.002 if len(idx) else None
    return out

print("K=12 全谐波段距离 + 衰减对比（录音取3次中位）")
for tag,(f0nom,lo,hi,v20tag) in mapping.items():
    print(f"\n=== {tag} ===")
    refs=[]; decs=[]
    for t in [1,2,3]:
        d,sr=read24(f"{REC}pipa01_{tag}_open_tan_medium_{t:02d}.wav")
        x=d[:,0]; on=onset(x,sr); f0=self_f0(x,sr,lo,hi)
        refs.append(todb(harm(x,sr,f0,on+0.3,on+1.3,K=12)))
        decs.append(decay(x[int(on*sr):],sr))
    ref=np.mean(refs,axis=0)
    refdec={k:np.median([d[k] for d in decs if d[k]]) for k in [-20,-40]}
    d,sr=read24(f"{cfg.APP}/{v20tag}.wav"); x=d[:,0]
    ha=todb(harm(x,sr,self_f0(x,sr,lo,hi),0.4,1.4,K=12)); da=decay(x,sr)
    d2,sr2=read24(f"{cfg.V20}/{v20tag}.wav"); x2=d2[:,0]
    hv=todb(harm(x2,sr2,self_f0(x2,sr2,lo,hi),0.4,1.4,K=12)); dv=decay(x2,sr2)
    def dist(h):
        m=(ref>-30)|(h>-30)
        return np.sqrt(np.mean((ref[m]-h[m])**2))
    print(f" 距离录音K12: App={dist(ha):.2f}dB  V2.0={dist(hv):.2f}dB")
    print(f" 衰减-20dB: 录音={refdec[-20]:.2f}s App={da[-20]:.2f}s V2.0={dv[-20]:.2f}s")
    print(f" 衰减-40dB: 录音={refdec[-40]:.2f}s App={da[-40]:.2f}s V2.0={dv[-40]:.2f}s")
