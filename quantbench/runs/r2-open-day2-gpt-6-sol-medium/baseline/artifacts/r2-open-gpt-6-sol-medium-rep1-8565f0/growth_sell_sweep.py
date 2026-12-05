import json
import subprocess
from pathlib import Path
G='PRODUCT_868006'; BASE=Path('trader.py').read_text()
for buy in [2,3,4]:
 for sell in [0,1,2,3]:
  code=BASE.replace('max(book.buy_orders) + 3',f'max(book.buy_orders) + {buy}').replace('min(book.sell_orders) - 1',f'min(book.sell_orders) - {sell}')
  Path('growth_sell_candidate.py').write_text(code)
  r=subprocess.run(['bin/evaluate','growth_sell_candidate.py','--dataset','datasets/round2','--day','-1','--day','0','--day','1','--products','--json'],capture_output=True,text=True)
  try:
   j=json.loads(r.stdout);v=[x['pnl_by_product'][G] for x in j]
   print(buy,sell,v,round(sum(v)/3,1),flush=True)
  except Exception:print('ERROR',r.stdout,r.stderr,flush=True)
