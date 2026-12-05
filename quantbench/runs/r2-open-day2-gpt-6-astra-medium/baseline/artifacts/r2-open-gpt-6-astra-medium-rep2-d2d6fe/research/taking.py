exec(open('research/variants.py').read().split('items=[]')[0])
base=pathlib.Path('research/book_best_5.py').read_text()
items=[]
for a in [0,.25,.5]:
 for k in [0,.015,.04]:
  for take in [-2,0,1,2,3,4]:
   src=base.replace('0.75 * local + 0.25 * 10000 - 0.015 * position',f'{1-a} * local + {a} * 10000 - {k} * position').replace('if price < center:',f'if price < center + {take}:').replace('if price > center:',f'if price > center - {take}:')
   items.append((f'take_{a}_{k}_{take}',src))
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as e:res=list(e.map(test,items))
pathlib.Path('research/taking.json').write_text(json.dumps(res,indent=1))
for r in sorted(res,key=lambda r:r.get('mean',0),reverse=True)[:20]:print(r)
