import pandas as pd, numpy as np
ds=[pd.read_csv(f'datasets/round5/prices_round_5_day_{d}.csv',sep=';') for d in (2,3,4)]
mids=[d.pivot(index='timestamp',columns='product',values='mid_price') for d in ds]
for m in mids: m.columns=[c[8:] for c in m.columns]
M=pd.concat(mids,ignore_index=True)
g7=['242760','357868','382922','604147','647030']
g2=['046681','416661','527534','662689','759997']
s=M[g7].sum(axis=1); print('g7 sum',s.describe())
s=M['604147']+2*M[['242760','357868','382922','647030']].sum(axis=1)/1; 
# regressions
import numpy.linalg as la
def reg(y,xs):
    X=np.column_stack([M[x] for x in xs]+[np.ones(len(M))]); b=la.lstsq(X,M[y],rcond=None)[0]; res=M[y]-X@b
    print(y,xs,b.round(4),'res sd',res.std().round(2),'ac1',np.corrcoef(res[1:],res[:-1])[0,1].round(4))
    return res
reg('604147',[x for x in g7 if x!='604147'])
reg('046681',['662689']);reg('046681',['759997']);reg('416661',['527534']);reg('046681',['662689','759997'])
for g in (g2,g7):
    print(M[g].diff().cov().round(1))
# long horizon autocorr of returns
for h in (10,100,1000):
    r=M.iloc[::h].diff().dropna()
    ac=[np.corrcoef(r[c][1:],r[c][:-1])[0,1] for c in r]
    print(h,'mean ac',np.mean(ac).round(3),'n',len(r), np.round(sorted(ac),2)[[0,1,2,-3,-2,-1]])
# quantization: unique diffs
for c in ['143613','312594','939677','680558','313388','003705']:
    for i,m in enumerate(mids):
        d=m[c].diff().dropna(); print(c,i,d.round().value_counts().head(6).to_dict())
