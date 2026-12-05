import json, math
from datamodel import Order

class Trader:
    def run(self, state):
        memory = json.loads(state.traderData) if state.traderData else {}
        result = {}
        for p, book in state.order_depths.items():
            bids=book.buy_orders; asks=book.sell_orders
            pos=state.position.get(p,0); orders=[]
            if p == 'PRODUCT_868006':
                # Persistent positive drift: acquire the inventory limit.
                capacity=80-pos
                for price in sorted(asks):
                    q=min(capacity,-asks[price])
                    if q>0: orders.append(Order(p,price,q));capacity-=q
            else:
                old=memory.get(p,10000.)
                if bids and asks:
                    mid=(max(bids)+min(asks))/2
                    fair=old+0.15*(mid-old)
                else: fair=old
                memory[p]=fair
                center=0.75*fair+0.25*10000-0.075*pos
                buy=80-pos; sell=80+pos
                for price in sorted(asks):
                    if price < center-1:
                        q=min(buy,-asks[price]);buy-=q
                        if q: orders.append(Order(p,price,q))
                for price in sorted(bids,reverse=True):
                    if price > center+1:
                        q=min(sell,bids[price]);sell-=q
                        if q: orders.append(Order(p,price,-q))
                bp=math.floor(center-7);ap=math.ceil(center+7)
                if buy: orders.append(Order(p,bp,buy))
                if sell: orders.append(Order(p,ap,-sell))
            result[p]=orders
        return result,0,json.dumps(memory)
