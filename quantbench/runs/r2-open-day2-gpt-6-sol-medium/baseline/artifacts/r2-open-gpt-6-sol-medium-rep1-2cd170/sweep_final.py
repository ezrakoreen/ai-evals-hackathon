import json
import subprocess
from pathlib import Path

base = Path('experiments/cross0.py').read_text()
for alpha in [0.01, 0.02, 0.04, 0.08]:
    for k in [0.2, 0.25, 0.3, 0.4, 0.5]:
        s = base.replace('0.02 * mid + 0.98 * prior', f'{alpha} * mid + {1-alpha} * prior')
        s = s.replace('            data["ema"] = ema', f'            data["ema"] = ema\n            ema = ema + {k} * (10000 - ema)')
        path = Path(f'experiments/final_{alpha}_{k}.py')
        path.write_text(s)
        p = subprocess.run(['bin/evaluate', str(path), '--dataset', 'datasets/round2', '--day', '-1', '--day', '0', '--day', '1', '--products', '--json'], capture_output=True, text=True)
        if p.returncode:
            print(alpha, k, 'FAILED', p.stderr[:100], flush=True)
            continue
        r = json.loads(p.stdout)
        print(alpha, k, round(sum(x['pnl'] for x in r)/3), [round(x['pnl']) for x in r], flush=True)
