import itertools, json, re, subprocess
from pathlib import Path
base=Path('trader.py').read_text()
results=[]
for improve, band, take in itertools.product([0,1,2,3,4], [0,2,4,6,8], [3,5,7]):
    code=base
    vals={'IMPROVE':improve,'BUY_CEIL':10000-band,'SELL_FLOOR':10000+band,'TAKE_BUY':10000-take,'TAKE_SELL':10000+take}
    for k,v in vals.items():
        code=re.sub(r'^'+k+r' = .*$',f'{k} = {v}',code,flags=re.M)
    Path('candidate_trader.py').write_text(code)
    proc=subprocess.run(['bin/evaluate','candidate_trader.py','--dataset','datasets/round1','--day','-2','--day','-1','--day','0','--json'],capture_output=True,text=True)
    if proc.returncode:
        print('ERROR',improve,band,take,proc.stdout[-500:],proc.stderr[-500:],flush=True);continue
    v=json.loads(proc.stdout)
    pnls=[r['pnl_by_product']['PRODUCT_062308'] for r in v]
    results.append((round(sum(pnls)/3,1),min(pnls),improve,band,take,pnls))
    if len(results)%15==0:
        print('progress',len(results),flush=True)
for row in sorted(results,reverse=True)[:25]:print(row)
