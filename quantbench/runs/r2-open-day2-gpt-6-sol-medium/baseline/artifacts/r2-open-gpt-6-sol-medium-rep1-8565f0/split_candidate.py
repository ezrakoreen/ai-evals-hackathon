from datamodel import Order, TradingState


GROWTH = "PRODUCT_868006"
VARIABLE = "PRODUCT_062308"
LIMIT = 80


class Trader:
    def run(self, state: TradingState):
        orders = {}

        book = state.order_depths.get(GROWTH)
        if book:
            position = state.position.get(GROWTH, 0)
            growth_orders = []
            if position < LIMIT and book.sell_orders and state.timestamp == 0:
                growth_orders.append(Order(GROWTH, max(book.sell_orders), LIMIT - position))
            elif position < LIMIT and book.buy_orders:
                growth_orders.append(Order(GROWTH, max(book.buy_orders) + 3, LIMIT - position))
            if position > 75 and book.sell_orders and state.timestamp > 0:
                growth_orders.append(Order(GROWTH, min(book.sell_orders) - 1, -(position - 75)))
            if growth_orders:
                orders[GROWTH] = growth_orders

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
                buy_price = max(bids) + 1 if bids and asks else int(mid - 7)
                sell_price = min(asks) - 1 if bids and asks else int(mid + 7 + 0.999)
                if buy_qty > 0:
                    if bids and asks and buy_qty > 60:
                        result.append(Order(VARIABLE, buy_price + 1, 60))
                        result.append(Order(VARIABLE, buy_price, buy_qty - 60))
                    else:
                        result.append(Order(VARIABLE, buy_price, buy_qty))
                if sell_qty > 0:
                    if bids and asks and sell_qty > 60:
                        result.append(Order(VARIABLE, sell_price - 1, -60))
                        result.append(Order(VARIABLE, sell_price, -(sell_qty - 60)))
                    else:
                        result.append(Order(VARIABLE, sell_price, -sell_qty))
                orders[VARIABLE] = result

        return orders, 0, state.traderData
