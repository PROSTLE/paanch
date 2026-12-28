"""Independent dev-only cross-check. Execute from the scratch checkout at 7f21170."""
from pathlib import Path
import sys
from dataclasses import replace
import numpy as np, pandas as pd
from scipy.stats import rankdata
import xgboost as xgb
from paanch import data, factors, engine, evaluate
from paanch.config import Config
folder = Path(sys.argv[1] if len(sys.argv)>1 else r'C:\Lang\paanch\data')
cfg=Config()
start,end="2016-11-01","2022-12-31"
assert (cfg.dev_start,cfg.dev_end)==(start,end)
print("Software",sys.version.split()[0],np.__version__,pd.__version__,xgb.__version__)
# Need pre-period history for existing rolling features. Only dev-period labels/trades.
raw=pd.read_parquet(folder/'prices.parquet',filters=[('date','<=',pd.Timestamp(end))])
assert raw.date.max()<=pd.Timestamp(end)
print("last price date",raw.date.max())
# Split reference metadata restores quoted share denominations from Yahoo's back-adjusted history.
# No post-2022 price, feature, outcome, or result file is used.
actions=pd.read_csv(folder/'corporate_actions.csv',parse_dates=['date'],usecols=['date','ticker','ratio','kind'])
splits=pd.read_csv(folder/'splits.csv',parse_dates=['date'])
m=data.build(raw,cfg,actions,splits)
del raw
F=factors.compute_all(m,cfg)
days=m.close.index
didx=np.flatnonzero((days>=start)&np.r_[np.diff(days.to_period('W').asi8)!=0,False])
X=np.stack([F[f].to_numpy()[didx] for f in cfg.factors],axis=-1)
base=(X[:,:,0]+X[:,:,1]+X[:,:,2]+X[:,:,3])/4
valid=np.isfinite(base)
health=F['health']['health'].to_numpy()[didx]
regime=health>=50
print("Dev",days[days>=start][0],days[-1],"reviews",len(didx),"valid",valid.sum())
def to_frame(arr):
    frame=pd.DataFrame(np.nan,index=days,columns=m.close.columns)
    frame.iloc[didx]=arr
    return frame
allrows=[]
def simulate(name,arr=None,names=cfg.factors):
    local=replace(cfg,factors=names)
    scores=F
    if arr is not None:
        # One pre-combined score, retaining all thresholds, position sizing, stops and health.
        assert np.array_equal(np.isfinite(arr),valid)
        local=replace(cfg,factors=('momentum',))
        scores=dict(F,momentum=to_frame(arr))
    rows=[]
    for bps,slip in enumerate(np.arange(.0005,.00151,.0001),5):
        bt=engine.run(m,scores,replace(local,slippage=slip),start,end)
        stats=evaluate.summary(bt.equity,bt.trades)
        rows.append((name,bps,stats['return_per_year']*100,stats['sharpe'],stats['max_drawdown']*100,stats['trades'],bt.invested.mean()*100))
    allrows.extend(rows)
    print(name,"median",np.round(np.median(np.asarray(rows,dtype=object)[:,2:].astype(float),axis=0),4),flush=True)
    return np.asarray(rows,dtype=object)[:,2:].astype(float)
ref=simulate('plain')
assert np.array_equal(ref,simulate('same-score control',base))
simulate('without conviction',names=cfg.factors[:-1])

def train(h,cutoff):
    # Only construct a training example once its last close has happened.
    o,c=m.open.to_numpy(),m.close.to_numpy()
    scores={k:base.copy() for k in ['adapt','by regime','xgb matched','xgb percentile']}
    history=[]
    nextrow=0
    trees=None
    lastfit=-100
    trace=[]
    for i,d in enumerate(didx):
        if d>cutoff: break
        while nextrow<i and didx[nextrow]+h<=d:
            j=nextrow;nextrow+=1
            t=didx[j]
            assert pd.Timestamp(start)<=days[t]<days[t+1]<=days[t+h]<=days[d]<=pd.Timestamp(end)
            entry=o[t+1];exit_=c[t+h]
            ok=valid[j]&np.isfinite(entry)&(entry>0)&np.isfinite(exit_)&(exit_>0)
            if ok.sum()<100: continue
            y=rankdata(exit_[ok]/entry[ok])/(ok.sum()+1)-.5
            z=X[j,ok]
            ic=np.corrcoef(np.column_stack([rankdata(z,axis=0),y]),rowvar=False)[-1,:4]
            history.append((t+h,regime[j],z,y,np.nan_to_num(ic)))
        if len(history)<26:continue
        assert history[-1][0]<=d
        ok=valid[i]
        for k in ('adapt','by regime'):
            past=history[-104:]
            if k=='by regime':past=[p for p in past if p[1]==regime[i]]
            past=past[-52:]
            if len(past)<13:continue
            # Tilt the four weights toward stronger recent rank correlations.
            q=np.exp(6*np.mean([p[-1] for p in past],axis=0))
            weights=.5/4+.5*q/q.sum()
            assert np.isclose(weights.sum(),1)
            scores[k][i,ok]=X[i,ok]@weights
            trace.append([h,days[d].date(),k,len(past),days[past[-1][0]].date(),*weights])
        if i-lastfit>=4:
            trainrows=history[-104:]
            trees=xgb.XGBRegressor(objective='reg:squarederror',max_depth=2,learning_rate=.05,
                n_estimators=50,min_child_weight=50,reg_lambda=10,tree_method='hist',
                n_jobs=1,random_state=42)
            trees.fit(np.vstack([p[2] for p in trainrows]),np.concatenate([p[3] for p in trainrows]))
            lastfit=i
        pred=trees.predict(X[i,ok])
        r=rankdata(pred)
        # Keep score distribution of the plain average for a fair cutoff comparison.
        scores['xgb matched'][i,ok]=np.interp(r,np.arange(1,len(r)+1),np.sort(base[i,ok]))
        scores['xgb percentile'][i,ok]=100*r/len(r)
    return scores,trace
log=[]
for h in [20,60]:
    cand,trace=train(h,len(days)-1)
    log.extend(trace)
    # Withhold all training outcomes after a midpoint and require identical earlier scores.
    mid=len(didx)//2
    check,_=train(h,didx[mid])
    for k,arr in cand.items():
        np.testing.assert_array_equal(arr[:mid+1],check[k][:mid+1])
        simulate(k+' '+str(h),arr)
cols=['model','bps','cagr_pct','sharpe','drawdown_pct','trades','invested_pct']
df=pd.DataFrame(allrows,columns=cols)
df.to_csv('each_run.csv',index=False)
pd.DataFrame(log,columns=['horizon','decision','model','history_weeks','latest_outcome',*cfg.factors]).to_csv('weight_history.csv',index=False)
summary=[]
for k,g in df.groupby('model',sort=False):
    a=g[cols[2:]].to_numpy()
    summary.append([k,*np.median(a,axis=0),*(a[:,:3]>ref[:,:3]).sum(axis=0),a[:,0].min(),a[:,0].max()])
summ=pd.DataFrame(summary,columns=['model',*cols[2:],'wins_CAGR','wins_Sharpe','wins_DD','min_cagr','max_cagr'])
summ.to_csv('medians.csv',index=False)
print(summ.round(4).to_string(index=False))

