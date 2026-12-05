import itertools,json,re,subprocess
from pathlib import Path
base=Path('candidate_mm.py').read_text()
out=[]
for td,sk,fo in itertools.product([0,1],[1,2,3,4],[.2,.35,.5]):
 code=base
 for k,v in {'TAKE_DISTANCE':td,'SKEW':sk,'FOLLOW':fo}.items():code=re.sub(rf'^{k} = .+$',f'{k} = {v}',code,flags=re.M)
 Path('candidate_sweep.py').write_text(code)
 p=subprocess.run(['bin/evaluate','candidate_sweep.py','--dataset','datasets/round2','--day','-1','--day','0','--day','1','--json'],capture_output=True,text=True)
 if p.returncode:print('ERROR',p.stderr,flush=True);continue
 d=json.loads(p.stdout);a=[z['pnl_by_product']['PRODUCT_062308'] for z in d]
 out.append({'params':[td,sk,fo],'pnls':a,'mean':sum(a)/3})
 print(td,sk,fo,a,round(sum(a)/3),flush=True)
Path('sweep2_results.json').write_text(json.dumps(out,indent=2))
