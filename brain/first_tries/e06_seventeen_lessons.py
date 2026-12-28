from shared import *
import json
E={n:ex(n) for n in (20,60)}
meta=json.load(open(UPCREST/"data"/"processed"/"universe_meta.json"))
sec=np.array([meta.get(t,{}).get("sector","") or "?" for t in market.close.columns]); print("sector known",(sec!="?").mean().round(2))
buy=plain>=75
W=list(ALLR)
stop=np.zeros(C.shape,bool); fresh=np.zeros(C.shape); streak=np.zeros(C.shape[1])
# recently failed: a BUY signal in this stock 60..250 sessions ago whose next 60 sessions trailed the average by >10%, known now
fail=np.zeros(C.shape,bool); won=fail.copy()
for i,d in enumerate(W):
    streak=np.where(buy[d],streak+1,0); fresh[d]=streak
    past=[t for t in W[max(0,i-52):i] if t+60<=d]
    if past:
        e=np.where(buy[past],E[60][past],np.nan); 
        with np.errstate(all="ignore"): m=np.nanmean(e,0)
        fail[d]=m<-.05; won[d]=m>.05
r1=100-extra["pullback"]
secshare=np.full(C.shape,np.nan); secmom=np.full(C.shape,np.nan)
for d in W:
    b=buy[d]; s=pd.Series(b[U[d]]*1.0).groupby(sec[U[d]]); share=s.sum()/max(b.sum(),1); secshare[d]=pd.Series(sec).map(share)
    mm=pd.Series(fac[d,:,0][U[d]]).groupby(sec[U[d]]).mean(); secmom[d]=pd.Series(sec).map(mm)
traits={"jumpy (top fifth range)":atrp>80,"calm (bottom fifth)":atrp<20,"ran up last month (top fifth)":r1>80,"dipped last month (bottom third)":r1<33,
"trading busier (top fifth)":extra["busier"]>80,"trading drying up":extra["busier"]<20,"failed us before":fail,"won for us before":won,"new BUY (first 4 weeks)":fresh<=4,"old BUY (over 26 weeks)":fresh>26,
"weak near-high":fac[...,1]<60,"weak conviction":fac[...,3]<60,"weak smoothness":fac[...,2]<60,"weak momentum":fac[...,0]<70,"crowded sector (>25% of BUYs)":secshare>.25,"strong sector":secmom>65,"weak sector":secmom<45}
if __name__=="__main__":
  for name,T in traits.items():
    out=[]
    for n in (20,60):
        z=[]
        for d in R:
            q=buy[d]&np.isfinite(E[n][d]); a=q&T[d]; b=q&~T[d]
            if a.sum()>=3 and b.sum()>=3: z.append((d,E[n][d][a].mean()-E[n][d][b].mean()))
        z=np.array(z); half=z[:,0]<np.median(R); s=z[:,1]; t=s[::n//5].mean()/s[::n//5].std()*np.sqrt(len(s[::n//5]))
        out.append(f"{s.mean()*100:+.2f} ({s[half].mean()*100:+.2f},{s[~half].mean()*100:+.2f}) t={t:+.1f} n={len(s)}")
    print(f"{name:34s}"," | ".join(out))
