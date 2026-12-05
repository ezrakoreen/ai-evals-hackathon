import pandas as pd, numpy as np
from scipy.stats import norm
from scipy.optimize import brentq
K={"PRODUCT_044557":5400,"PRODUCT_338180":4000,"PRODUCT_487297":4500,"PRODUCT_540455":5200,"PRODUCT_589762":5500,"PRODUCT_640042":5300,"PRODUCT_649366":5000,"PRODUCT_954072":5100}
def bs(S,K,T,s):
    d1=(np.log(S/K)+.5*s*s*T)/(s*np.sqrt(T)); return S*norm.cdf(d1)-K*norm.cdf(d1-s*np.sqrt(T))
for d in [0,1,2]:
    p=pd.read_csv(f'datasets/round3/prices_round_3_day_{d}.csv',sep=';')
    m=p.pivot(index='timestamp',columns='product',values='mid_price')
    S=m['PRODUCT_486670']
    print(d,'und ret std/tick',np.log(S).diff().std(), 'ann daily vol',np.log(S).diff().std()*100)
    for k,v in K.items():
        ivs=[]
        for ts in list(m.index[::500]):
            T=(8-d-ts/1e6)
            try: ivs.append(brentq(lambda s:bs(S[ts],v,T,s)-m[k][ts],1e-5,1))
            except Exception: ivs.append(np.nan)
        print(v,np.round(np.nanmean(ivs),5),np.round(np.nanstd(ivs),5),np.round(ivs[::5],5))
    # 930595 lag relation
    x=m['PRODUCT_930595']; print('hp mean',x.mean(), 'corr w und ret',x.diff().corr(S.diff()))
