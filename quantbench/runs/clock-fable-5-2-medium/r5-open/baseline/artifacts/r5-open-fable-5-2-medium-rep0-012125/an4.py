import pandas as pd, numpy as np
res=[]
for d in (2,3,4):
    p=pd.read_csv(f'datasets/round5/prices_round_5_day_{d}.csv',sep=';')
    t=pd.read_csv(f'datasets/round5/trades_round_5_day_{d}.csv',sep=';')
    m=p.pivot(index='timestamp',columns='product',values='mid_price')
    bb=p.pivot(index='timestamp',columns='product',values='bid_price_1'); ba=p.pivot(index='timestamp',columns='product',values='ask_price_1')
    t['mid']=[m.at[ts,s] for ts,s in zip(t.timestamp,t.symbol)]
    t['side']=np.sign(t.price-t.mid)
    for h in (1,5,20,100,500):
        fut=m.shift(-h)
        t[f'f{h}']=[fut.at[ts,s] for ts,s in zip(t.timestamp,t.symbol)]-t.mid
    t['day']=d; res.append(t)
    print(d,'trades/ts',t.groupby('timestamp').size().describe()[['count','mean','max']].tolist(), 'side0',(t.side==0).mean())
t=pd.concat(res)
for h in (1,5,20,100,500):
    x=t.dropna(subset=[f'f{h}'])
    print(h,'mean signed fut move',(x.side*x[f'f{h}']).mean().round(3),'se',((x.side*x[f'f{h}']).std()/np.sqrt(len(x))).round(3))
print(t.quantity.value_counts().head(8).to_dict())
print(t.groupby('symbol').apply(lambda x:(x.side*x.f20).mean()).round(2).sort_values().iloc[[0,1,2,3,-4,-3,-2,-1]])
# trade time clustering
print(t[t.day==2].timestamp.value_counts().head(5))
print((t.timestamp%1000).value_counts().head(5))
