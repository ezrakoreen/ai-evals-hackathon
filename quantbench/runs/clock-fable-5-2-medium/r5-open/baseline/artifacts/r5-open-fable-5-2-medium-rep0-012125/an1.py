import pandas as pd, numpy as np
ds=[pd.read_csv(f'datasets/round5/prices_round_5_day_{d}.csv',sep=';') for d in (2,3,4)]
df=pd.concat(ds)
df['spread']=df.ask_price_1-df.bid_price_1
rows=[]
for p,g in df.groupby('product'):
    r={'p':p,'mid':g.mid_price.mean(),'spr':g.spread.mean(),'bv':g.bid_volume_1.mean()}
    for d,gd in g.groupby('day'):
        m=gd.mid_price.values
        ret=np.diff(m)
        r[f'drift{d}']=m[-1]-m[0]
        r[f'sd{d}']=ret.std()
        r[f'ac{d}']=np.corrcoef(ret[1:],ret[:-1])[0,1]
    rows.append(r)
pd.set_option('display.width',250)
print(pd.DataFrame(rows).round(3).to_string())
