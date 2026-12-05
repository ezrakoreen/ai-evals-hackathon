import numpy as np,pandas as pd
from sklearn.linear_model import Ridge
cs=np.load('research/centers.npy')
feats=[];names=['level']+['mom'+str(h) for h in [1,5,20,50,100,250,500]]+['imb','trade20','trade100']
for d,c in zip([-1,0,1],cs):
 p=pd.read_csv(f'datasets/round2/prices_round_2_day_{d}.csv',sep=';');p=p[p['product']=='PRODUCT_062308'].sort_values('timestamp').fillna(0)
 t=pd.read_csv(f'datasets/round2/trades_round_2_day_{d}.csv',sep=';');t=t[t.symbol=='PRODUCT_062308']
 tr=np.zeros(10000)
 for r in t.itertuples():
  ix=int(r.timestamp//100);tr[ix]+=r.quantity*np.sign(r.price-c[ix])
 x=[c-10000]
 for h in [1,5,20,50,100,250,500]:x.append(c-pd.Series(c).ewm(span=h,adjust=False).mean().values if h>1 else np.r_[0,np.diff(c)])
 bv=p[[f'bid_volume_{i}' for i in [1,2,3]]].sum(axis=1).values;av=p[[f'ask_volume_{i}' for i in [1,2,3]]].sum(axis=1).values
 x.append((bv-av)/(bv+av+1))
 for h in [20,100]:x.append(pd.Series(tr).ewm(span=h,adjust=False).mean().shift(1).fillna(0).values)
 feats.append(np.array(x).T)
for h in [25,100,250]:
 print('HORIZON',h)
 for i in range(3):
  x=np.concatenate([a[500:-h] for j,a in enumerate(feats) if i!=j]);y=np.concatenate([c[500+h:]-c[500:-h] for j,c in enumerate(cs) if i!=j]);
  model=Ridge(alpha=100).fit(x,y)
  xt=feats[i][500:-h];yt=cs[i][500+h:]-cs[i][500:-h]
  baseline=Ridge(alpha=100).fit(x[:,:1],y)
  print('test',i-1,'mse',np.mean((yt-model.predict(xt))**2),'levelonly',np.mean((yt-baseline.predict(xt[:,:1]))**2),'coeff',dict(zip(names,np.round(model.coef_,3))))
