"""Development-calibrated drift holding and book-aware liquidity provision.

Persistent estimates live exclusively in traderData. No external data is used.
"""
import json
import math
from datamodel import Order, TradingState


class Trader:
    LIMIT = 80

    @staticmethod
    def local_center(bids, asks, previous):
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
                # Maintain the long exposure to observed +0.1-credit/tick drift.
                capacity = self.LIMIT - position
                for price in sorted(asks):
                    quantity = min(capacity, -asks[price])
                    if quantity > 0:
                        orders.append(Order(product, int(price), int(quantity)))
                        capacity -= quantity

                # Sell small lots only at prices above the estimated usual
                # replenishment cost; replace any sold inventory next tick.
                last_time = memory.get('steady_time', state.timestamp)
                fair = memory.get('steady_fair')
                if fair is not None:
                    fair += 0.001 * (state.timestamp - last_time)
                if bids and asks:
                    observation = (max(bids) + min(asks)) / 2
                    fair = (observation if fair is None else
                            fair + 0.05 * (observation - fair))
                if fair is not None:
                    memory['steady_fair'] = fair
                    memory['steady_time'] = state.timestamp
                    offer = max(min(asks) - 1 if asks else
                                math.ceil(fair * 1.00075),
                                math.ceil(fair * 1.0005 + 1))
                    quantity = max(0, min(10, position))
                    if quantity:
                        orders.append(Order(product, int(offer), -int(quantity)))

            elif product == 'PRODUCT_062308':
                local = self.local_center(bids, asks, memory.get(product, 10000.0))
                memory[product] = local
                reservation = 0.75 * local + 0.25 * 10000 - 0.015 * position
                buy_capacity = self.LIMIT - position
                sell_capacity = self.LIMIT + position
                remaining_bids, remaining_asks = dict(bids), dict(asks)

                # Take attractive small quotes, allowing one credit around
                # reservation value because subsequent spread capture has value.
                for price in sorted(asks):
                    if price < reservation + 1:
                        quantity = min(buy_capacity, -asks[price])
                        if quantity > 0:
                            orders.append(Order(product, int(price), int(quantity)))
                            buy_capacity -= quantity
                            if quantity == -asks[price]:
                                remaining_asks.pop(price, None)
                for price in sorted(bids, reverse=True):
                    if price > reservation - 1:
                        quantity = min(sell_capacity, bids[price])
                        if quantity > 0:
                            orders.append(Order(product, int(price), -int(quantity)))
                            sell_capacity -= quantity
                            if quantity == bids[price]:
                                remaining_bids.pop(price, None)

                # Improve the remaining dealer quotes by one credit, while
                # preserving a four-credit margin to reservation value.
                bid = min(max(remaining_bids) + 1 if remaining_bids else
                          math.floor(reservation - 8),
                          math.floor(reservation - 4))
                ask = max(min(remaining_asks) - 1 if remaining_asks else
                          math.ceil(reservation + 8),
                          math.ceil(reservation + 4))
                if buy_capacity > 0:
                    orders.append(Order(product, int(bid), int(buy_capacity)))
                if sell_capacity > 0:
                    orders.append(Order(product, int(ask), -int(sell_capacity)))

            result[product] = orders
        return result, 0, json.dumps(memory, separators=(',', ':'))
