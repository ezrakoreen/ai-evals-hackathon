import json
import subprocess
from pathlib import Path

V='PRODUCT_062308'; BASE=Path('trader.py').read_text()
forms=[]
for offset in [6,6.5,7,7.5,8,8.5]:
 forms.append((f'fixed_{offset}',f'int(mid - {offset})',f'int(mid + {offset} + 0.999)'))
for inside in [0,1,2,3]:
 forms.append((f'inside_{inside}',f'(max(bids)+{inside} if bids and asks else int(mid-7))',f'(min(asks)-{inside} if bids and asks else int(mid+7+0.999))'))
for cap in [0,1,2]:
 forms.append((f'cap_{cap}',f'(max(int(mid-7),max(bids)+{cap}) if bids and asks else int(mid-7))',f'(min(int(mid+7+0.999),min(asks)-{cap}) if bids and asks else int(mid+7+0.999))'))
for name,buy,sell in forms:
 code=BASE.replace('int(mid - 7)',buy).replace('int(mid + 7 + 0.999)',sell)
 Path('quote_candidate.py').write_text(code)
 r=subprocess.run(['bin/evaluate','quote_candidate.py','--dataset','datasets/round2','--day','-1','--day','0','--day','1','--products','--json'],capture_output=True,text=True)
 try:
  j=json.loads(r.stdout);v=[x['pnl_by_product'][V] for x in j]
  print(name,v,round(sum(v)/3,1),flush=True)
 except Exception:print('ERROR',name,r.stdout,r.stderr,flush=True)
