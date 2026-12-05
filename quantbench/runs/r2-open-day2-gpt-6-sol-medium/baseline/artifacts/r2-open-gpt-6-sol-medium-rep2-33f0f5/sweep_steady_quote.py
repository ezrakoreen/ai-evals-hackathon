import itertools,json,subprocess
from pathlib import Path
base=Path('trader.py').read_text()
out=[]
for bi,si in itertools.product([1,2,3,4],[1,2,3,4]):
 code=base.replace('bid + 1 < ask',f'bid + {bi} < ask').replace('Order(p, bid + 1, buy_size)',f'Order(p, bid + {bi}, buy_size)')
 code=code.replace('ask - 1 > bid',f'ask - {si} > bid').replace('ask - 1 >= fair + 2',f'ask - {si} >= fair + 2').replace('Order(p, ask - 1, -min(pos, 20))',f'Order(p, ask - {si}, -min(pos, 20))')
 Path('candidate_sweep.py').write_text(code)
 p=subprocess.run(['bin/evaluate','candidate_sweep.py','--dataset','datasets/round2','--day','-1','--day','0','--day','1','--json'],capture_output=True,text=True)
 if p.returncode:print('ERROR',p.stderr,flush=True);continue
 d=json.loads(p.stdout);a=[z['pnl_by_product']['PRODUCT_868006'] for z in d]
 out.append({'params':[bi,si],'pnls':a,'mean':sum(a)/3})
 print(bi,si,a,round(sum(a)/3),flush=True)
Path('sweep_steady_quote_results.json').write_text(json.dumps(out,indent=2))
