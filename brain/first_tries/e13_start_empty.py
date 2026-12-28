from shared import *
from learning.experiment import trade
from scipy.spatial import cKDTree
import warnings; warnings.filterwarnings("ignore")
N=20;E=ex(N);W=list(ALLR)
def scratch(k=400,use=(0,1,2,3),early=False,shuffle=None,clip=.3,x=None):
    X=(fac if x is None else x)[...,list(use)]/100;P=np.full(C.shape,np.nan);mx=[];my=[];nxt=0;wk=W if early else list(R);rng=np.random.default_rng(shuffle) if shuffle is not None else None
    for d in R:
        while wk[nxt]<d and wk[nxt]+N<=d:
            t=wk[nxt];nxt+=1;q=np.isfinite(E[t])&np.isfinite(X[t]).all(-1);y=np.clip(E[t][q],-clip,clip)
            mx.append(X[t][q]);my.append(rng.permutation(y) if rng is not None else y)
        q=np.isfinite(plain[d])&np.isfinite(X[d]).all(-1)
        if len(my)<4: P[d,q]=0;continue
        A=np.concatenate(mx);y=np.concatenate(my);kk=min(k,len(y)//4);_,i=cKDTree(A).query(X[d][q],kk,workers=2);P[d,q]=y[i].mean(1)
    return P
def ic(t,n=E,by=False):
    a=[(d,np.corrcoef(rankdata(t[d][q]),rankdata(n[d][q]))[0,1]) for d in R if (q:=np.isfinite(t[d])&np.isfinite(n[d])).sum()>50 and np.std(t[d][q])>0]
    y=np.array([days[d].year for d,_ in a]);v=np.array([z for _,z in a]);return f"{v.mean():+.3f} "+str({int(k):round(float(v[y==k].mean()),3) for k in np.unique(y)})
def table(P,mix=0):
    t=np.full(plain.shape,np.nan)
    for d in R:
        q=np.isfinite(plain[d]);z=np.flatnonzero(q);p=np.nan_to_num(P[d][q]);s=rankdata(p)+1e-6*rankdata(plain[d][q]) if mix==0 else (1-mix)*rankdata(p)+mix*rankdata(plain[d][q])
        o=np.argsort(-s,kind="stable");t[d,z[o]]=np.sort(plain[d][q])[::-1]
    return t
def go(t): return np.array([[x["return_per_year"],x["sharpe"],x["max_drawdown"]] for x in trade(t,cfg,market,F)])
if __name__=="__main__":
    b=np.full(plain.shape,np.nan);b[R]=plain[R];br=go(b);print("Paanch IC",ic(plain),np.median(br,0).round(3))
    for nm,a in {"k=200":dict(k=200),"k=400":dict(k=400),"k=1000":dict(k=1000),"k=400 early":dict(k=400,early=True),"scrambled":dict(k=400,shuffle=1)}.items():
        P=scratch(**a);r=go(table(P));print(f"{nm:14s} IC",ic(P),"| median",np.median(r,0).round(3),"wins",(r>br).sum(0),flush=True)
