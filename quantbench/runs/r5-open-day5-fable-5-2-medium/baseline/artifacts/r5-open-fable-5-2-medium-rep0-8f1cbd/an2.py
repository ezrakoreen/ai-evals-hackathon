import pandas as pd, numpy as np
ps=[pd.read_csv(f'datasets/round5/prices_round_5_day_{d}.csv',sep=';') for d in [2,3,4]]
p=pd.concat(ps); p['t']=(p.day-2)*1000000+p.timestamp
m=p.pivot(index='t',columns='product',values='mid_price'); m.to_pickle('mid.pkl')
G="""003705 290478 307183 518453 733683
046681 416661 527534 662689 759997
062989 532351 707181 723972 917778
066469 108575 391641 395477 899479
099436 557437 688338 707831 794973
143613 146130 515656 575996 680558
242760 357868 382922 604147 647030
312594 313388 553894 874650 939677
388404 456121 462876 522510 693287
489132 496179 617212 972402 973630""".split('\n')
G=[['PRODUCT_'+x for x in g.split()] for g in G]
r=m.diff().dropna()
np.set_printoptions(linewidth=200,precision=3,suppress=True)
for g in G:
    print(g); print(r[g].corr().values)
    w,v=np.linalg.eigh(np.cov(m[g].values.T)); print('level eig',w, v[:,0])
    w,v=np.linalg.eigh(np.cov(r[g].values.T)); print('ret eig',w, v[:,0])
# lead-lag all pairs
c=r.values; c=(c-c.mean(0))/c.std(0)
for L in [1,2,5]:
    cc=c[:-L].T@c[L:]/len(c)
    idx=np.argsort(-np.abs(cc).ravel())[:15]
    print('lag',L,[(m.columns[i//50][-6:],m.columns[i%50][-6:],round(cc.ravel()[i],3)) for i in idx])
# long-horizon autocorr
for h in [10,100,1000]:
    x=m.diff(h).dropna().iloc[::h]
    print(h, {k[-6:]:round(x[k].autocorr(1),2) for k in m.columns if abs(x[k].autocorr(1))>(0.1 if h<1000 else .4)})
