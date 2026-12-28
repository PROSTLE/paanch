from e06_seventeen_lessons import *
import warnings; warnings.filterwarnings("ignore")
N=20
X=np.concatenate([np.stack([fac[...,k] for k in range(4)]+[atrp,extra["pullback"],extra["busier"]],-1),np.repeat(H[["breadth","steadiness","independence"]].to_numpy()[:,None,:],C.shape[1],1)],-1)/100
buy=plain>=75
Rt=np.full(C.shape,np.nan)
for d in W:
    if d+N<len(days): Rt[d]=np.where(np.isfinite(plain[d]),C[d+N]/O[d+1]-1,np.nan)
vol=(atr/C)*np.sqrt(N)
def ranges(k=50,cap=2,learn=0.02,similar=True,scaled=False,feat=slice(None),level=.8):
    mx=[];my=[];mv=[];mj=[];nxt=0;lo=np.full(C.shape,np.nan);hi=lo.copy();a_lo=a_hi=(1-level)/2;tr=[];Q=[]
    for d in R:
        while W[nxt]<d and W[nxt]+N<=d:
            t=W[nxt];nxt+=1;q=buy[t]&np.isfinite(Rt[t])&np.isfinite(X[t]).all(-1)
            mx.append(X[t][q][:,feat]);my.append(Rt[t][q]);mv.append(vol[t][q]);mj.append(np.flatnonzero(q)+1000*(t//126))
            g=q&np.isfinite(lo[t])
            if g.any() and learn:
                a_lo=np.clip(a_lo+learn*((1-level)/2-(Rt[t][g]<lo[t][g]).mean()),.002,.35); a_hi=np.clip(a_hi+learn*((1-level)/2-(Rt[t][g]>hi[t][g]).mean()),.002,.35)
        if sum(map(len,my))<300: continue
        A=np.concatenate(mx);y=np.concatenate(my);J=np.concatenate(mj);v=np.concatenate(mv)
        for j in np.flatnonzero(buy[d]&np.isfinite(X[d]).all(-1)):
            if similar:
                D=((A-X[d,j,feat])**2).sum(1);o=np.argpartition(D,min(6*k,len(D)-1))[:6*k];o=o[np.argsort(D[o])];c={};s=[]
                for i in o:
                    if c.get(J[i],0)<cap:c[J[i]]=c.get(J[i],0)+1;s.append(i)
                    if len(s)==k:break
            else: s=slice(None)
            z=y[s]/v[s]*vol[d,j] if scaled else y[s]
            lo[d,j],hi[d,j]=np.quantile(z,[a_lo,1-a_hi])
        tr.append((d,a_lo,a_hi))
    return lo,hi,tr
def rep(n,r,level=.8):
    lo,hi,_=r;q=np.isfinite(lo)&np.isfinite(Rt);a=1-level;y,l,h=Rt[q],lo[q],hi[q];yr=np.array([days[d].year for d in np.nonzero(q)[0]]);IN=(y>=l)&(y<=h)
    W_=(h-l)+2/a*np.maximum(l-y,0)+2/a*np.maximum(y-h,0)
    print(f"{n:44s} covers {IN.mean():.1%} below {np.mean(y<l):.1%} above {np.mean(y>h):.1%} width {np.mean(h-l):.3f} winkler {W_.mean():.4f}  by year",{int(k):round(float(IN[yr==k].mean()),2) for k in np.unique(yr)},flush=True)
if __name__=="__main__":
    rep("all memories, no learning",ranges(similar=False,learn=0)); rep("all memories scaled by vol, no learning",ranges(similar=False,scaled=True,learn=0))
    rep("similar, no learning",ranges(learn=0)); rep("similar scaled, no learning",ranges(learn=0,scaled=True))
    for g in (.02,.05,.1): rep(f"similar, learning {g}",ranges(learn=g)); 
    rep("similar scaled, learning .05",ranges(learn=.05,scaled=True)); rep("all scaled, learning .05",ranges(learn=.05,scaled=True,similar=False))
    rep("similar on jumpiness+market, learning .05",ranges(learn=.05,feat=[4,7,8,9])); rep("same, scaled",ranges(learn=.05,feat=[4,7,8,9],scaled=True))
