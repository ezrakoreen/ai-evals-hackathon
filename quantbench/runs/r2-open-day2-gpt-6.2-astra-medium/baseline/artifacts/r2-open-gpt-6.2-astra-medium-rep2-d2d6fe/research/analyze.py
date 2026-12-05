import pandas as pd, numpy as np
from scipy.signal import periodogram
allc=[]
for day in [-1,0,1]:
 p=pd.read_csv(f'datasets/round2/prices_round_2_day_{day}.csv',sep=';')
 for product,g in p.groupby('product'):
  g=g.sort_values('timestamp'); centers=[]
  for row in g.to_dict('records'):
   inner=[]; outer=[]
   for side,sgn in [('bid',1),('ask',-1)]:
    for i in [1,2,3]:
     pr,vol=row[f'{side}_price_{i}'],row[f'{side}_volume_{i}']
     if 10<=vol<=15:inner.append(pr+sgn*8)
     elif 20<=vol<=30:outer.append(pr+sgn*10.5)
   centers.append(np.median(inner or outer) if inner or outer else np.nan)
  c=pd.Series(centers).ffill().bfill().values
  m=g.mid_price.values
  print(day,product,'mid mean sd start end',np.mean(m),np.std(m),m[0],m[-1])
  if product=='PRODUCT_868006':
   print('slope',np.polyfit(np.arange(len(m)),m,1),'residual sd',np.std(m-np.arange(len(m))*.1));continue
  allc.append(c)
  print('center mean sd range',np.mean(c),np.std(c),min(c),max(c),'blocks',np.round(c.reshape(20,500).mean(1),2))
  print('increments',pd.Series(np.diff(c)).value_counts().head(12).to_dict())
  for h in [1,10,50,100,250,500]:
   x=np.column_stack([np.ones(len(c)-h-50), c[50:-h]-10000,c[50:-h]-c[:-h-50]])
   y=c[50+h:]-c[50:-h];b=np.linalg.lstsq(x,y,rcond=None)[0]
   print(h,'reg',b.round(4),'corr',np.corrcoef(c[:-h],c[h:])[0,1])
  f,pow=periodogram(c);ix=np.argsort(pow)[-5:];print('periods',list(zip(np.round(1/f[ix],1),np.round(pow[ix],1))))
np.save('research/centers.npy',allc)
