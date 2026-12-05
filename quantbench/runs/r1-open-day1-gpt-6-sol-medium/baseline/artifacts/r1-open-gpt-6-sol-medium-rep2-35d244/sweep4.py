import itertools,json,re,subprocess
from pathlib import Path
base=Path('trader.py').read_text();results=[]
for size,skew,take in itertools.product([5,10,20,40,80,160],[4,8,12,16,24],[1,2,3]):
 code=base
 for k,v in {'QUOTE_SIZE':size,'SKEW':skew,'TAKE_DISTANCE':take}.items():code=re.sub(r'^'+k+r' = .*$',f'{k} = {v}',code,flags=re.M)
 Path('candidate_trader.py').write_text(code)
 p=subprocess.run(['bin/evaluate','candidate_trader.py','--dataset','datasets/round1','--day','-2','--day','-1','--day','0','--json'],capture_output=True,text=True)
 if p.returncode:print('ERR',size,skew,take,p.stdout[-300:],flush=True);continue
 v=json.loads(p.stdout);pnls=[r['pnl_by_product']['PRODUCT_062308'] for r in v]
 results.append((round(sum(pnls)/3,1),min(pnls),size,skew,take,pnls))
 if len(results)%30==0:print('progress',len(results),flush=True)
for row in sorted(results,reverse=True)[:30]:print(row)
