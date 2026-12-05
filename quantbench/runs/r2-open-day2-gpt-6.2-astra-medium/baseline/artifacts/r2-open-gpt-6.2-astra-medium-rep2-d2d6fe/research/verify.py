import csv,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from trader import Trader
from datamodel import TradingState,OrderDepth,Observation
count=0
for day in [-1,0,1]:
 with open(f'datasets/round2/prices_round_2_day_{day}.csv') as f:
  rows=list(csv.DictReader(f,delimiter=';'))
 for row in rows[::97]:
  book=OrderDepth()
  for side,target,sign in [('bid',book.buy_orders,1),('ask',book.sell_orders,-1)]:
   for i in [1,2,3]:
    if row[f'{side}_price_{i}']:
     target[int(float(row[f'{side}_price_{i}']))]=sign*int(row[f'{side}_volume_{i}'])
  for pos in [-80,-79,0,79,80]:
   product=row['product'];state=TradingState('',int(row['timestamp']),{}, {product:book},{},{},{product:pos},Observation())
   orders,conv,memory=Trader().run(state)
   assert conv==0 and len(memory)<50000
   json.loads(memory)
   assert sum(max(0,x.quantity) for x in orders[product])<=80-pos
   assert sum(max(0,-x.quantity) for x in orders[product])<=80+pos
   assert all(type(x.quantity)==int and type(x.price)==int for x in orders[product])
   state.traderData=memory;state.timestamp+=100
   Trader().run(state)
   count+=1
for product in ['PRODUCT_062308','PRODUCT_868006']:
 state=TradingState('',0,{}, {product:OrderDepth()},{},{},{},Observation())
 Trader().run(state)
print(f'Passed {count} sampled book/position combinations, serialized-state restarts, and empty books.')
