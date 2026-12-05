from datamodel import Order, TradingState


class Trader:
    def run(self, state: TradingState):
        orders = {}

        if "PRODUCT_889498" in state.order_depths:
            orders["PRODUCT_889498"] = [Order("PRODUCT_889498", 100000, 20)]

        if "PRODUCT_054532" in state.order_depths:
            orders["PRODUCT_054532"] = [Order("PRODUCT_054532", 1, -20)]

        return orders, 0, ""
