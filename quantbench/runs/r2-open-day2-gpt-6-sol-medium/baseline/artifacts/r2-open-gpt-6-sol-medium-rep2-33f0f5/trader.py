import json
from datamodel import Order, TradingState

TAKE_DISTANCE = 1
IMPROVE = 1
BAND = 0
SKEW = 2
QUOTE_SIZE = 20
FOLLOW = 0.5
EMA_PERIOD = 50

class Trader:
    def run(self, state: TradingState):
        result = {}
        data = json.loads(state.traderData) if state.traderData else {}
        p = "PRODUCT_868006"
        if p in state.order_depths:
            depth = state.order_depths[p]
            pos = state.position.get(p, 0)
            orders = []
            if depth.buy_orders and depth.sell_orders:
                mid = (max(depth.buy_orders) + min(depth.sell_orders)) / 2
                observed_anchor = mid - state.timestamp / 1000
                if 'anchor' not in data:
                    data['anchor'] = observed_anchor
                data['anchor'] += 0.01 * (observed_anchor - data['anchor'])
                fair = data['anchor'] + state.timestamp / 1000
                bid = max(depth.buy_orders)
                ask = min(depth.sell_orders)
                if pos < 80:
                    buy_size = 80 - pos
                    if ask <= fair + 2 or state.timestamp < 1000:
                        orders.append(Order(p, max(depth.sell_orders), buy_size))
                    elif bid + 1 < ask:
                        orders.append(Order(p, bid + 1, buy_size))
                if pos > 0 and ask - 1 > bid and ask - 1 >= fair + 2:
                    orders.append(Order(p, ask - 1, -min(pos, 20)))
            elif depth.sell_orders and pos < 80:
                orders.append(Order(p, max(depth.sell_orders), 80 - pos))
            result[p] = orders

        p = "PRODUCT_062308"
        if p in state.order_depths:
            depth = state.order_depths[p]
            pos = state.position.get(p, 0)
            orders = []
            buys = 0
            sells = 0
            if depth.buy_orders and depth.sell_orders:
                mid = (max(depth.buy_orders) + min(depth.sell_orders)) / 2
                data['ema'] = data.get('ema', mid) + (mid - data.get('ema', mid)) / EMA_PERIOD
            center = 10000 + FOLLOW * (data.get('ema', 10000) - 10000) - SKEW * pos / 80
            for price, vol in sorted(depth.sell_orders.items()):
                if price < center - TAKE_DISTANCE:
                    qty = min(-vol, 80 - pos - buys)
                    if qty > 0:
                        orders.append(Order(p, price, qty))
                        buys += qty
            for price, vol in sorted(depth.buy_orders.items(), reverse=True):
                if price > center + TAKE_DISTANCE:
                    qty = min(vol, 80 + pos - sells)
                    if qty > 0:
                        orders.append(Order(p, price, -qty))
                        sells += qty
            if depth.buy_orders and buys < 80 - pos:
                bid = max(depth.buy_orders)
                quote = bid + IMPROVE
                if quote <= center - BAND and (not depth.sell_orders or quote < min(depth.sell_orders)):
                    orders.append(Order(p, quote, min(QUOTE_SIZE, 80 - pos - buys)))
            if depth.sell_orders and sells < 80 + pos:
                ask = min(depth.sell_orders)
                quote = ask - IMPROVE
                if quote >= center + BAND and (not depth.buy_orders or quote > max(depth.buy_orders)):
                    orders.append(Order(p, quote, -min(QUOTE_SIZE, 80 + pos - sells)))
            result[p] = orders
        return result, 0, json.dumps(data)
