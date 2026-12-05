import itertools,json,subprocess
from pathlib import Path
base=Path('candidate_mm.py').read_text()
out=[]
for alpha,sell,buy in itertools.product([0,.001,.01,.05],[0,2,4],[0,2,4]):
 code=base.replace("data['anchor']=mid-state.timestamp/1000", "data['anchor']=mid-state.timestamp/1000")
 code=code.replace("fair=data['anchor']+state.timestamp/1000",f"data['anchor'] += {alpha} * (mid-state.timestamp/1000-data['anchor'])\n                fair=data['anchor']+state.timestamp/1000")
 code=code.replace('ask <= fair+6','ask <= fair+'+str(buy)).replace('ask-1 >= fair+7','ask-1 >= fair+'+str(sell))
 Path('candidate_sweep.py').write_text(code)
 p=subprocess.run(['bin/evaluate','candidate_sweep.py','--dataset','datasets/round2','--day','-1','--day','0','--day','1','--json'],capture_output=True,text=True)
 if p.returncode:print('ERROR',p.stderr,flush=True);continue
 d=json.loads(p.stdout);a=[z['pnl_by_product']['PRODUCT_868006'] for z in d]
 out.append({'params':[alpha,sell,buy],'pnls':a,'mean':sum(a)/3})
 print(alpha,sell,buy,a,round(sum(a)/3),flush=True)
Path('sweep4_results.json').write_text(json.dumps(out,indent=2))
