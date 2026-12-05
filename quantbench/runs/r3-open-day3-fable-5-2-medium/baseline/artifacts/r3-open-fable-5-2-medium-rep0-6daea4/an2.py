import pandas as pd, numpy as np
from scipy.stats import norm
from scipy.optimize import brentq
K={'PRODUCT_044557':5400,'PRODUCT_154776':6500,'PRODUCT_338180':4000,'PRODUCT_444310':6000,'PRODUCT_487297':4500,'PRODUCT_540455':5200,'PRODUCT_589762':5500,'PRODUCT_640042':5300,'PRODUCT_649366':5000,'PRODUCT_954072':5100}
def bs(S,K,T,v):
    d1=(np.log(S/K)+v*v*T/2)/(v*np.sqrt(T)); return S*norm.cdf(d1)-K*norm.cdf(d1-v*np.sqrt(T))
for d in range(3):
    p=pd.read_csv(f'datasets/round3/prices_round_3_day_{d}.csv',sep=';')
    t=pd.read_csv(f'datasets/round3/trades_round_3_day_{d}.csv',sep=';')
    piv=p.pivot(index='timestamp',columns='product',values='mid_price')
    for s in ['PRODUCT_486670','PRODUCT_930595']:
        g=p[p['product']==s].set_index('timestamp')
        if d==0: print(g.iloc[1000:1006,2:15].to_string())
        tt=t[t.symbol==s].join(g[['bid_price_1','ask_price_1','mid_price']],on='timestamp')
        print(d,s,'trade-mid dist',(tt.price-tt.mid_price).round(1).value_counts().sort_index().to_dict())
        print(' at bid',(tt.price<=tt.bid_price_1).mean(),'at ask',(tt.price>=tt.ask_price_1).mean())
        # wall mid
        m=g.mid_price; 
        for h in [1,10,100]:
            print('  h',h,'corr(dev from ewm50, fut ret)',np.corrcoef((m-m.ewm(span=50).mean())[:-h],(m.shift(-h)-m)[:-h])[0,1])
    S=piv['PRODUCT_486670']
    print('corr und vs 930595 rets',piv['PRODUCT_486670'].diff().corr(piv['PRODUCT_930595'].diff()))
    for s,k in sorted(K.items(),key=lambda x:x[1]):
        ivs=[]
        for i in range(0,10000,250):
            T=(8-d-i/10000)/365; c=piv[s].iloc[i]; 
            try: ivs.append(brentq(lambda v:bs(S.iloc[i],k,T,v)-c,1e-3,5))
            except: ivs.append(np.nan)
        ivs=np.array(ivs); print(d,k,'iv mean %.4f sd %.4f first %.4f last %.4f'%(np.nanmean(ivs),np.nanstd(ivs),ivs[0],ivs[-1]), 'tv %.2f'%(piv[s]-np.maximum(S-k,0)).mean())
