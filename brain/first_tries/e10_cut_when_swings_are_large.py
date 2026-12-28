from shared import *
import re, types, paanch.engine as EN, warnings; warnings.filterwarnings("ignore")
from paanch import evaluate
from dataclasses import replace
src=open(HOME/"paanch"/"engine.py").read()
src=src.replace("        limit = total / cfg.sleeves\n","        limit = total / cfg.sleeves * SCALE[d]\n        if SCALE[d] < 0.999: self.trim_to(limit, sleeve, score_of, health)\n").replace("from .","from paanch.")
def run_(scale,c=cfg,FF=F):
    m=types.ModuleType("e2"); m.SCALE=scale; sys.modules["e2"]=m; exec(compile(src,"e2","exec"),m.__dict__)
    out=[]
    for s in np.arange(.0005,.00151,.0001):
        r=m.run(market,FF,replace(c,slippage=s),cfg.dev_start,cfg.dev_end); e=evaluate.summary(r.equity,r.trades); out.append([e["return_per_year"],e["sharpe"],e["max_drawdown"],r.invested.mean()])
    return np.array(out)
one=np.ones(len(days)); base=run_(one)
def show(n,r): print(f"{n:40s} median {np.median(r[:,0]):.1%} {np.median(r[:,1]):.3f} {np.median(r[:,2]):.1%} inv {np.median(r[:,3]):.0%} wins {(r[:,:3]>base[:,:3]).sum(0)}",flush=True)
if __name__=="__main__":
    show("Paanch",base)
    # basket of current BUY stocks, daily return, trailing vol
    ret=market.close.pct_change(fill_method=None).to_numpy(); b=np.where(np.isfinite(plain),plain>=75,False)
    bk=np.array([np.nan if d==0 or not b[d-1].any() else np.nanmean(ret[d][b[d-1]]) for d in range(len(days))])
    for nm,v in {"ewma20":pd.Series(bk).ewm(halflife=15,min_periods=20).std()*np.sqrt(252),"roll63":pd.Series(bk).rolling(63).std()*np.sqrt(252)}.items():
        v=v.to_numpy(); 
        for tgt in (.14,.18,.22):
            s=np.clip(tgt/v,.25,1); s[~np.isfinite(s)]=1
            show(f"{nm} target {tgt} + health",run_(s)); 
            if tgt==.18: show(f"{nm} target {tgt} no health",run_(s,replace(cfg,use_health=False)))
