import pandas as pd, numpy as np
dfs=[pd.read_csv(f"datasets/round5/prices_round_5_day_{d}.csv",sep=";") for d in (2,3,4)]
for d,df in zip((2,3,4),dfs):
    P=df.pivot(index='timestamp',columns='product',values='mid_price')
    g7=["PRODUCT_"+p for p in "242760 357868 382922 604147 647030".split()]
    s=P[g7].sum(axis=1)
    print(d,"g7 sum mean",s.mean(),"sd",s.std(),"ac1",s.autocorr(1),"ac10",s.autocorr(10))
    a=P.PRODUCT_046681+P.PRODUCT_662689; b=P.PRODUCT_416661+P.PRODUCT_527534; c=P.PRODUCT_046681-P.PRODUCT_759997
    for n,x in (("046681+662689",a),("416661+527534",b),("046681-759997",c)):
        print(d,n,"mean",round(x.mean(),1),"sd",round(x.std(),2),"ac1",round(x.autocorr(1),3),"ac50",round(x.autocorr(50),3),"range",x.min(),x.max())
