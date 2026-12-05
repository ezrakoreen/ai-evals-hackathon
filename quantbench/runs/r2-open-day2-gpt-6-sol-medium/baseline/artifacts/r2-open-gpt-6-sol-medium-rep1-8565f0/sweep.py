import itertools
import json
import subprocess
from pathlib import Path
V='PRODUCT_062308'

TEMPLATE = '''from datamodel import Order, TradingState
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
    e=t[0]+{alpha}*(m-t[0]);c=m+{smooth}*(e-m)
    p=state.position.get(V,0); q=[]
    if L-p>0:q.append(Order(V,math.floor(c-{offset}-{skew}*p),L-p))
    if L+p>0:q.append(Order(V,math.ceil(c+{offset}-{skew}*p),-L-p))
    o[V]=q
    return o,0,json.dumps([e])
  return o,0,state.traderData
'''

out=[]
for offset,smooth,alpha,skew in itertools.product([3,5,7,9,11],[0,0.5,1],[0.05],[0,0.025,0.05]):
 if smooth==0 and skew not in [0,0.05]:continue
 p=Path('candidate.py');code=TEMPLATE
 for name,value in [('offset',offset),('smooth',smooth),('alpha',alpha),('skew',skew)]:code=code.replace('{'+name+'}',str(value))
 p.write_text(code)
 r=subprocess.run(['bin/evaluate','candidate.py','--dataset','datasets/round2','--day','-1','--day','0','--day','1','--products','--json'],capture_output=True,text=True)
 try:
  j=json.loads(r.stdout)
  v=[x['pnl_by_product'][V] for x in j]
  out.append((round(sum(v)/3,1),offset,smooth,alpha,skew,v))
  print(out[-1],flush=True)
 except Exception:print('ERROR',r.stdout,r.stderr,flush=True)
print('TOP')
for x in sorted(out,reverse=True)[:20]:print(x)
