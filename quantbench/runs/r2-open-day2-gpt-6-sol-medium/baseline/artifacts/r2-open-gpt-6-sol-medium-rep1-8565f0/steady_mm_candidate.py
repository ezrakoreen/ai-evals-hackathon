from datamodel import Order, TradingState


GROWTH = "PRODUCT_868006"
VARIABLE = "PRODUCT_062308"
LIMIT = 80


class Trader:
    def run(self, state: TradingState):
        orders = {}

        book = state.order_depths.get(GROWTH)
        if book:
            p = state.position.get(GROWTH, 0)
            q = []
            if p < LIMIT and book.sell_orders and state.timestamp == 0:
                q.append(Order(GROWTH, max(book.sell_orders), LIMIT-p))
            elif p < LIMIT and book.buy_orders:
                q.append(Order(GROWTH, max(book.buy_orders)+7, LIMIT-p))
            if p > 78 and book.sell_orders and state.timestamp > 0:
                q.append(Order(GROWTH, min(book.sell_orders)-1, -(p-78)))
            if q: orders[GROWTH] = q

        book = state.order_depths.get(VARIABLE)
        if book:
            bids = book.buy_orders
            asks = book.sell_orders
            if bids and asks:
                mid = (max(bids) + min(asks)) / 2
            elif bids:
                mid = max(bids) + 8
            elif asks:
                mid = min(asks) - 8
            else:
                mid = None
            if mid is not None:
                position = state.position.get(VARIABLE, 0)
                buy_qty = LIMIT - position
                sell_qty = LIMIT + position
                result = []
                if buy_qty > 0:
                    result.append(Order(VARIABLE, int(mid - 7), buy_qty))
                if sell_qty > 0:
                    result.append(Order(VARIABLE, int(mid + 7 + 0.999), -sell_qty))
                orders[VARIABLE] = result

        return orders, 0, state.traderData
