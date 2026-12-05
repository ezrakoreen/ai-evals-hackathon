import pathlib,subprocess,json,concurrent.futures
base=pathlib.Path('previous_round/trader.py').read_text()
def test(item):
 name,src=item;path='research/'+name+'.py';pathlib.Path(path).write_text(src)
 p=subprocess.run(['bin/evaluate',path,'--dataset','datasets/round2','--day','-1','--day','0','--day','1','--json'],capture_output=True,text=True)
 try:
  r=json.loads(p.stdout);res={'name':name,'pnl':[x['pnl'] for x in r],'sharpe':[x['sharpe'] for x in r]};res['mean']=sum(res['pnl'])/3
 except:res={'name':name,'error':p.stdout+p.stderr}
 return res
items=[]
for sm in [.1,.25,.75,1]:
 for clip in [False,True]:
  src=base.replace('previous + 0.5 * (observation - previous)',f'previous + {sm} * '+ ('max(-2, min(2, observation - previous))' if clip else '(observation - previous)'))
  items.append((f'filter_{sm}_{clip}',src))
for offset in [0,1,2,3,4,5]:
 for qty in [10,80]:
  code=f'''
                # Track observed midpoint around a known development drift.
                last_time = memory.get('steady_time', state.timestamp)
                fair = memory.get('steady_fair')
                if fair is not None:
                    fair += .001 * (state.timestamp - last_time)
                if bids and asks:
                    obs = (max(bids) + min(asks)) / 2
                    fair = obs if fair is None else fair + .05 * (obs - fair)
                if fair is not None:
                    memory['steady_fair'] = fair
                    memory['steady_time'] = state.timestamp
                    ask = math.ceil(fair * 1.0005 + {offset})
                    orders.append(Order(product, ask, -min({qty}, 80 + position)))
'''
  src=base.replace("            elif product == 'PRODUCT_062308':",code+"\n            elif product == 'PRODUCT_062308':")
  items.append((f'steady_{offset}_{qty}',src))
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as e:res=list(e.map(test,items))
pathlib.Path('research/variants.json').write_text(json.dumps(res,indent=1))
for r in sorted(res,key=lambda r:r.get('mean',0),reverse=True):print(r)
