from e06_seventeen_lessons import *
from learning.experiment import trade
names=list(traits); Z=np.stack([traits[n] for n in names],-1).astype(float)
def notebook(h=60,pool=65,lam=300,window=None,shuffle=None,use=None):
    """online ridge on yes/no traits. outcome: excess return after h sessions, clipped, relative to that week's candidates"""
    k=len(names); A=np.zeros((k,k)); b=np.zeros(k); hist=[]; nxt=0; B=np.full((len(days),k),np.nan); P=np.full(C.shape,np.nan); Eh=E[h] if h in E else ex(h)
    rng=np.random.default_rng(shuffle) if shuffle is not None else None
    for d in R:
        while W[nxt]<d and W[nxt]+h<=d:
            t=W[nxt]; nxt+=1; q=(plain[t]>=pool)&np.isfinite(Eh[t])
            if q.sum()<15: continue
            x=Z[t][q]; y=np.clip(Eh[t][q],-.4,.6); x=x-x.mean(0); y=y-y.mean()
            if rng is not None: y=rng.permutation(y)
            n=q.sum(); hist.append((x.T@x/n,x.T@y/n)); A+=hist[-1][0]; b+=hist[-1][1]
            if window and len(hist)>window: A-=hist[-1-window][0]; b-=hist[-1-window][1]
        if len(hist)<52: continue
        N=min(len(hist),window or 10**9); w=np.linalg.solve(A+lam/100*np.eye(k),b); B[d]=w
        q=plain[d]>=pool; P[d,q]=Z[d][q]@w-(Z[d][q]@w).mean()
    return P,B
def icb(P,n,lo=75):
    a=[np.corrcoef(rankdata(P[d][q]),rankdata(E[n][d][q]))[0,1] for d in R if (q:=np.isfinite(P[d])&np.isfinite(E[n][d])&(plain[d]>=lo)).sum()>10 and np.std(P[d][q])>0]; h=len(a)//2; return f"{np.mean(a):+.3f} ({np.mean(a[:h]):+.3f},{np.mean(a[h:]):+.3f})"
if __name__=="__main__":
    for h in (20,60):
        for lam in (100,1000):
            for wdw in (None,104):
                P,B=notebook(h,65,lam,wdw); print(h,lam,wdw,"IC inside BUY 20:",icb(P,20)," 60:",icb(P,60),"sd",np.nanstd(P).round(4),flush=True)
