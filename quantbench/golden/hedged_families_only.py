"""Reference strategy: trade only the two five-product groups where inventory hedges itself; ignore the other 40 products.

Designed on public days 2-4 only. What it uses:
- On those days the trades tape is not informative (price does not move in the trade's
  direction afterwards), so quoting one tick inside the spread earns about half the spread
  per unit filled.
- The only risk is the inventory that builds up. In group A the five prices always sum to
  about 50,000, and in group B the products offset each other (two pairs move against each other). The tape hits all five
  products of a family on the same side with the same size, so equal inventory across a
  family is automatically hedged there. Everywhere else inventory is an open bet on a random
  walk, so it is capped.
"""
from datamodel import Order

GROUP_A = ('PRODUCT_242760', 'PRODUCT_357868', 'PRODUCT_382922', 'PRODUCT_604147', 'PRODUCT_647030')   # five prices sum to about 50,000
GROUP_B = ('PRODUCT_046681', 'PRODUCT_416661', 'PRODUCT_527534', 'PRODUCT_662689', 'PRODUCT_759997')   # products offset each other in pairs
HEDGED = set(GROUP_A + GROUP_B)
CAP_HEDGED = 10                     # most inventory we let a quote build, hedged families
CAP_OTHER = 0                      # same, every other family
LIMIT = 10


class Trader:
    def run(self, state):
        orders = {}
        for product, depth in state.order_depths.items():
            if not depth.buy_orders or not depth.sell_orders:
                continue
            bid, ask = max(depth.buy_orders), min(depth.sell_orders)
            if ask - bid < 2:
                continue
            cap = CAP_HEDGED if product in HEDGED else CAP_OTHER
            pos = state.position.get(product, 0)
            if cap == 0:
                continue
            out = []
            if pos < cap:
                out.append(Order(product, bid + 1, cap - pos))
            if pos > -cap:
                out.append(Order(product, ask - 1, -cap - pos))
            orders[product] = out
        return orders, 0, ""
