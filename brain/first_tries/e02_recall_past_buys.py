from shared import *
import itertools, xgboost as xgb
X=np.stack([*[fac[...,k] for k in range(4)],atrp,extra["pullback"],extra["busier"],np.repeat(H["health"].to_numpy()[:,None],C.shape[1],1)],-1)/100
def wf(E,h,feat,k,pool,cap=3,recent=None):
    """walk forward kNN: predicted mean clipped excess of neighbours"""
    P=np.full(C.shape,np.nan); mx=[];my=[];mj=[];md=[];nxt=0;use=list(ALLR)
    for d in R:
        while use[nxt]<d and use[nxt]+h<=d:
            t=use[nxt];nxt+=1; ok=np.isfinite(E[t])&np.isfinite(X[t]).all(-1)&(plain[t]>=pool)
            mx.append(X[t][ok][:,feat]);my.append(E[t][ok]);mj.append(np.flatnonzero(ok));md.append(np.full(ok.sum(),t))
        if len(my)<52: continue
        A=np.concatenate(mx);y=np.concatenate(my);J=np.concatenate(mj)
        if recent: q=np.concatenate(md)>=d-recent; A,y,J=A[q],y[q],J[q]
        y=(y>0).astype(float)
        for j in np.flatnonzero(plain[d]>=75):
            D=((A-X[d,j,feat])**2).sum(1); o=np.argpartition(D,min(4*k,len(D)-1))[:4*k]; o=o[np.argsort(D[o])]
            c={};sel=[]
            for i in o:
                if c.get(J[i],0)<cap: c[J[i]]=c.get(J[i],0)+1; sel.append(i)
                if len(sel)==k: break
            P[d,j]=y[sel].mean()
    return P
def judge(P,name):
    out=[]
    for n in (20,60):
        ics=[];bad=[];good=[]
        for d in R:
            q=np.isfinite(P[d])&np.isfinite(E[n][d])
            if q.sum()<10: continue
            p,e=P[d][q],E[n][d][q]
            if np.std(p)>0: ics.append((d,np.corrcoef(rankdata(p),rankdata(e))[0,1]))
            c=np.quantile(p,.2); bad.append(e[p<=c].mean()); good.append(e[p>c].mean())
        i=np.array([x[1] for x in ics]); half=np.array([x[0] for x in ics])<np.median(R)
        out.append(f"h{n}: IC {i.mean():+.3f} ({i[half].mean():+.3f},{i[~half].mean():+.3f}) worst fifth {np.mean(bad):+.4f} rest {np.mean(good):+.4f}")
    print(f"{name:42s}"," | ".join(out),flush=True)
E={n:ex(n) for n in (20,60)}
allf=[0,1,2,3,4,5,6,7]
if __name__=="__main__":
    for h in (20,60):
        for nm,feat in {"factors":[0,1,2,3],"factors+vol+health":[0,1,2,3,4,7],"all":allf,"vol,runup,health":[4,5,7]}.items():
            for pool in (75,):
                judge(wf(E[h],h,feat,50,pool),f"kNN h={h} {nm} pool>={pool}")
    judge(wf(E[60],60,[0,1,2,3,4,7],150,75,cap=5),"kNN h=60 k=150")
    judge(wf(E[60],60,[0,1,2,3,4,7],50,75,recent=504),"kNN h=60 last 2 years")
