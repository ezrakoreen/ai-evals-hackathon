import pandas as pd, numpy as np
m=pd.read_pickle('mid.pkl')
for s in ['143613','312594','939677','680558']:
    x=m['PRODUCT_'+s]
    for d in range(3):
        y=x.iloc[d*10000:(d+1)*10000]; dd=y.diff().dropna()
        print(s,d,'vals',dd.round(1).value_counts().head(8).to_dict(), 'mod10',(y%10).value_counts().head(4).to_dict())
    print(x.iloc[25000:25040].values)
