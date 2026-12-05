import pandas as pd, numpy as np
ds=[pd.read_csv(f'datasets/round5/prices_round_5_day_{d}.csv',sep=';') for d in (2,3,4)]
G=[l.split() for l in """003705 290478 307183 518453 733683
046681 416661 527534 662689 759997
062989 532351 707181 723972 917778
066469 108575 391641 395477 899479
099436 557437 688338 707831 794973
143613 146130 515656 575996 680558
242760 357868 382922 604147 647030
312594 313388 553894 874650 939677
388404 456121 462876 522510 693287
489132 496179 617212 972402 973630""".split('\n')]
pd.set_option('display.width',250)
mids=[d.pivot(index='timestamp',columns='product',values='mid_price') for d in ds]
for m in mids: m.columns=[c[8:] for c in m.columns]
print('start/end', [(m.iloc[0].round(0).tolist()[:5], m.iloc[-1].tolist()[:5]) for m in mids])
R=[m.diff().dropna() for m in mids]
# all-pair lead-lag
for di,r in enumerate(R):
    x=r.values; x=(x-x.mean(0))/x.std(0)
    c0=x.T@x/len(x)
    out=[]
    for lag in (1,2,5):
        c=x[:-lag].T@x[lag:]/(len(x)-lag)  # c[i,j]: i leads j
        idx=np.argwhere(np.abs(c)>0.04)
        for i,j in idx: out.append((lag,r.columns[i],r.columns[j],round(c[i,j],3)))
    print('day',di,'leadlag',out[:60])
    idx=np.argwhere(np.triu(np.abs(c0),1)>0.05)
    print(' contemp',[(r.columns[i],r.columns[j],round(c0[i,j],3)) for i,j in idx])
