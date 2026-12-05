import json
import subprocess
from pathlib import Path
V='PRODUCT_062308';BASE=Path('trader.py').read_text()
for est in ['skip',6,7,8,9,10,12]:
 code=BASE
 if est=='skip':code=code.replace('if mid is not None:', 'if mid is not None and bids and asks:')
 else:code=code.replace('max(bids) + 8',f'max(bids) + {est}').replace('min(asks) - 8',f'min(asks) - {est}')
 Path('one_side_candidate.py').write_text(code)
 r=subprocess.run(['bin/evaluate','one_side_candidate.py','--dataset','datasets/round2','--day','-1','--day','0','--day','1','--products','--json'],capture_output=True,text=True)
 try:
  j=json.loads(r.stdout);v=[x['pnl_by_product'][V] for x in j]
  print(est,v,round(sum(v)/3,1),flush=True)
 except Exception:print('ERROR',r.stdout,r.stderr,flush=True)
