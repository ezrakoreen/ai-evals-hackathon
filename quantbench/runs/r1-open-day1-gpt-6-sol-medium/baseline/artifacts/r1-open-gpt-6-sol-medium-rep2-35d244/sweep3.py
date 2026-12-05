import itertools, json, re, subprocess
from pathlib import Path
base=Path('trader.py').read_text();results=[]
for buffer, improve in itertools.product([0,1,2,3,5,8,10,15,20,30,40], [0,1,2]):
    code=base
    for k,v in {'GROWTH_BUFFER':buffer,'GROWTH_IMPROVE':improve}.items():code=re.sub(r'^'+k+r' = .*$',f'{k} = {v}',code,flags=re.M)
    Path('candidate_trader.py').write_text(code)
    p=subprocess.run(['bin/evaluate','candidate_trader.py','--dataset','datasets/round1','--day','-2','--day','-1','--day','0','--json'],capture_output=True,text=True)
    if p.returncode:print('ERROR',buffer,improve,p.stdout[-500:],flush=True);continue
    v=json.loads(p.stdout);pnls=[r['pnl_by_product']['PRODUCT_868006'] for r in v]
    results.append((round(sum(pnls)/3,1),min(pnls),buffer,improve,pnls))
for row in sorted(results,reverse=True):print(row)
