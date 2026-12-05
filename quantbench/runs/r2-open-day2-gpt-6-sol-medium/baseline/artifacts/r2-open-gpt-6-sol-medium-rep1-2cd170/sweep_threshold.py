import json
import subprocess
from pathlib import Path

base = Path('experiments/final_0.04_0.4.py').read_text()
for threshold in [-1, 0, 0.5, 1, 1.5, 2]:
    for guard in [1, 2, 3, 4]:
        s = base.replace('ask <= ema - 0', f'ask <= ema - {threshold}').replace('bid >= ema + 0', f'bid >= ema + {threshold}')
        s = s.replace('ema - 3', f'ema - {guard}').replace('ema + 3', f'ema + {guard}')
        path = Path(f'experiments/threshold_{threshold}_{guard}.py')
        path.write_text(s)
        p = subprocess.run(['bin/evaluate', str(path), '--dataset', 'datasets/round2', '--day', '-1', '--day', '0', '--day', '1', '--products', '--json'], capture_output=True, text=True)
        if p.returncode:
            print(threshold, guard, 'FAILED', p.stderr[:100], flush=True)
            continue
        r = json.loads(p.stdout)
        print(threshold, guard, round(sum(x['pnl'] for x in r)/3), [round(x['pnl']) for x in r], flush=True)
