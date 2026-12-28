import sys; from pathlib import Path; HOME=Path(__file__).resolve().parents[2]; sys.path.insert(0,str(HOME)); UPCREST=Path(sys.argv[1]) if len(sys.argv)>1 else None   # the UpCrest engine folder, needed by some of these scripts
import numpy as np, pandas as pd
from learning.experiment import load
from scipy.stats import rankdata
cfg,market,F,seen=load()
O,C,L=market.open.to_numpy(),market.close.to_numpy(),market.low.to_numpy()
U=market.universe.to_numpy(); R=np.array([d for d in seen.reviews if d>=seen.start]); ALLR=seen.reviews
atr=F["atr"].to_numpy(); H=F["health"]; days=seen.days
fac=seen.factors; plain=seen.plain
extra={k:F[k].to_numpy() for k in ("calm","pullback","busier")}
atrp=(market.close*0+F["atr"]/market.close).where(market.universe).rank(axis=1,pct=True).to_numpy()*100
def ex(n):   # excess return next open -> close n sessions later vs mean of members
    E=np.full(C.shape,np.nan)
    for d in ALLR:
        if d+n<len(days):
            r=C[d+n]/O[d+1]-1; u=np.isfinite(plain[d])&np.isfinite(r); E[d]=np.where(u,r-r[u].mean(),np.nan)
    return E
