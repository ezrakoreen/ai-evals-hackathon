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

            elif product == 'PRODUCT_062308':
                previous = memory.get(product, 10000.0)
                local = self.local_center(bids, asks, previous)
                memory[product] = local
                # A small pull toward the observed stationary level reflects
                # reversion during the inventory holding period. Inventory
                # shifts quotes downward when long and upward when short.
                center = 0.75 * local + 0.25 * 10000 - 0.015 * position
                remaining_bids, remaining_asks = dict(bids), dict(asks)
                buy_capacity = self.LIMIT - position
                sell_capacity = self.LIMIT + position

                for price in sorted(asks):
                    if price < center + 1:
                        quantity = min(buy_capacity, -asks[price])
                        if quantity > 0:
                            orders.append(Order(product, int(price), int(quantity)))
                            buy_capacity -= quantity
                            if quantity == -asks[price]:
                                remaining_asks.pop(price, None)
                for price in sorted(bids, reverse=True):
                    if price > center - 1:
                        quantity = min(sell_capacity, bids[price])
                        if quantity > 0:
                            orders.append(Order(product, int(price), -int(quantity)))
                            sell_capacity -= quantity
                            if quantity == bids[price]:
                                remaining_bids.pop(price, None)

                # Reserve capacity separately on each side: all buys or all
                # sells may fill without breaching the position limit.
                if buy_capacity > 0:
                    orders.append(Order(product, min(max(remaining_bids) + 1 if remaining_bids else math.floor(center-8), math.floor(center-5)),
                                        int(buy_capacity)))
                if sell_capacity > 0:
                    orders.append(Order(product, max(min(remaining_asks) - 1 if remaining_asks else math.ceil(center+8), math.ceil(center+5)),
                                        -int(sell_capacity)))

            result[product] = orders
        return result, 0, json.dumps(memory, separators=(',', ':'))
