import pandas as pd, numpy as np
p=pd.read_csv('datasets/round5/prices_round_5_day_4.csv',sep=';')
t=pd.read_csv('datasets/round5/trades_round_5_day_4.csv',sep=';')
print(len(t), t.groupby('symbol').quantity.agg(['count','sum']).describe())
x=t.merge(p,left_on=['timestamp','symbol'],right_on=['timestamp','product'])
x['rel']=np.where(x.price>=x.ask_price_1,'ask',np.where(x.price<=x.bid_price_1,'bid','in'))
print(x.rel.value_counts()); print((x.price-x.mid_price).describe())
pd.set_option('display.width',250)
for s in ['PRODUCT_143613','PRODUCT_312594','PRODUCT_939677','PRODUCT_680558','PRODUCT_604147']:
    q=p[p['product']==s]
    print(q.iloc[3000:3030,2:16].to_string())
    d=q.mid_price.diff(); print(d.abs().describe(), d.abs().nlargest(10).values)
