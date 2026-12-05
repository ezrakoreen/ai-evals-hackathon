import json
import subprocess
from pathlib import Path

base = Path('trader.py').read_text()
for skew in [-8, -4, -2, -1, 0, 1, 2, 4, 8, 12]:
    for center in [0, 10000]:
        if skew == 0 and center != 0:
            continue
        s = base.replace('            # Reserve sufficient capacity', f'            ema += {skew} * pos / 80 + {center} * 0\n            # Reserve sufficient capacity')
        path = Path(f'experiments/skew{skew}.py')
        path.write_text(s)
        p = subprocess.run(['bin/evaluate', str(path), '--dataset', 'datasets/round2', '--day', '-1', '--day', '0', '--day', '1', '--products', '--json'], capture_output=True, text=True)
        if p.returncode:
            print(skew, 'FAILED', p.stderr[:100], flush=True)
            continue
        r = json.loads(p.stdout)
        print(skew, round(sum(x['pnl'] for x in r)/3), [round(x['pnl']) for x in r], flush=True)
        if skew != 0:
            break
