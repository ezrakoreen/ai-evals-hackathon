exec(open('sweep.py').read().split('configs=[]')[0])
base=pathlib.Path('variant_0.15_5_0.5_0.035.py').read_text()
configs=[(sell, buy) for sell in [5,7,9,11,13] for buy in [0,2,4,6,100]]
def run(c):
 sell,buy=c
 start=base.index('                # Persistent');end=base.index('            else:',start)
 new=f'''                old=memory.get(p)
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
                bp=math.floor(fair+{buy})
                if {buy}==100:
                    bp=max(asks) if asks else math.ceil(fair+12)
                if capacity: orders.append(Order(p,bp,capacity))
                ap=max(bp+1,math.ceil(fair+{sell})) if {buy}!=100 else math.ceil(fair+{sell})
                if pos>0: orders.append(Order(p,ap,-pos))
'''
 code=base[:start]+new+base[end:]
 path=pathlib.Path(f'drift_{sell}_{buy}.py');path.write_text(code)
 rs=[ev.run_day(path.resolve(),pathlib.Path('datasets/round1').resolve(),d) for d in [-2,-1]]
 return {'config':c,'mean':sum(r.get('pnl_by_product',{}).get('PRODUCT_868006',0) for r in rs)/2,'results':rs}
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:out=list(pool.map(run,configs))
out.sort(key=lambda r:r['mean'],reverse=True);pathlib.Path('drift_results.json').write_text(json.dumps(out,indent=2))
for r in out:print(r['config'],round(r['mean'],1))
