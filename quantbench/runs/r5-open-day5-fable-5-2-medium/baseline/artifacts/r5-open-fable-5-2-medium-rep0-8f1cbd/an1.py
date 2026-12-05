import pandas as pd, numpy as np
for d in [2,3,4]:
    p=pd.read_csv(f'datasets/round5/prices_round_5_day_{d}.csv',sep=';')
    g=p.groupby('product')
    r=g.apply(lambda x: pd.Series(dict(mid0=x.mid_price.iloc[0],mid1=x.mid_price.iloc[-1],sd=x.mid_price.std(),spr=(x.ask_price_1-x.bid_price_1).mean(),retsd=x.mid_price.diff().std(),ac1=x.mid_price.diff().autocorr(1),bv=x.bid_volume_1.mean(),nan=x.bid_price_1.isna().mean())))
    print(d);print(r.round(3).to_string())
