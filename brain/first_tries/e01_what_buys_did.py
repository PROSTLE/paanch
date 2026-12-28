from shared import *
E={n:ex(n) for n in (20,40,60)}
rows=[]
for d in R:
    n=np.flatnonzero(plain[d]>=75)
    for j in n: rows.append((d,j,plain[d,j],*fac[d,j],extra["calm"][d,j],extra["pullback"][d,j],extra["busier"][d,j],atrp[d,j],H["health"].iloc[d],H["breadth"].iloc[d],E[20][d,j],E[40][d,j],E[60][d,j]))
T=pd.DataFrame(rows,columns="d j score mom high smooth conv calm pullback busier atrp health breadth e20 e40 e60".split())
print(len(T),"BUY signals", T.groupby("d").size().describe()[["mean","min","max"]].to_dict(), "stocks",T.j.nunique())
for n in (20,40,60): print(n,"beat rate",(T[f"e{n}"]>0).mean().round(3),"mean",T[f"e{n}"].mean().round(4),"median",T[f"e{n}"].median().round(4))
# within-week rank corr of each feature with outcome (exploration on design years), by half
first=T.d<np.median(R)
for f in "score mom high smooth conv calm pullback busier atrp".split():
    o=[]
    for n in (20,60):
        for m in (first,~first):
            g=T[m].dropna(subset=[f"e{n}"]); o.append(np.mean([np.corrcoef(rankdata(x[f]),rankdata(x[f"e{n}"]))[0,1] for _,x in g.groupby("d") if len(x)>8 and x[f].nunique()>3]))
    print(f"{f:9s} IC 20: {o[0]:+.3f} {o[1]:+.3f}   60: {o[2]:+.3f} {o[3]:+.3f}")
print(T.groupby(pd.cut(T.health,[0,25,40,50,60,75,100]))[["e20","e60"]].agg(["mean","size"]).round(4))
