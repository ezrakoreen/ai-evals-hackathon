"""Passive spread capture with a medium-horizon quote-side filter."""

import json

from datamodel import Order, TradingState


POSITION_LIMIT = 10
ORDER_SIZE = 5
MIN_SPREAD = 4
EMA_WINDOW = 150
SIGNAL_THRESHOLD = 100

# These products had negative plain market-making PnL on at least two
# of the three development days.
SKIP = {
    "PRODUCT_108575",
    "PRODUCT_146130",
    "PRODUCT_242760",
    "PRODUCT_462876",
    "PRODUCT_557437",
    "PRODUCT_899479",
    "PRODUCT_917778",
}

# These showed medium-horizon continuation rather than reversal.
MOMENTUM = {"PRODUCT_313388", "PRODUCT_391641", "PRODUCT_522510"}


class Trader:
    def run(self, state: TradingState) -> tuple[dict[str, list[Order]], int, str]:
        try:
            averages = json.loads(state.traderData)
        except (ValueError, TypeError):
            averages = {}

        orders: dict[str, list[Order]] = {}
        for product, depth in state.order_depths.items():
            if product in SKIP or not depth.buy_orders or not depth.sell_orders:
                continue

            bid = max(depth.buy_orders)
            ask = min(depth.sell_orders)
            position = state.position.get(product, 0)
            mid = (bid + ask) / 2

            previous_average = averages.get(product, mid)
            average = previous_average + (mid - previous_average) / EMA_WINDOW
            averages[product] = average

            if ask - bid < MIN_SPREAD:
                continue

            deviation = mid - average
            if product in MOMENTUM:
                deviation = -deviation

            product_orders = []
            if position < POSITION_LIMIT and deviation < SIGNAL_THRESHOLD:
                quantity = min(POSITION_LIMIT - position, ORDER_SIZE)
                product_orders.append(Order(product, bid + 1, quantity))
            if position > -POSITION_LIMIT and deviation > -SIGNAL_THRESHOLD:
                quantity = min(POSITION_LIMIT + position, ORDER_SIZE)
                product_orders.append(Order(product, ask - 1, -quantity))
            orders[product] = product_orders

        return orders, 0, json.dumps(averages, separators=(",", ":"))
