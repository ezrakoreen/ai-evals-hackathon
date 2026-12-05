import json
import subprocess
from pathlib import Path

base = Path('trader.py').read_text()
root = Path('experiments')
root.mkdir(exist_ok=True)

def make(name, edits):
    s = base
    for old, new in edits:
        assert old in s, old
        s = s.replace(old, new)
    path = root / f'{name}.py'
    path.write_text(s)
    p = subprocess.run(['bin/evaluate', str(path), '--dataset', 'datasets/round2', '--day', '-1', '--day', '0', '--day', '1', '--products', '--json'], capture_output=True, text=True)
    if p.returncode:
        print(name, 'FAILED', p.stderr[:300], flush=True)
        return
    r = json.loads(p.stdout)
    print(name, round(sum(x['pnl'] for x in r)/3), [round(x['pnl']) for x in r], round(sum(x['sharpe'] for x in r)/3,1), flush=True)

for size in [10, 40, 80]:
    make(f'size{size}', [('min(20, LIMIT - pos)', f'min({size}, LIMIT - pos)'), ('min(20, LIMIT + pos)', f'min({size}, LIMIT + pos)')])
for alpha in [0.005, 0.01, 0.04, 0.08, 0.2]:
    make(f'alpha{alpha}', [('0.02 * mid + 0.98 * prior', f'{alpha} * mid + {1-alpha} * prior')])
for guard in [0, 1, 5, 7, 10]:
    make(f'guard{guard}', [('ema - 3', f'ema - {guard}'), ('ema + 3', f'ema + {guard}')])
for improvement in [0,2,3]:
    make(f'improve{improvement}', [('bid + 1', f'bid + {improvement}'), ('ask - 1', f'ask - {improvement}')])
for delay in [10, 30, 100, 300]:
    make(f'passive{delay}', [('if depth and depth.sell_orders:', f'if depth and depth.sell_orders and state.timestamp >= {delay*100}:')])
