import itertools
import json
import re
import subprocess
from pathlib import Path

base = Path('candidate_mm.py').read_text()
params = {
    'TAKE_DISTANCE': 1,
    'IMPROVE': 1,
    'BAND': 0,
    'SKEW': 4,
    'QUOTE_SIZE': 20,
    'FOLLOW': 0.5,
    'EMA_PERIOD': 50,
}
tests = [dict(params)]
for key, values in {
    'TAKE_DISTANCE': [0, 2, 4, 7],
    'BAND': [-2, 1, 2, 4],
    'SKEW': [0, 2, 8, 16],
    'QUOTE_SIZE': [5, 10, 40, 80],
    'FOLLOW': [0, .25, .75, 1, 1.5],
    'EMA_PERIOD': [10, 20, 100, 200, 500],
    'IMPROVE': [0, 2, 3],
}.items():
    for value in values:
        t = dict(params)
        t[key] = value
        tests.append(t)

results=[]
for i,t in enumerate(tests):
    code=base
    for k,v in t.items():
        code=re.sub(rf'^{k} = .+$', f'{k} = {v}', code, flags=re.M)
    Path('candidate_sweep.py').write_text(code)
    p=subprocess.run(['bin/evaluate','candidate_sweep.py','--dataset','datasets/round2','--day','-1','--day','0','--day','1','--json'],capture_output=True,text=True)
    if p.returncode: print('ERROR',i,p.stderr,flush=True);continue
    d=json.loads(p.stdout)
    pnls=[v['pnl'] for v in d]
    ss=[v['sharpe'] for v in d]
    results.append({'params':t,'pnls':pnls,'mean':sum(pnls)/3,'min':min(pnls),'sharpe':sum(ss)/3})
    print(i,t,'mean',round(sum(pnls)/3),'pnls',pnls,flush=True)
Path('sweep_results.json').write_text(json.dumps(results,indent=2))
