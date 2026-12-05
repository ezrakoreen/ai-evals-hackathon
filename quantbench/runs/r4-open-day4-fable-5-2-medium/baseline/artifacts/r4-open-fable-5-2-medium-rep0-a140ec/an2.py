import pandas as pd, numpy as np
for d in (1,2,3):
    p=pd.read_csv(f'datasets/round4/prices_round_4_day_{d}.csv',sep=';')
    t=pd.read_csv(f'datasets/round4/trades_round_4_day_{d}.csv',sep=';')
    u=p[p['product']=='PRODUCT_486670'].set_index('timestamp')
    m=u.mid_price.values
    for who,col in (('BOT_001','buyer'),('BOT_004','buyer'),('BOT_003','buyer')):
        e=t[(t[col]==who)&(t.symbol=='PRODUCT_486670')]
        idx=(e.timestamp//100).values
        idx=idx[(idx>5)&(idx<9900)]
        print(d,who,len(idx),[round(np.mean(m[idx+k]-m[idx-1]),2) for k in (-5,-2,0,1,2,5,10,20,50,100)], 'px-mid(t)',round((e.price-u.mid_price.reindex(e.timestamp).values).mean(),2),'q',e.quantity.mean())
    # MM stats: mid autocorr, book structure
    print(u[['bid_price_1','bid_volume_1','bid_price_2','bid_volume_2','ask_price_1','ask_volume_1','ask_price_2','ask_volume_2']].head(3))
    v=p[p['product']=='PRODUCT_930595'].set_index('timestamp')
    print(v[['bid_price_1','bid_volume_1','bid_price_2','bid_volume_2','ask_price_1','ask_volume_1','ask_price_2','ask_volume_2']].head(3))
    print(t[t.symbol=='PRODUCT_930595'].head(4))
