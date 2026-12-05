import pandas as pd, numpy as np
p=pd.read_csv('datasets/round4/prices_round_4_day_1.csv',sep=';')
pd.set_option('display.width',250)
for s in ('PRODUCT_486670','PRODUCT_930595','PRODUCT_338180','PRODUCT_649366'):
    u=p[p['product']==s].reset_index(drop=True)
    u['sp']=u.ask_price_1-u.bid_price_1
    print(s,u.sp.value_counts().sort_index().to_dict())
    c=['bid_price_3','bid_volume_3','bid_price_2','bid_volume_2','bid_price_1','bid_volume_1','ask_price_1','ask_volume_1','ask_price_2','ask_volume_2','ask_price_3','ask_volume_3']
    print(u[u.sp<u.sp.median()][c].head(8).to_string())
    print(u[c].iloc[100:106].to_string())
