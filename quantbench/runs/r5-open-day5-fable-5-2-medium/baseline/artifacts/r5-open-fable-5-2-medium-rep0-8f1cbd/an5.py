import pandas as pd, numpy as np
pd.set_option('display.width',250)
for d in [3,4]:
    p=pd.read_csv(f'datasets/round5/prices_round_5_day_{d}.csv',sep=';')
    q=p[p['product']=='PRODUCT_680558'].reset_index(drop=True)
    m=q.mid_price
    for a in range(0,10000,1000):
        y=m[a:a+1000]; print(d,a,'frac10',(y%10==0).mean().round(2),'frac100',(y%100==0).mean().round(2),'sd diff',y.diff().std().round(1),'spr',(q.ask_price_1-q.bid_price_1)[a:a+1000].mean().round(1))
cols=['timestamp','bid_price_1','bid_volume_1','bid_price_2','bid_volume_2','ask_price_1','ask_volume_1','ask_price_2','ask_volume_2','mid_price']
print(q.loc[5010:5060,cols].to_string())
off=q[(q.mid_price%100!=0)&(q.index>5000)]
print(off[cols].head(30).to_string())
