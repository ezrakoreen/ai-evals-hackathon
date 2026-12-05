import pandas as pd, numpy as np
d=2
df=pd.read_csv(f"datasets/round5/prices_round_5_day_{d}.csv",sep=";")
tr=pd.read_csv(f"datasets/round5/trades_round_5_day_{d}.csv",sep=";")
m=tr.merge(df[['timestamp','product','mid_price','bid_price_1','ask_price_1']],left_on=['timestamp','symbol'],right_on=['timestamp','product'])
m['rel']=m.price-m.mid_price
print(len(tr), "trades/day"); print(m.rel.describe())
print((m.price>=m.ask_price_1).mean(),(m.price<=m.bid_price_1).mean())
print(m.groupby('symbol').size().describe())
# group 7 deviation predicts returns?
P=df.pivot(index='timestamp',columns='product',values='mid_price')
g7=["PRODUCT_"+p for p in "242760 357868 382922 604147 647030".split()]
dev=P[g7].sum(axis=1)-50000
for p in g7:
    for h in (1,5):
        f=P[p].shift(-h)-P[p]
        print(p,h,round(np.corrcoef(dev[:-h],f[:-h])[0,1],3), "beta",round(np.polyfit(dev[:-h],f[:-h],1)[0],3))
