import json
import subprocess
from pathlib import Path

V='PRODUCT_062308'; G='PRODUCT_868006'
BASE=Path('trader.py').read_text()
for tick_cap in [0,10,25,50,100,200,500]:
 for improve in [0,2,5]:
  if tick_cap==0 and improve>0:continue
  code=BASE.replace('orders[GROWTH] = [Order(GROWTH, max(book.sell_orders), quantity)]',
    f'''if state.timestamp < {tick_cap*100} and book.buy_orders:
                    orders[GROWTH] = [Order(GROWTH, max(book.buy_orders) + {improve}, quantity)]
                else:
                    orders[GROWTH] = [Order(GROWTH, max(book.sell_orders), quantity)]''')
  Path('growth_candidate.py').write_text(code)
  r=subprocess.run(['bin/evaluate','growth_candidate.py','--dataset','datasets/round2','--day','-1','--day','0','--day','1','--products','--json'],capture_output=True,text=True)
  try:
   j=json.loads(r.stdout);v=[x['pnl_by_product'][G] for x in j]
   print(tick_cap,improve,v,round(sum(v)/3,1),flush=True)
  except Exception:print('ERROR',r.stdout,r.stderr,flush=True)
