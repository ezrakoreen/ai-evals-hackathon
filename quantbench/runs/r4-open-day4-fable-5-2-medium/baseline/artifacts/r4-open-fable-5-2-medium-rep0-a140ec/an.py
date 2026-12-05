import pandas as pd, numpy as np
P=[];T=[]
for d in (1,2,3):
    p=pd.read_csv(f'datasets/round4/prices_round_4_day_{d}.csv',sep=';'); p['day']=d;P.append(p)
    t=pd.read_csv(f'datasets/round4/trades_round_4_day_{d}.csv',sep=';'); t['day']=d;T.append(t)
p=pd.concat(P);t=pd.concat(T)
print(t.head());print(p.groupby('product').agg(mid=('mid_price','mean'),sp=('ask_price_1',lambda x:0)).T)
p['sp']=p.ask_price_1-p.bid_price_1
print(p.groupby(['product','day']).agg(mid0=('mid_price','first'),mid1=('mid_price','last'),sp=('sp','mean'),bv=('bid_volume_1','mean')).round(1))
mid=p.set_index(['day','product','timestamp']).mid_price
bb=p.set_index(['day','product','timestamp']).bid_price_1
ba=p.set_index(['day','product','timestamp']).ask_price_1
def fut(r,h):
    try: return mid.get((r.day,r.symbol,min(r.timestamp+h*100,999900)))
    except: return np.nan
t['m0']=[mid.get((a,b,c)) for a,b,c in zip(t.day,t.symbol,t.timestamp)]
for h in (10,100,1000):
    t[f'f{h}']=[mid.get((a,b,min(c+h*100,999900))) for a,b,c in zip(t.day,t.symbol,t.timestamp)]-t.m0
t['side']=np.sign(t.price-t.m0)
rows=[]
for role in ('buyer','seller'):
    g=t.groupby([role,'symbol','day']).agg(n=('quantity','size'),q=('quantity','sum'),edge=('side','mean'),f10=('f10','mean'),f100=('f100','mean'),f1000=('f1000','mean')).round(2)
    g=g[g.n>=5]
    pd.set_option('display.width',200,'display.max_rows',500)
    print(role);print(g)
