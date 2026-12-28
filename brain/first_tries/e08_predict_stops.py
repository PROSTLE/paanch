from e06_seventeen_lessons import *
from sklearn.metrics import roc_auc_score
N=60
stopd=5*atr/C
hit=np.full(C.shape,np.nan); pay=np.full(C.shape,np.nan)   # stop hit within N sessions; payoff with the stop
for d in ALLR:
    if d+N<len(days):
        lvl=O[d+1]*(1-stopd[d]); lo=np.nanmin(L[d+1:d+N+1],0); q=(plain[d]>=65)&np.isfinite(lvl)
        h=lo<=lvl; hit[d]=np.where(q,h,np.nan); pay[d]=np.where(q,np.where(h,-stopd[d],C[d+N]/O[d+1]-1),np.nan)
X=np.stack([fac[...,k] for k in range(4)]+[atrp,extra["pullback"],extra["busier"]],-1)/100
V=np.repeat((H[["breadth","steadiness","independence"]].to_numpy()/100)[:,None,:],C.shape[1],1)
XX=np.concatenate([X,V],-1)
buy=plain>=75
print("stop hit rate",np.nanmean(hit[R][buy[R]]).round(3),"by year",{y:round(float(np.nanmean(hit[d_][buy[d_]])),2) for y in range(2016,2023) for d_ in [np.array([d for d in R if days[d].year==y])]})
def knn(feat,k,cap,target,pool=65):
    P=np.full(C.shape,np.nan);mx=[];my=[];mj=[];nxt=0
    for d in R:
        while W[nxt]<d and W[nxt]+N<=d:
            t=W[nxt];nxt+=1; q=(plain[t]>=pool)&np.isfinite(target[t])&np.isfinite(XX[t][:,feat]).all(-1); mx.append(XX[t][q][:,feat]);my.append(target[t][q]);mj.append(np.flatnonzero(q)+1000*(t//26))
        if len(my)<40: continue
        A=np.concatenate(mx);y=np.concatenate(my);J=np.concatenate(mj)
        for j in np.flatnonzero(plain[d]>=pool):
            D=((A-XX[d,j,feat])**2).sum(1);o=np.argpartition(D,min(6*k,len(D)-1))[:6*k];o=o[np.argsort(D[o])];c={};s=[]
            for i in o:
                if c.get(J[i],0)<cap: c[J[i]]=c.get(J[i],0)+1;s.append(i)
                if len(s)==k:break
            P[d,j]=y[s].mean()
    return P
def rep(P,name,E60=E[60]):
    q=np.isfinite(P)&np.isfinite(hit)&buy; q[:R[0]]=False
    half=np.median(R); i=np.nonzero(q); a=i[0]<half
    p,h,pp=P[q],hit[q],pay[q]; within=np.mean([np.corrcoef(rankdata(P[d][g]),hit[d][g])[0,1] for d in R if (g:=q[d]).sum()>10 and hit[d][g].std()>0 and P[d][g].std()>0])
    hi=p>=np.quantile(p,.8); print(f"{name:34s} AUC {roc_auc_score(h,p):.3f} (1st {roc_auc_score(h[a],p[a]):.3f}, 2nd {roc_auc_score(h[~a],p[~a]):.3f}) within-week corr {within:+.3f} | riskiest fifth: hit {h[hi].mean():.2f} payoff {pp[hi].mean():+.4f}; rest hit {h[~hi].mean():.2f} payoff {pp[~hi].mean():+.4f}",flush=True)
if __name__=="__main__":
    for nm,f in {"stock only":[0,1,2,3,4,5,6],"market only":[7,8,9],"stock+market":list(range(10)),"vol,runup,near high":[4,5,1],"vol,health3":[4,7,8,9]}.items():
        rep(knn(f,50,2,hit),nm)
