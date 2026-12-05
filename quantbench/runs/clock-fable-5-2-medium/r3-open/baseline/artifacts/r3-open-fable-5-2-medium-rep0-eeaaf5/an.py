import pandas as pd, numpy as np
for d in [0,1,2]:
    p=pd.read_csv(f'datasets/round3/prices_round_3_day_{d}.csv',sep=';')
    t=pd.read_csv(f'datasets/round3/trades_round_3_day_{d}.csv',sep=';')
    if d==0: print(p.head(3).T); print(t.head())
    p['spr']=p.ask_price_1-p.bid_price_1
    g=p.groupby('product')
    m=p.pivot(index='timestamp',columns='product',values='mid_price')
    r=pd.DataFrame({'mid0':m.iloc[0],'midE':m.iloc[-1],'std':m.std(),'spr':g.spr.mean(),'bv':g.bid_volume_1.mean(),'ac1':m.diff().apply(lambda s:s.autocorr(1)),'dstd':m.diff().std(),
      'ntr':t.groupby('symbol').quantity.sum()})
    print(d);print(r.round(3))
