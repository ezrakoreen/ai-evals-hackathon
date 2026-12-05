from datamodel import Order, OrderDepth, TradingState
from typing import Dict, List


class Trader:
    LIMITS = {
        "PRODUCT_889498": 80,
        "PRODUCT_054532": 80,
        "PRODUCT_868006": 80,
        "PRODUCT_062308": 80,
        "PRODUCT_930595": 200,
        "PRODUCT_486670": 200,
        "PRODUCT_338180": 300,
        "PRODUCT_487297": 300,
        "PRODUCT_649366": 300,
        "PRODUCT_954072": 300,
        "PRODUCT_540455": 300,
        "PRODUCT_640042": 300,
        "PRODUCT_044557": 300,
        "PRODUCT_589762": 300,
        "PRODUCT_444310": 300,
        "PRODUCT_154776": 300,
        "PRODUCT_003705": 10,
        "PRODUCT_046681": 10,
        "PRODUCT_062989": 10,
        "PRODUCT_066469": 10,
        "PRODUCT_099436": 10,
        "PRODUCT_108575": 10,
        "PRODUCT_143613": 10,
        "PRODUCT_146130": 10,
        "PRODUCT_242760": 10,
        "PRODUCT_290478": 10,
        "PRODUCT_307183": 10,
        "PRODUCT_312594": 10,
        "PRODUCT_313388": 10,
        "PRODUCT_357868": 10,
        "PRODUCT_382922": 10,
        "PRODUCT_388404": 10,
        "PRODUCT_391641": 10,
        "PRODUCT_395477": 10,
        "PRODUCT_416661": 10,
        "PRODUCT_456121": 10,
        "PRODUCT_462876": 10,
        "PRODUCT_489132": 10,
        "PRODUCT_496179": 10,
        "PRODUCT_515656": 10,
        "PRODUCT_518453": 10,
        "PRODUCT_522510": 10,
        "PRODUCT_527534": 10,
        "PRODUCT_532351": 10,
        "PRODUCT_553894": 10,
        "PRODUCT_557437": 10,
        "PRODUCT_575996": 10,
        "PRODUCT_604147": 10,
        "PRODUCT_617212": 10,
        "PRODUCT_647030": 10,
        "PRODUCT_662689": 10,
        "PRODUCT_680558": 10,
        "PRODUCT_688338": 10,
        "PRODUCT_693287": 10,
        "PRODUCT_707181": 10,
        "PRODUCT_707831": 10,
        "PRODUCT_723972": 10,
        "PRODUCT_733683": 10,
        "PRODUCT_759997": 10,
        "PRODUCT_794973": 10,
        "PRODUCT_874650": 10,
        "PRODUCT_899479": 10,
        "PRODUCT_917778": 10,
        "PRODUCT_939677": 10,
        "PRODUCT_972402": 10,
        "PRODUCT_973630": 10,
    }
    QUOTE_SIZE = 5

    def run(self, state: TradingState):
        orders_by_product: Dict[str, List[Order]] = {}

        for product, order_depth in state.order_depths.items():
            limit = self.limit_for(product)
            if limit is None:
                orders_by_product[product] = []
                continue
            position = int(state.position.get(product, 0))
            orders_by_product[product] = self.quote_both_sides(
                product,
                order_depth,
                position,
                limit,
            )

        return orders_by_product, 0, ""

    def limit_for(self, product: str):
        if product in self.LIMITS:
            return self.LIMITS[product]
        return None

    def quote_both_sides(
        self,
        product: str,
        order_depth: OrderDepth,
        position: int,
        limit: int,
    ) -> List[Order]:
        if not order_depth.buy_orders or not order_depth.sell_orders:
            return []

        best_bid = max(order_depth.buy_orders)
        best_ask = min(order_depth.sell_orders)
        if best_bid >= best_ask:
            return []

        if best_ask - best_bid > 1:
            bid_price = best_bid + 1
            ask_price = best_ask - 1
        else:
            bid_price = best_bid
            ask_price = best_ask

        buy_size = min(self.QUOTE_SIZE, max(0, limit - position))
        sell_size = min(self.QUOTE_SIZE, max(0, limit + position))

        orders: List[Order] = []
        if buy_size > 0:
            orders.append(Order(product, bid_price, buy_size))
        if sell_size > 0:
            orders.append(Order(product, ask_price, -sell_size))
        return orders
