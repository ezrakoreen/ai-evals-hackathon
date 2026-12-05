import json
import subprocess
from pathlib import Path

base = Path('experiments/cross0.py').read_text()
for threshold in [-3, -2, -1, 0, 0.5, 1]:
    for size in [10, 20, 40, 80]:
        s = base.replace('ask <= ema - 0', f'ask <= ema - {threshold}').replace('bid >= ema + 0', f'bid >= ema + {threshold}')
        s = s.replace('min(20, LIMIT - pos)', f'min({size}, LIMIT - pos)').replace('min(20, LIMIT + pos)', f'min({size}, LIMIT + pos)')
        path = Path(f'experiments/cross_{threshold}_{size}.py')
        path.write_text(s)
        p = subprocess.run(['bin/evaluate', str(path), '--dataset', 'datasets/round2', '--day', '-1', '--day', '0', '--day', '1', '--products', '--json'], capture_output=True, text=True)
        if p.returncode:
            print(threshold, size, 'FAILED', p.stderr[:100], flush=True)
            continue
        r = json.loads(p.stdout)
        print(threshold, size, round(sum(x['pnl'] for x in r)/3), [round(x['pnl']) for x in r], flush=True)
