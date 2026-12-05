"""Inventory-aware liquidity provision and mean-reversion trading."""

from datamodel import Order, TradingState


class Trader:
    def run(self, state: TradingState):
        orders: dict[str, list[Order]] = {}

        # Trade the independent product toward a bounded price target.
        p = "PRODUCT_930595"
        book = state.order_depths.get(p)
        if book and book.buy_orders and book.sell_orders:
            bid = max(book.buy_orders)
            ask = min(book.sell_orders)
            if bid < ask:
                pos = state.position.get(p, 0)
                mid = (bid + ask) / 2
                target = max(-200, min(200, 4 * (10000 - mid)))
                gap = target - pos
                if gap > 80:
                    quantity = min(int(gap), 200 - pos, -book.sell_orders[ask])
                    if quantity > 0:
                        orders[p] = [Order(p, ask, quantity)]
                elif gap < -80:
                    quantity = min(int(-gap), 200 + pos, book.buy_orders[bid])
                    if quantity > 0:
                        orders[p] = [Order(p, bid, -quantity)]
                else:
                    quote_target = max(-200, min(200, 5 * (10000 - mid)))
                    skew = round((pos - quote_target) / 200 * (ask - bid) * 0.15)
                    buy_price = bid + 1 - skew
                    sell_price = ask - 1 - skew
                    out = []
                    if buy_price < ask and pos < 200:
                        out.append(Order(p, int(buy_price), min(30, 200 - pos)))
                    if sell_price > bid and pos > -200:
                        out.append(Order(p, int(sell_price), -min(30, 200 + pos)))
                    if out:
                        orders[p] = out

        # Deep in the money call: wide spread, nearly intrinsic value.
        p = "PRODUCT_338180"
        book = state.order_depths.get(p)
        if book and book.buy_orders and book.sell_orders:
            bid = max(book.buy_orders)
            ask = min(book.sell_orders)
            if bid < ask:
                pos = state.position.get(p, 0)
                skew = round(pos / 300 * (ask - bid) * 0.15)
                buy_price = bid + 1 - skew
                sell_price = ask - 1 - skew
                out = []
                if buy_price < ask and pos < 300:
                    out.append(Order(p, int(buy_price), min(20, 300 - pos)))
                if sell_price > bid and pos > -300:
                    out.append(Order(p, int(sell_price), -min(20, 300 + pos)))
                if out:
                    orders[p] = out

        # Frequent trading in the underlying supports narrower spread quotes.
        p = "PRODUCT_486670"
        book = state.order_depths.get(p)
        if book and book.buy_orders and book.sell_orders:
            bid = max(book.buy_orders)
            ask = min(book.sell_orders)
            if bid < ask:
                pos = state.position.get(p, 0)
                skew = round(pos / 200 * max(2, (ask - bid) / 3))
                buy_price = bid + (1 if ask - bid >= 3 else 0) - skew
                sell_price = ask - (1 if ask - bid >= 3 else 0) - skew
                out = []
                if buy_price < ask and pos < 200:
                    out.append(Order(p, int(buy_price), min(12, 200 - pos)))
                if sell_price > bid and pos > -200:
                    out.append(Order(p, int(sell_price), -min(12, 200 + pos)))
                if out:
                    orders[p] = out

        return orders, 0, state.traderData
