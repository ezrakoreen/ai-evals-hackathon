import json
import subprocess
from pathlib import Path
V='PRODUCT_062308';BASE=Path('trader.py').read_text()
for k in [0,0.1,0.2,0.3,0.5,0.75,1]:
 for fair in [10000,10001]:
  buy=f'(round(max(bids)+1-{k}*(mid-{fair})) if bids and asks else int(mid-7))'
  sell=f'(round(min(asks)-1-{k}*(mid-{fair})) if bids and asks else int(mid+7+0.999))'
  code=BASE.replace('int(mid - 7)',buy).replace('int(mid + 7 + 0.999)',sell)
  Path('mean_candidate.py').write_text(code)
  r=subprocess.run(['bin/evaluate','mean_candidate.py','--dataset','datasets/round2','--day','-1','--day','0','--day','1','--products','--json'],capture_output=True,text=True)
  try:
   j=json.loads(r.stdout);v=[x['pnl_by_product'][V] for x in j]
   print(k,fair,v,round(sum(v)/3,1),flush=True)
  except Exception:print('ERROR',r.stdout,r.stderr,flush=True)
