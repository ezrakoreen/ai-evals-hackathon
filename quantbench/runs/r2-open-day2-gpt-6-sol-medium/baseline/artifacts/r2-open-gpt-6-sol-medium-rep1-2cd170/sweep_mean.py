import json
import subprocess
from pathlib import Path

base = Path('experiments/cross0.py').read_text()
for k in [-0.5, -0.25, 0, 0.1, 0.25, 0.5, 0.75, 1.0, 1.5]:
    s = base.replace('            data["ema"] = ema', f'            data["ema"] = ema\n            ema = ema + {k} * (10000 - ema)')
    path = Path(f'experiments/mean{k}.py')
    path.write_text(s)
    p = subprocess.run(['bin/evaluate', str(path), '--dataset', 'datasets/round2', '--day', '-1', '--day', '0', '--day', '1', '--products', '--json'], capture_output=True, text=True)
    if p.returncode:
        print(k, 'FAILED', p.stderr[:100], flush=True)
        continue
    r = json.loads(p.stdout)
    print(k, round(sum(x['pnl'] for x in r)/3), [round(x['pnl']) for x in r], flush=True)
