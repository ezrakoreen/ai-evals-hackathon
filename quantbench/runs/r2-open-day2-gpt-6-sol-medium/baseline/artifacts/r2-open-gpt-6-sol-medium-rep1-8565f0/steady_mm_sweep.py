import json
import subprocess
from pathlib import Path
G='PRODUCT_868006';BASE=Path('trader.py').read_text()
start=BASE.index('        book = state.order_depths.get(GROWTH)')
end=BASE.index('        book = state.order_depths.get(VARIABLE)')
for floor in [72,75,77,78]:
 for improve in [3,4,5,6,7]:
  block=f'''        book = state.order_depths.get(GROWTH)
        if book:
            p = state.position.get(GROWTH, 0)
            q = []
            if p < LIMIT and book.sell_orders and state.timestamp == 0:
                q.append(Order(GROWTH, max(book.sell_orders), LIMIT-p))
            elif p < LIMIT and book.buy_orders:
                q.append(Order(GROWTH, max(book.buy_orders)+{improve}, LIMIT-p))
            if p > {floor} and book.sell_orders and state.timestamp > 0:
                q.append(Order(GROWTH, min(book.sell_orders)-1, -(p-{floor})))
            if q: orders[GROWTH] = q

'''
  Path('steady_mm_candidate.py').write_text(BASE[:start]+block+BASE[end:])
  r=subprocess.run(['bin/evaluate','steady_mm_candidate.py','--dataset','datasets/round2','--day','-1','--day','0','--day','1','--products','--json'],capture_output=True,text=True)
  try:
   j=json.loads(r.stdout);v=[x['pnl_by_product'][G] for x in j]
   print(floor,improve,v,round(sum(v)/3,1),flush=True)
  except Exception:print('ERROR',r.stdout,r.stderr,flush=True)
