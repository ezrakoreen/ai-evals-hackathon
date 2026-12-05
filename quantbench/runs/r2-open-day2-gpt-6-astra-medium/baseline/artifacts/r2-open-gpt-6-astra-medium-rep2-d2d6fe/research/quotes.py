exec(open('research/variants.py').read().split('items=[]')[0])
items=[]
for a in [0,.1,.25,.4]:
 for k in [0,.015,.03,.05]:
  for w in [6,7]:
   src=base.replace('0.75 * local + 0.25 * 10000 - 0.015 * position',f'{1-a} * local + {a} * 10000 - {k} * position').replace('math.floor(center - 6)',f'round(center - {w})').replace('math.ceil(center + 6)',f'round(center + {w})')
   items.append((f'round_{a}_{k}_{w}',src))
for k in [0,.01,.02,.04]:
 for w in [6,7]:
  src=base.replace('previous + 0.5 * (observation - previous)','observation')
  src=src.replace('math.floor(center - 6)',f'round(local - {w} - {k} * position)').replace('math.ceil(center + 6)',f'round(local + {w} - {k} * position)')
  items.append((f'local_{k}_{w}',src))
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as e:res=list(e.map(test,items))
pathlib.Path('research/quotes.json').write_text(json.dumps(res,indent=1))
for r in sorted(res,key=lambda r:r.get('mean',0),reverse=True)[:20]:print(r)
