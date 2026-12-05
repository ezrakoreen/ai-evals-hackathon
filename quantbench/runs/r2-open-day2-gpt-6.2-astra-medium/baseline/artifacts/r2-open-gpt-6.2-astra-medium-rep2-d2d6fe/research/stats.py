import pandas as pd,numpy as np
for day in [-1,0,1]:
 p=pd.read_csv(f'datasets/round2/prices_round_2_day_{day}.csv',sep=';')
 t=pd.read_csv(f'datasets/round2/trades_round_2_day_{day}.csv',sep=';')
 for prod,g in p.groupby('product'):
  two=g.bid_price_1.notna()&g.ask_price_1.notna();m=g.loc[two,'mid_price'];x=g.loc[two,'timestamp'].values/100
  print(day,prod,'two-sided',len(m),'mean sd',m.mean(),m.std(),'trend',np.polyfit(x,m,1),'detrend sd',np.std(m-x*.1) if prod.endswith('868006') else 0,'spreads',(g.ask_price_1-g.bid_price_1).value_counts().head(6).to_dict())
  tt=t[t.symbol==prod];print('trades',len(tt),'qty',tt.quantity.sum(),'size',tt.quantity.describe().to_dict())
