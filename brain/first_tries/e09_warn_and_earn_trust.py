from e06_seventeen_lessons import *
from learning.experiment import trade
import warnings; warnings.filterwarnings("ignore")
X=np.concatenate([np.stack([fac[...,k] for k in range(4)]+[atrp,extra["pullback"],extra["busier"]],-1),np.repeat(H[["breadth","steadiness","independence"]].to_numpy()[:,None,:],C.shape[1],1)],-1)/100
buy=plain>=75
def brain(N=60,k=50,cap=2,t_warn=-1.,trust_weeks=52,need=-.01,shuffle=None,feat=slice(None),scale=None):
    Eh=ex(N); rng=np.random.default_rng(shuffle) if shuffle is not None else None
    mx=[];my=[];mj=[];nxt=0;warn=np.zeros(C.shape,bool);obey=warn.copy();diary=[];pend=[]
    gaps=[]
    for d in R:
        while W[nxt]<d and W[nxt]+N<=d:
            t=W[nxt];nxt+=1;q=buy[t]&np.isfinite(Eh[t])&np.isfinite(X[t]).all(-1)
            y=Eh[t][q].copy()
            if rng is not None: y=rng.permutation(y)
            mx.append(X[t][q][:,feat]);my.append(y);mj.append(np.flatnonzero(q)+1000*(t//126))
            if t in dict(pend):
                w=warn[t]&q;o=q&~warn[t]
                if w.sum() and o.sum(): gaps.append((t,Eh[t][w].mean()-Eh[t][o].mean(),w.sum()))
        n=sum(map(len,my))
        if n<300: continue
        A=np.concatenate(mx);y=np.clip(np.concatenate(my),-.5,1);J=np.concatenate(mj);usual=y.mean()
        for j in np.flatnonzero(buy[d]&np.isfinite(X[d]).all(-1)):
            D=((A-X[d,j,feat])**2).sum(1);o=np.argpartition(D,min(6*k,len(D)-1))[:6*k];o=o[np.argsort(D[o])];c={};s=[]
            for i in o:
                if c.get(J[i],0)<cap: c[J[i]]=c.get(J[i],0)+1;s.append(i)
                if len(s)==k:break
            v=y[s]; warn[d,j]=(v.mean()-usual)/(v.std()/np.sqrt(len(v)))<t_warn
        pend.append((d,1))
        g=gaps[-trust_weeks:]; tr=np.average([x[1] for x in g],weights=[x[2] for x in g]) if len(g)>=26 else np.nan
        vote=tr<=need; obey[d]=warn[d] if vote else False; diary.append((d,buy[d].sum(),warn[d].sum(),tr,vote))
    return warn,obey,diary,gaps
def run_(block):
    t=np.full(plain.shape,np.nan); t[R]=plain[R]; t=np.where(block&(t>=75),74.,t); return np.array([[x["return_per_year"],x["sharpe"],x["max_drawdown"]] for x in trade(t,cfg,market,F)])
base=run_(np.zeros(C.shape,bool))
def show(name,r): print(f"{name:34s} median {np.median(r[:,0]):.1%} {np.median(r[:,1]):.3f} {np.median(r[:,2]):.1%} wins {(r>base).sum(0)}",flush=True)
if __name__=="__main__":
    show("Paanch",base)
    warn,obey,di,g=brain(); G=np.array([(x[1],x[2]) for x in g]); hf=len(G)//2
    print("warn share",warn[R].sum()/buy[R].sum(),"gap",np.average(G[:,0],weights=G[:,1]).round(4),"halves",np.average(G[:hf,0],weights=G[:hf,1]).round(4),np.average(G[hf:,0],weights=G[hf:,1]).round(4),"weeks with vote",sum(x[4] for x in di),"of",len(di))
    show("always obey",run_(warn)); show("only when trusted",run_(obey))
    for s in (1,2,3): w,o,_,_=brain(shuffle=s); show(f"scrambled memories {s} always",run_(w)); show(f"scrambled memories {s} trusted",run_(o))
