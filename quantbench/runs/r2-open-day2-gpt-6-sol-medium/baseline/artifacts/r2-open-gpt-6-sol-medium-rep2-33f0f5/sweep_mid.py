import json,subprocess
from pathlib import Path
base=Path('trader.py').read_text()
out=[]
for c in [-.5,-.25,0,.1,.2,.4,.6,1]:
 code=base.replace("            center = 10000 + FOLLOW", "            local = (mid-data['ema']) if depth.buy_orders and depth.sell_orders else 0\n            center = 10000 + "+str(c)+"*local + FOLLOW")
 Path('candidate_sweep.py').write_text(code)
 p=subprocess.run(['bin/evaluate','candidate_sweep.py','--dataset','datasets/round2','--day','-1','--day','0','--day','1','--json'],capture_output=True,text=True)
 if p.returncode:print('ERROR',p.stderr,flush=True);continue
 d=json.loads(p.stdout);a=[z['pnl_by_product']['PRODUCT_062308'] for z in d]
 out.append({'param':c,'pnls':a,'mean':sum(a)/3})
 print(c,a,round(sum(a)/3),flush=True)
Path('sweep_mid_results.json').write_text(json.dumps(out,indent=2))
