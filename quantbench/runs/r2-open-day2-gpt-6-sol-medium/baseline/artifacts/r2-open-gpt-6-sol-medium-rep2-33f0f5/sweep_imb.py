import itertools,json,subprocess
from pathlib import Path
base=Path('trader.py').read_text()
out=[]
for c1,c2 in itertools.product([0,1,2,3,4],[0,1,2,3,4]):
 code=base.replace("            center = 10000 + FOLLOW", "            vb = sum(depth.buy_orders.values())\n            va = -sum(depth.sell_orders.values())\n            imbalance = (vb-va)/(vb+va) if vb+va else 0\n            b1 = depth.buy_orders[max(depth.buy_orders)] if depth.buy_orders else 0\n            a1 = -depth.sell_orders[min(depth.sell_orders)] if depth.sell_orders else 0\n            imbalance1 = (b1-a1)/(b1+a1) if b1+a1 else 0\n            center = 10000 + "+str(c1)+"*imbalance + "+str(c2)+"*imbalance1 + FOLLOW")
 Path('candidate_sweep.py').write_text(code)
 p=subprocess.run(['bin/evaluate','candidate_sweep.py','--dataset','datasets/round2','--day','-1','--day','0','--day','1','--json'],capture_output=True,text=True)
 if p.returncode:print('ERROR',p.stderr,flush=True);continue
 d=json.loads(p.stdout);a=[z['pnl_by_product']['PRODUCT_062308'] for z in d]
 out.append({'params':[c1,c2],'pnls':a,'mean':sum(a)/3})
 print(c1,c2,a,round(sum(a)/3),flush=True)
Path('sweep_imb_results.json').write_text(json.dumps(out,indent=2))
