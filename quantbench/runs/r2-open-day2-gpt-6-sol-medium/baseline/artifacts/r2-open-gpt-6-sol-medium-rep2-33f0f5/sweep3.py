import itertools,json,subprocess
from pathlib import Path
base=Path('candidate_mm.py').read_text()
out=[]
for sell,buy,size in itertools.product([4,7,10,13],[3,6,9,12],[10,20,40]):
 code=base.replace('ask <= fair+6','ask <= fair+'+str(buy)).replace('ask-1 >= fair+7','ask-1 >= fair+'+str(sell)).replace('-min(pos,20)','-min(pos,'+str(size)+')')
 Path('candidate_sweep.py').write_text(code)
 p=subprocess.run(['bin/evaluate','candidate_sweep.py','--dataset','datasets/round2','--day','-1','--day','0','--day','1','--json'],capture_output=True,text=True)
 if p.returncode:print('ERROR',p.stderr,flush=True);continue
 d=json.loads(p.stdout);a=[z['pnl_by_product']['PRODUCT_868006'] for z in d]
 out.append({'params':[sell,buy,size],'pnls':a,'mean':sum(a)/3})
 print(sell,buy,size,a,round(sum(a)/3),flush=True)
Path('sweep3_results.json').write_text(json.dumps(out,indent=2))
