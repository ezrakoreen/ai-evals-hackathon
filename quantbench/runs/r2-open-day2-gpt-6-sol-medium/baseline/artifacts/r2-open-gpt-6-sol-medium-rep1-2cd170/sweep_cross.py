import json
import subprocess
from pathlib import Path

base = Path('trader.py').read_text()
for threshold in [-2, 0, 1, 2, 3, 4, 5, 6, 8]:
    s = base.replace('            out = []', f'''            if ask is not None and ask <= ema - {threshold}:
                buy_price = ask
            if bid is not None and bid >= ema + {threshold}:
                sell_price = bid
            out = []''').replace('buy_price < ask','buy_price <= ask').replace('sell_price > bid','sell_price >= bid')
    path = Path(f'experiments/cross{threshold}.py')
    path.write_text(s)
    p = subprocess.run(['bin/evaluate', str(path), '--dataset', 'datasets/round2', '--day', '-1', '--day', '0', '--day', '1', '--products', '--json'], capture_output=True, text=True)
    if p.returncode:
        print(threshold, 'FAILED', p.stderr[:100], flush=True)
        continue
    r = json.loads(p.stdout)
    print(threshold, round(sum(x['pnl'] for x in r)/3), [round(x['pnl']) for x in r], flush=True)
