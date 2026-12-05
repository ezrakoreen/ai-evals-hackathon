import pandas as pd,numpy as np
from sklearn.linear_model import LinearRegression
for d in [-2,-1,0]:
 g=pd.read_csv(f'datasets/round1/prices_round_1_day_{d}.csv',sep=';');g=g[g['product']=='PRODUCT_062308'].reset_index(drop=True)
 estimates=[]
 for _,r in g.iterrows():
  inner=[];outer=[]
  for side,sgn in [('bid',1),('ask',-1)]:
   for i in [1,2,3]:
    v=r[f'{side}_volume_{i}'];p=r[f'{side}_price_{i}']
    if 10<=v<=15:inner.append(p+sgn*8)
    elif 20<=v<=30:outer.append(p+sgn*10.5)
  estimates.append(np.mean(inner or outer) if inner or outer else np.nan)
 x=pd.Series(estimates).ffill().bfill();x.to_csv(f'core_{d}.csv',index=False)
 print(d,'inconsistent',sum(1 for v in estimates if np.isnan(v)),'std diff',x.diff().std(),'acf diff',[(k,round(x.diff().autocorr(k),3)) for k in [1,2,3,4,5,10,20,50,100]])
 print('diff',x.diff().value_counts().head(15).to_dict())
 for h in [1,10,100]:
  features=pd.DataFrame({'dev':x-10000,'d1':x.diff(),'d2':x.diff().shift(1),'d10':x-x.shift(10)});y=x.shift(-h)-x;valid=features.notna().all(axis=1)&y.notna();reg=LinearRegression().fit(features[valid],y[valid]);print(h,reg.coef_,reg.score(features[valid],y[valid]))
