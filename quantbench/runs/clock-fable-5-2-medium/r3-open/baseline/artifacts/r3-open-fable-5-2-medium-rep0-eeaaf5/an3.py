import pandas as pd, numpy as np
for d in [0,1,2]:
    p=pd.read_csv(f'datasets/round3/prices_round_3_day_{d}.csv',sep=';')
    m=p.pivot(index='timestamp',columns='product',values='mid_price')
    for pr in ['PRODUCT_486670','PRODUCT_930595']:
        S=np.log(m[pr])
        print(d,pr,[round(S.diff(h).std()/np.sqrt(h)*100,5) for h in [1,5,20,100,500,2000]])
    q=p[p['product']=='PRODUCT_930595']
    print(q[['bid_price_1','bid_volume_1','bid_price_2','bid_volume_2','ask_price_1','ask_volume_1','ask_price_2','ask_volume_2']].head(6))
    q=p[p['product']=='PRODUCT_486670']
    print(q[['bid_price_1','bid_volume_1','bid_price_2','bid_volume_2','ask_price_1','ask_volume_1','ask_price_2','ask_volume_2']].head(6))
