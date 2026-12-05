from datamodel import Order, TradingState
import json, math
G="PRODUCT_868006"; V="PRODUCT_062308"; L=80
class Trader:
 def run(self,state):
  o={}; b=state.order_depths.get(G)
  if b and b.sell_orders:
   p=state.position.get(G,0)
   if p<L:o[G]=[Order(G,max(b.sell_orders),L-p)]
  b=state.order_depths.get(V)
  if b:
   bids=b.buy_orders;asks=b.sell_orders
   if bids and asks:m=(max(bids)+min(asks))/2
   elif bids:m=max(bids)+8
   elif asks:m=min(asks)-8
   else:m=None
   if m is not None:
    t=json.loads(state.traderData) if state.traderData else [m]
    e=t[0]+0.05*(m-t[0]);c=m+1*(e-m)
    p=state.position.get(V,0); q=[]
    if L-p>0:q.append(Order(V,math.floor(c-11-0.05*p),L-p))
    if L+p>0:q.append(Order(V,math.ceil(c+11-0.05*p),-L-p))
    o[V]=q
    return o,0,json.dumps([e])
  return o,0,state.traderData
