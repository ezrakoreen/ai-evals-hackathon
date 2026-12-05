import json
import subprocess
from pathlib import Path

base = Path('trader.py').read_text()
start = base.index('        depth = state.order_depths.get(STEADY)')
end = base.index('\n        depth = state.order_depths.get(VOLATILE)', start)

for delay in [1, 3, 5, 10, 20, 40, 80]:
    for improvement in [1, 2, 3]:
        block = f'''        depth = state.order_depths.get(STEADY)
        if depth:
            pos = state.position.get(STEADY, 0)
            capacity = LIMIT - pos
            buy = []
            if capacity > 0:
                if state.timestamp < {delay*100} and depth.buy_orders:
                    bid = max(depth.buy_orders)
                    buy.append(Order(STEADY, bid + {improvement}, capacity))
                elif depth.sell_orders:
                    for price, volume in sorted(depth.sell_orders.items()):
                        size = min(capacity, -volume)
                        if size > 0:
                            buy.append(Order(STEADY, int(price), int(size)))
                            capacity -= size
                        if capacity <= 0:
                            break
            if buy:
                orders[STEADY] = buy
'''
        path = Path(f'experiments/entry{delay}_{improvement}.py')
        path.write_text(base[:start] + block + base[end:])
        p = subprocess.run(['bin/evaluate', str(path), '--dataset', 'datasets/round2', '--day', '-1', '--day', '0', '--day', '1', '--products', '--json'], capture_output=True, text=True)
        if p.returncode:
            print(delay, improvement, 'FAILED', p.stderr[:100], flush=True)
            continue
        r = json.loads(p.stdout)
        print(delay, improvement, round(sum(x['pnl'] for x in r)/3), [round(x['pnl']) for x in r], flush=True)
