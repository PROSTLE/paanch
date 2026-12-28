from e13_start_empty import *
from paanch import engine, evaluate
from multiprocessing import Pool
def frac(f=.02,least=100,shuffle=None,use=(0,1,2,3)):
    X=fac[...,list(use)]/100;P=np.full(C.shape,np.nan);mx=[];my=[];nxt=0;wk=list(R);rng=np.random.default_rng(shuffle) if shuffle is not None else None
    for d in R:
        while wk[nxt]<d and wk[nxt]+N<=d:
            t=wk[nxt];nxt+=1;q=np.isfinite(E[t])&np.isfinite(X[t]).all(-1);y=np.clip(E[t][q],-.3,.3)
            mx.append(X[t][q]);my.append(rng.permutation(y) if rng is not None else y)
        q=np.isfinite(plain[d])&np.isfinite(X[d]).all(-1)
        if len(my)<4: P[d,q]=0;continue
        A=np.concatenate(mx);y=np.concatenate(my);k=max(least,int(f*len(y)));_,i=cKDTree(A).query(X[d][q],k);P[d,q]=y[i].mean(1)
    return P
def one_(t):
    r=engine.run(market,{**F,"momentum":pd.DataFrame(t,market.close.index,market.close.columns)},replace(cfg,factors=("momentum",)),cfg.dev_start,cfg.dev_end);e=evaluate.summary(r.equity,r.trades);return e["return_per_year"],e["sharpe"],e["max_drawdown"]
from dataclasses import replace
def grade(P,d):
    q=np.isfinite(P[d])&np.isfinite(E[d]); return np.corrcoef(rankdata(P[d][q]),rankdata(E[d][q]))[0,1] if np.std(P[d][q])>0 else 0.
def team(P,weeks=52):
    t=np.full(plain.shape,np.nan);share={}
    for d in R:
        past=[w for w in R if w+N<=d][-weeks:];b=np.mean([grade(P,w) for w in past]) if len(past)>=26 else 0;p=np.mean([grade(plain,w) for w in past]) if len(past)>=26 else 1
        b,p=max(b,0),max(p,0);s=b/(b+p) if b+p>0 else 0;share[d]=s;q=np.isfinite(plain[d]);z=np.flatnonzero(q);v=s*rankdata(np.nan_to_num(P[d][q]))+(1-s)*rankdata(plain[d][q]);o=np.argsort(-v,kind="stable");t[d,z[o]]=np.sort(plain[d][q])[::-1]
    return t,share
def scr(s): P=frac(shuffle=s); return (s,ic(P).split()[0],*one_(table(P)))
if __name__=="__main__":
    b=np.full(plain.shape,np.nan);b[R]=plain[R];br=go(b)
    for f in (.01,.02,.05):
        P=frac(f);r=go(table(P));print(f"{f:.0%} of memories IC",ic(P),"| median",np.median(r,0).round(3),"wins",(r>br).sum(0),flush=True)
        if f==.02: np.save("P02.npy",P);t,s=team(P);r=go(t);print("   team IC",ic(t),"median",np.median(r,0).round(3),"wins",(r>br).sum(0),"share by year",pd.Series(s).groupby([days[d].year for d in s]).mean().round(2).to_dict(),flush=True)
    with Pool(2) as p: z=p.map(scr,range(20))
    print("scrambled: IC",sorted(float(x[1]) for x in z));print("return",sorted(round(x[2],3) for x in z));print("sharpe",sorted(round(x[3],2) for x in z))
    print("brain at .1%",one_(table(np.load("P02.npy"))))
