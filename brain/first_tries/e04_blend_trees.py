from shared import *
from learning.experiment import trade
G=np.load("G20.npy"); E={n:ex(n) for n in (20,60)}
def rk(a):
    o=np.full(a.shape,np.nan); q=np.isfinite(a); o[q]=rankdata(a[q])/q.sum()*100; return o
def ic(t,n):
    a=[np.corrcoef(rankdata(t[d][q]),rankdata(E[n][d][q]))[0,1] for d in R if (q:=np.isfinite(t[d])&np.isfinite(E[n][d])).sum()>50]; h=len(a)//2; return f"{np.mean(a):+.3f} ({np.mean(a[:h]):+.3f},{np.mean(a[h:]):+.3f})"
import pandas as pd
base=np.full(plain.shape,np.nan); base[R]=plain[R]
def blend(w):
    t=base.copy()
    for d in R:
        if np.isfinite(G[d]).sum()>50:
            q=np.isfinite(plain[d])&np.isfinite(G[d]); s=np.full(plain.shape[1],np.nan); s[q]=(1-w)*rk(np.where(q,plain[d],np.nan))[q]+w*rk(np.where(q,G[d],np.nan))[q]
            b=np.argsort(-s[q],kind="stable"); z=np.flatnonzero(q); t[d]=np.nan; t[d,z[b]]=np.sort(plain[d,q])[::-1]
    return t
for w in (0,.25,.5):
    t=blend(w); r=np.array([[x["return_per_year"],x["sharpe"],x["max_drawdown"]] for x in trade(t,cfg,market,F)])
    if w==0: b=r
    print(w,"IC20",ic(t,20),"IC60",ic(t,60),"median",np.median(r,0).round(3),"wins",(r>b).sum(0),flush=True)
