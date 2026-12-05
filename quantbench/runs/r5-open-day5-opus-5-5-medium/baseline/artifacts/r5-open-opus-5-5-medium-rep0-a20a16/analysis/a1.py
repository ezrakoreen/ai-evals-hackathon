import pandas as pd, numpy as np
groups = {1:"003705 290478 307183 518453 733683",2:"046681 416661 527534 662689 759997",3:"062989 532351 707181 723972 917778",4:"066469 108575 391641 395477 899479",5:"099436 557437 688338 707831 794973",6:"143613 146130 515656 575996 680558",7:"242760 357868 382922 604147 647030",8:"312594 313388 553894 874650 939677",9:"388404 456121 462876 522510 693287",10:"489132 496179 617212 972402 973630"}
dfs=[pd.read_csv(f"datasets/round5/prices_round_5_day_{d}.csv",sep=";") for d in (2,3,4)]
df=pd.concat(dfs)
df['spread']=df.ask_price_1-df.bid_price_1
for g,ps in groups.items():
    for p in ps.split():
        s=df[df['product']=="PRODUCT_"+p]
        out=[]
        for d in (2,3,4):
            m=s[s.day==d].mid_price.values
            r=np.diff(m)
            ac=np.corrcoef(r[:-1],r[1:])[0,1]
            out.append(f"d{d}: {m[0]:.0f}->{m[-1]:.0f} sd{r.std():.2f} ac{ac:+.2f}")
        print(g,p,f"spr {s.spread.median():.0f}",f"bv{s.bid_volume_1.median():.0f}"," | ".join(out))
