from shared import *
V=H[["breadth","steadiness","independence"]].to_numpy()/100; hh=H["health"].to_numpy()
def after(n):
    Y=np.full(len(days),np.nan)
    for d in ALLR:
        if d+n<len(days):
            r=C[d+n]/O[d+1]-1; q=(plain[d]>=75)&np.isfinite(r)
            if q.sum()>5: Y[d]=r[q].mean()
    return Y
Y={n:after(n) for n in (20,40,60)}
def recall(h,k,gap,early=True,recent=None):
    P=np.full(len(days),np.nan);LR=P.copy();N={}
    use=[d for d in (ALLR if early else R) if np.isfinite(Y[h][d]) and np.isfinite(V[d]).all()]
    for d in R:
        past=np.array([t for t in use if t+h<=d and (recent is None or t>=d-recent)])
        if len(past)<26: continue
        o=past[np.argsort(((V[past]-V[d])**2).sum(1))]; sel=[]
        for t in o:
            if all(abs(t-s)>gap for s in sel): sel.append(t)
            if len(sel)==k: break
        P[d]=Y[h][sel].mean(); LR[d]=(Y[h][sel]<0).mean(); N[d]=sel
    return P,LR,N
if __name__=="__main__":
    for n in (20,60): print("BUY avg abs return",n,np.nanmean(Y[n][R]).round(4),"share of weeks losing",(Y[n][R]<0).mean().round(3), "corr with health",pd.Series(Y[n][R]).corr(pd.Series(hh[R]),method="spearman").round(3))
    for h in (20,40,60):
        for k in (10,20):
            for gap in (0,15):
                P,LR,_=recall(h,k,gap); q=np.isfinite(P)&np.isfinite(Y[20]); i=np.flatnonzero(q); half=len(i)//2
                c=lambda a:pd.Series(P[a]).corr(pd.Series(Y[20][a]),method="spearman")
                bad=P[i]<0; print(f"h={h} k={k} gap={gap}: corr {c(i):+.3f} ({c(i[:half]):+.3f},{c(i[half:]):+.3f}) warned {bad.sum()} weeks avg {Y[20][i][bad].mean():+.4f} others {Y[20][i][~bad].mean():+.4f} | among health>=25: warned {(bad&(hh[i]>=25)).sum()} {Y[20][i][bad&(hh[i]>=25)].mean():+.4f} others {Y[20][i][~bad&(hh[i]>=25)].mean():+.4f}")
