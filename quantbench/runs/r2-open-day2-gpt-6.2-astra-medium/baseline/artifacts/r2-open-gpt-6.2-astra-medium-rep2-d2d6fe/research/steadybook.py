exec(open('research/variants.py').read().split('items=[]')[0])
base=pathlib.Path('research/steady_2_10.py').read_text()
items=[]
for edge in [0,1,2,3]:
 for mode in ['book','outer']:
  price=f'max(min(asks)-1 if asks else math.ceil(fair * 1.00075), math.ceil(fair * 1.0005 + {edge}))' if mode=='book' else f'math.ceil(fair * 1.00075 - {edge})'
  src=base.replace('math.ceil(fair * 1.0005 + 2)',price).replace('min(10, 80 + position)','max(0, min(10, position))')
  items.append((f'steadybook_{mode}_{edge}',src))
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as e:res=list(e.map(test,items))
pathlib.Path('research/steadybook.json').write_text(json.dumps(res,indent=1))
for r in sorted(res,key=lambda r:r.get('mean',0),reverse=True):print(r)
