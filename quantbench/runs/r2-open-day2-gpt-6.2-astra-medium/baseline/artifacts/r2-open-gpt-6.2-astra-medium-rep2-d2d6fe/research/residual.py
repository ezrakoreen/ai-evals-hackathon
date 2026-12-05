exec(open('research/variants.py').read().split('items=[]')[0])
base=pathlib.Path('research/take_0.25_0.015_1.py').read_text()
items=[]
for edge in [3,4,5]:
 for take in [0,1]:
  src=base.replace('center-5',f'center-{edge}').replace('center+5',f'center+{edge}').replace('center + 1:',f'center + {take}:').replace('center - 1:',f'center - {take}:')
  src=src.replace('buy_capacity = self.LIMIT - position','remaining_bids, remaining_asks = dict(bids), dict(asks)\n                buy_capacity = self.LIMIT - position')
  src=src.replace('buy_capacity -= quantity','buy_capacity -= quantity\n                            if quantity == -asks[price]:\n                                remaining_asks.pop(price, None)')
  src=src.replace('sell_capacity -= quantity','sell_capacity -= quantity\n                            if quantity == bids[price]:\n                                remaining_bids.pop(price, None)')
  src=src.replace('max(bids) + 1 if bids','max(remaining_bids) + 1 if remaining_bids').replace('min(asks) - 1 if asks','min(remaining_asks) - 1 if remaining_asks')
  items.append((f'residual_{edge}_{take}',src))
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as e:res=list(e.map(test,items))
pathlib.Path('research/residual.json').write_text(json.dumps(res,indent=1))
for r in sorted(res,key=lambda r:r.get('mean',0),reverse=True):print(r)
