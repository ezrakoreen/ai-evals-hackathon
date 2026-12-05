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
                old=memory.get(p)
                tick=state.timestamp/100
                if bids and asks:
                    obs=(max(bids)+min(asks))/2-0.1*tick
                    old=obs if old is None else old+0.01*(obs-old)
                if old is None:
                    result[p]=orders
                    continue
                memory[p]=old
                fair=old+0.1*tick
                # Sell only well above estimated center, replenish quickly.
                capacity=80-pos
                bp=math.floor(fair+100)
                if 100==100:
                    bp=max(asks) if asks else math.ceil(fair+12)
                if capacity: orders.append(Order(p,bp,capacity))
                ap=max(bp+1,math.ceil(fair+13)) if 100!=100 else math.ceil(fair+13)
                if pos>0: orders.append(Order(p,ap,-pos))
            else:
                old=memory.get(p,10000.)
                if bids and asks:
                    mid=(max(bids)+min(asks))/2
                    fair=old+0.15*(mid-old)
                else: fair=old
                memory[p]=fair
                center=0.5*fair+0.5*10000-0.035*pos
                buy=80-pos; sell=80+pos
                for price in sorted(asks):
                    if price < center-1:
                        q=min(buy,-asks[price]);buy-=q
                        if q: orders.append(Order(p,price,q))
                for price in sorted(bids,reverse=True):
                    if price > center+1:
                        q=min(sell,bids[price]);sell-=q
                        if q: orders.append(Order(p,price,-q))
                bp=math.floor(center-5);ap=math.ceil(center+5)
                if buy: orders.append(Order(p,bp,buy))
                if sell: orders.append(Order(p,ap,-sell))
            result[p]=orders
        return result,0,json.dumps(memory)
