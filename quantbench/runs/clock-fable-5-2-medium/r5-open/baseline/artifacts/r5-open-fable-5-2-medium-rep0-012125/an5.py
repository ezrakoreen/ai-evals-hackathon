import pandas as pd, numpy as np
ds=[pd.read_csv(f'datasets/round5/prices_round_5_day_{d}.csv',sep=';') for d in (2,3,4)]
M=pd.concat([d.pivot(index='timestamp',columns='product',values='mid_price') for d in ds],ignore_index=True)
S=pd.concat([d.assign(s=d.ask_price_1-d.bid_price_1).pivot(index='timestamp',columns='product',values='s') for d in ds],ignore_index=True)
R=M.diff()
print('NaN mids',M.isna().sum().sum())
for c in M:
    acs=[];g10=[];g100=[];sp=[]
    for k in range(0,30000,2500):
        r=R[c].iloc[k+1:k+2500].values; acs.append(np.corrcoef(r[1:],r[:-1])[0,1])
        m=M[c].iloc[k:k+2500]; g10.append((m%10==0).mean()); g100.append(((m+2.5)%100<=5).mean()); sp.append(S[c].iloc[k:k+2500].mean())
    acs=np.array(acs)
    if (np.abs(acs)>0.06).any() or max(g10)>0.3 or max(g100)>0.3 or max(sp)/min(sp)>1.3:
        print(c[8:],'ac',acs.round(2),'g10',np.round(g10,2),'g100',np.round(g100,2),'spr',np.round(sp,1))
