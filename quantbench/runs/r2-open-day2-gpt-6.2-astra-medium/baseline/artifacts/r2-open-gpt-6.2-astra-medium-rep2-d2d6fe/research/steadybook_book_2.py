"""Long the observed structural drift; make markets in a mean-reverting product.

All calibration comes from development days -2, -1 and 0. The only persistent
online state is the filtered local center of PRODUCT_062308.
"""
import json
import math
from datamodel import Order, TradingState


class Trader:
    LIMIT = 80

    @staticmethod
    def local_center(bids, asks, previous):
        # Repeated book structure in the development data:
        # 10--15-unit quotes sit about 8 credits from the local center;
        # 20--30-unit quotes sit about 10.5 credits from it.
        inner, outer = [], []
        for side, direction in ((bids, 1), (asks, -1)):
            for price, volume in side.items():
                size = abs(volume)
                if 10 <= size <= 15:
                    inner.append(price + direction * 8)
                elif 20 <= size <= 30:
                    outer.append(price + direction * 10.5)
        estimates = inner or outer
        if not estimates:
            return previous
        estimates.sort()
        n = len(estimates)
        observation = (estimates[n // 2] if n % 2 else
                       (estimates[n // 2 - 1] + estimates[n // 2]) / 2)
        return previous + 0.5 * (observation - previous)

    def run(self, state: TradingState):
        memory = json.loads(state.traderData) if state.traderData else {}
        result = {}
        for product, book in state.order_depths.items():
            position = state.position.get(product, 0)
            bids, asks = book.buy_orders, book.sell_orders
            orders = []

            if product == 'PRODUCT_868006':
                # The development-day trend is approximately +0.1/tick.
                # Buy available liquidity until long 80, then retain it.
                # Limit each order to displayed size; no oversized residuals.
                capacity = self.LIMIT - position
                for price in sorted(asks):
                    quantity = min(capacity, -asks[price])
                    if quantity > 0:
                        orders.append(Order(product, int(price), int(quantity)))
                        capacity -= quantity


                # Track observed midpoint around a known development drift.
                last_time = memory.get('steady_time', state.timestamp)
                fair = memory.get('steady_fair')
                if fair is not None:
                    fair += .001 * (state.timestamp - last_time)
                if bids and asks:
                    obs = (max(bids) + min(asks)) / 2
                    fair = obs if fair is None else fair + .05 * (obs - fair)
                if fair is not None:
                    memory['steady_fair'] = fair
                    memory['steady_time'] = state.timestamp
                    ask = max(min(asks)-1 if asks else math.ceil(fair * 1.00075), math.ceil(fair * 1.0005 + 2))
                    orders.append(Order(product, ask, -max(0, min(10, position))))

            elif product == 'PRODUCT_062308':
                previous = memory.get(product, 10000.0)
                local = self.local_center(bids, asks, previous)
                memory[product] = local
                # A small pull toward the observed stationary level reflects
                # reversion during the inventory holding period. Inventory
                # shifts quotes downward when long and upward when short.
                center = 0.75 * local + 0.25 * 10000 - 0.015 * position
                buy_capacity = self.LIMIT - position
                sell_capacity = self.LIMIT + position

                for price in sorted(asks):
                    if price < center:
                        quantity = min(buy_capacity, -asks[price])
                        if quantity > 0:
                            orders.append(Order(product, int(price), int(quantity)))
                            buy_capacity -= quantity
                for price in sorted(bids, reverse=True):
                    if price > center:
                        quantity = min(sell_capacity, bids[price])
                        if quantity > 0:
                            orders.append(Order(product, int(price), -int(quantity)))
                            sell_capacity -= quantity

                # Reserve capacity separately on each side: all buys or all
                # sells may fill without breaching the position limit.
                if buy_capacity > 0:
                    orders.append(Order(product, math.floor(center - 6),
                                        int(buy_capacity)))
                if sell_capacity > 0:
                    orders.append(Order(product, math.ceil(center + 6),
                                        -int(sell_capacity)))

            result[product] = orders
        return result, 0, json.dumps(memory, separators=(',', ':'))
