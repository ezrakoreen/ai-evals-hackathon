import json
import subprocess
from pathlib import Path
V='PRODUCT_062308';BASE=Path('trader.py').read_text()
for units in [2,5,10,20,40,60]:
 code=BASE.replace('result.append(Order(VARIABLE, buy_price, buy_qty))',
  f'''if bids and asks and buy_qty > {units}:
                        result.append(Order(VARIABLE, buy_price + 1, {units}))
                        result.append(Order(VARIABLE, buy_price, buy_qty - {units}))
                    else:
                        result.append(Order(VARIABLE, buy_price, buy_qty))''')
 code=code.replace('result.append(Order(VARIABLE, sell_price, -sell_qty))',
  f'''if bids and asks and sell_qty > {units}:
                        result.append(Order(VARIABLE, sell_price - 1, -{units}))
                        result.append(Order(VARIABLE, sell_price, -(sell_qty - {units})))
                    else:
                        result.append(Order(VARIABLE, sell_price, -sell_qty))''')
 Path('split_candidate.py').write_text(code)
 r=subprocess.run(['bin/evaluate','split_candidate.py','--dataset','datasets/round2','--day','-1','--day','0','--day','1','--products','--json'],capture_output=True,text=True)
 try:
  j=json.loads(r.stdout);v=[x['pnl_by_product'][V] for x in j]
  print(units,v,round(sum(v)/3,1),flush=True)
 except Exception:print('ERROR',r.stdout,r.stderr,flush=True)
