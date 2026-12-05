import itertools, json, re, subprocess
from pathlib import Path
base=Path('trader.py').read_text()
results=[]
for skew, band, take in itertools.product([0,1,2,3,4,6,8,12], [0,1,2], [2,3,5]):
    code=base
    vals={'SKEW':skew,'BAND':band,'TAKE_DISTANCE':take}
    for k,v in vals.items():code=re.sub(r'^'+k+r' = .*$',f'{k} = {v}',code,flags=re.M)
    Path('candidate_trader.py').write_text(code)
    proc=subprocess.run(['bin/evaluate','candidate_trader.py','--dataset','datasets/round1','--day','-2','--day','-1','--day','0','--json'],capture_output=True,text=True)
    if proc.returncode:print('ERROR',skew,band,take,proc.stdout[-500:],flush=True);continue
    v=json.loads(proc.stdout);pnls=[r['pnl_by_product']['PRODUCT_062308'] for r in v]
    results.append((round(sum(pnls)/3,1),min(pnls),skew,band,take,pnls))
    if len(results)%18==0:print('progress',len(results),flush=True)
for row in sorted(results,reverse=True)[:25]:print(row)
