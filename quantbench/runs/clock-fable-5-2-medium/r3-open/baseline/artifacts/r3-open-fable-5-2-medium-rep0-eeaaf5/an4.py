import pandas as pd, numpy as np
for pr in ['PRODUCT_486670','PRODUCT_930595']:
  for d in [0,1,2]:
    p=pd.read_csv(f'datasets/round3/prices_round_3_day_{d}.csv',sep=';')
    m=p.pivot(index='timestamp',columns='product',values='mid_price')[pr]
    out=[]
    for N in [50,200,500,1500]:
        dev=m-m.ewm(span=N).mean()
        for h in [100,500,1000]:
            f=m.shift(-h)-m
            ok=f.notna()&(np.arange(len(m))>N)
            b=np.polyfit(dev[ok],f[ok],1)[0]; c=np.corrcoef(dev[ok],f[ok])[0,1]
            out.append(f'N{N}h{h}: b={b:.2f} c={c:.2f}')
    # also dev from day open / running mean
    dev=m-m.expanding().mean(); f=m.shift(-500)-m; ok=f.notna()&(np.arange(len(m))>500)
    out.append(f'expmean h500 b={np.polyfit(dev[ok],f[ok],1)[0]:.2f} c={np.corrcoef(dev[ok],f[ok])[0,1]:.2f} devstd={dev.std():.1f}')
    print(pr,d,' | '.join(out))
