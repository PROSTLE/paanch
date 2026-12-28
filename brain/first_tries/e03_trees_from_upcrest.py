from e02_recall_past_buys import *
sys.path.insert(0,str(UPCREST/"src"/"panel"))
import features as UF, warnings; warnings.filterwarnings("ignore")
m=market
long=pd.DataFrame({"date":np.repeat(m.close.index.values,m.close.shape[1]),"ticker":np.tile(m.close.columns,len(m.close)),"open":m.open.to_numpy().ravel(),"high":m.high.to_numpy().ravel(),"low":m.low.to_numpy().ravel(),"close":m.close.to_numpy().ravel(),"volume":(m.rupees/m.close).to_numpy().ravel() if hasattr(m,"rupees") else 1})
long=long[long.close>0].dropna(subset=["close"]); long["ticker"]=long.ticker.astype("category")
P=UF.build_feature_panel(long)
cols=[c for c in UF.FEATURE_COLS if c not in("month","dow")]
di={d:i for i,d in enumerate(days)}; ti={t:i for i,t in enumerate(m.close.columns)}
P["d"]=P.date.map(di).astype(int); P["j"]=P.ticker.astype(str).map(ti).astype(int)
allr=np.flatnonzero(np.append((w:=days.to_period("W").astype("int64"))[1:]!=w[:-1],False))
P=P[P.d.isin(set(allr))]; u=U[P.d,P.j]; P=P[u]; print(len(P),P.d.min(),days[P.d.min()])
def exall(n):
    E=np.full(C.shape,np.nan)
    for d in allr:
        if d+n<len(days):
            r=C[d+n]/O[d+1]-1; q=U[d]&np.isfinite(r); 
            if q.sum()>50: E[d]=np.where(q,r-r[q].mean(),np.nan)
    return E
import lightgbm as lgb
for h in (20,60):
    Eh=exall(h); P["y"]=Eh[P.d,P.j]; P["yr"]=P.groupby("d").y.rank(pct=True)-.5
    G=np.full(C.shape,np.nan); model=None;last=-99
    for i,d in enumerate(R):
        if i-last>=13:
            tr=P[(P.d+h<=d)&P.yr.notna()]
            if tr.d.nunique()>=52:
                model=lgb.LGBMRegressor(n_estimators=200,num_leaves=15,learning_rate=.03,min_child_samples=400,subsample=.7,subsample_freq=1,colsample_bytree=.5,reg_lambda=10,random_state=7,verbose=-1,n_jobs=2).fit(tr[cols],tr.yr); last=i
        if model is not None:
            g=P[P.d==d]; G[d,g.j]=model.predict(g[cols])
    np.save(f"G{h}.npy",G)
    a=[];s=[]
    for d in R:
        q=np.isfinite(G[d])&np.isfinite(Eh[d])&np.isfinite(plain[d])
        if q.sum()>50: a.append(np.corrcoef(rankdata(G[d][q]),rankdata(Eh[d][q]))[0,1]); s.append(np.corrcoef(rankdata(plain[d][q]),rankdata(Eh[d][q]))[0,1])
    n=len(a)//2; print(f"h={h} all-200 IC: trees {np.mean(a):+.3f} ({np.mean(a[:n]):+.3f},{np.mean(a[n:]):+.3f})  Paanch score {np.mean(s):+.3f} ({np.mean(s[:n]):+.3f},{np.mean(s[n:]):+.3f})")
    judge(np.where(plain>=75,G,np.nan),f"trees h={h} inside BUY")
