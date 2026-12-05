import json
import subprocess
from pathlib import Path
V='PRODUCT_062308'; BASE=Path('trader.py').read_text()
for bi in [1,2,3]:
 for si in [1,2,3]:
  buy=f'(max(bids)+{bi} if bids and asks else int(mid-7))'
  sell=f'(min(asks)-{si} if bids and asks else int(mid+7+0.999))'
  code=BASE.replace('int(mid - 7)',buy).replace('int(mid + 7 + 0.999)',sell)
  Path('side_candidate.py').write_text(code)
  r=subprocess.run(['bin/evaluate','side_candidate.py','--dataset','datasets/round2','--day','-1','--day','0','--day','1','--products','--json'],capture_output=True,text=True)
  try:
   j=json.loads(r.stdout);v=[x['pnl_by_product'][V] for x in j]
   print(bi,si,v,round(sum(v)/3,1),flush=True)
  except Exception:print('ERROR',r.stdout,r.stderr,flush=True)
