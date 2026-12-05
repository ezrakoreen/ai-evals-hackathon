import pandas as pd, numpy as np
for d in range(3):
    p=pd.read_csv(f'datasets/round3/prices_round_3_day_{d}.csv',sep=';')
    t=pd.read_csv(f'datasets/round3/trades_round_3_day_{d}.csv',sep=';')
    if d==0: print(p.head(3).T); print(t.head())
    for s,g in p.groupby('product'):
        m=g.mid_price; sp=(g.ask_price_1-g.bid_price_1)
        r=m.diff().dropna()
        tt=t[t.symbol==s]
        print(d,s,'mid %.1f..%.1f sd %.1f'%(m.iloc[0],m.iloc[-1],m.std()),'spr %.2f'%sp.mean(),'ac1 %.3f'%r.autocorr(1),'retsd %.2f'%r.std(),'vol1 %.1f'%g.bid_volume_1.mean(),'ntr',len(tt),'q',tt.quantity.sum(),'nan',g.bid_price_1.isna().sum(),g.ask_price_1.isna().sum())
