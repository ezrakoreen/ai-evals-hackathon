import itertools,json,re,subprocess
from pathlib import Path
base=Path('trader.py').read_text();results=[]
for follow,period,skew in itertools.product([0,0.25,0.5,0.75,1.0,1.25],[10,50,200],[4,8,12]):
 code=base
 for k,v in {'FOLLOW':follow,'EMA_PERIOD':period,'SKEW':skew}.items():code=re.sub(r'^'+k+r' = .*$',f'{k} = {v}',code,flags=re.M)
 Path('candidate_trader.py').write_text(code)
 p=subprocess.run(['bin/evaluate','candidate_trader.py','--dataset','datasets/round1','--day','-2','--day','-1','--day','0','--json'],capture_output=True,text=True)
 if p.returncode:print('ERR',follow,period,skew,p.stdout[-300:],flush=True);continue
 v=json.loads(p.stdout);pnls=[r['pnl_by_product']['PRODUCT_062308'] for r in v]
 results.append((round(sum(pnls)/3,1),min(pnls),follow,period,skew,pnls))
 if len(results)%18==0:print('progress',len(results),flush=True)
for row in sorted(results,reverse=True)[:30]:print(row)
