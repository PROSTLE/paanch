from e11_range_of_outcomes import *
sd=pd.DataFrame(C).pct_change(fill_method=None).rolling(60,min_periods=40).std().to_numpy()*np.sqrt(N)
def track(step=.1,start=1.2816,learn=True,who=buy):
    dn=up=start;lo=np.full(C.shape,np.nan);hi=lo.copy();nxt=0;use=list(R);tr=[]
    for d in R:
        while use[nxt]<d and use[nxt]+N<=d:
            t=use[nxt];nxt+=1;g=who[t]&np.isfinite(Rt[t])&np.isfinite(lo[t])
            if g.any() and learn: dn+=step*((Rt[t][g]<lo[t][g]).mean()-.1); up+=step*((Rt[t][g]>hi[t][g]).mean()-.1)
        lo[d]=np.where(who[d],-dn*sd[d],np.nan);hi[d]=np.where(who[d],up*sd[d],np.nan);tr.append((str(days[d].date()),round(dn,3),round(up,3)))
    return lo,hi,tr
rep("textbook, no learning",track(learn=False))
for s in (.05,.1,.2,.3,.5): r=track(s); rep(f"learning step {s}",r); print("   ",r[2][::40])
# weekly miss-rate error: how far is the 26-week coverage from 80%
def roll(r):
    lo,hi,_=r;c=[((Rt[d][q]>=lo[d][q])&(Rt[d][q]<=hi[d][q])).mean() for d in R if (q:=np.isfinite(lo[d])&np.isfinite(Rt[d])).any()];return pd.Series(c).rolling(52).mean()
print("abs error of yearly coverage: textbook",(roll(track(learn=False))-.8).abs().mean().round(3),"learn .2",(roll(track(.2))-.8).abs().mean().round(3))
