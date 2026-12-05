import pandas as pd, numpy as np
dfs=[pd.read_csv(f"datasets/round5/prices_round_5_day_{d}.csv",sep=";") for d in (2,3,4)]
res=[]
for d,df in zip((2,3,4),dfs):
    P=df.pivot(index='timestamp',columns='product',values='mid_price')
    R=P.diff().dropna()
    cols=R.columns
    X=R.values
    # contemporaneous correlation
    C=np.corrcoef(X.T)
    np.fill_diagonal(C,0)
    i,j=np.unravel_index(np.abs(C).argmax(),C.shape)
    print(d,"max contemp corr",cols[i],cols[j],C[i,j])
    for lag in (1,2,5,10):
        A=X[:-lag];B=X[lag:]
        As=(A-A.mean(0))/A.std(0);Bs=(B-B.mean(0))/B.std(0)
        L=As.T@Bs/len(A)
        np.fill_diagonal(L,0)
        idx=np.argsort(-np.abs(L).ravel())[:3]
        for k in idx:
            a,b=np.unravel_index(k,L.shape)
            print(d,"lag",lag,cols[a],"->",cols[b],round(L[a,b],3))
    # group sums / pair levels
    res.append(P)
# levels cross-corr: check pairs whose spread is stationary
P=pd.concat(res)
