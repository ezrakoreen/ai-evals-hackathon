import pandas as pd, numpy as np
for d in range(3):
    p=pd.read_csv(f'datasets/round3/prices_round_3_day_{d}.csv',sep=';')
    m=p[p['product']=='PRODUCT_486670'].mid_price.values
    for h in [1,10,100,500]:
        r=np.diff(np.log(m[::h])); print(d,h,'ann vol %.3f'%(r.std()*np.sqrt(10000/h*365)))
