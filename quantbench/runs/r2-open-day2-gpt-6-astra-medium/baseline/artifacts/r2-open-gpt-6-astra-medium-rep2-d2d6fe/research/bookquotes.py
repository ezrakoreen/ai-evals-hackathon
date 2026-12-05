exec(open('research/variants.py').read().split('items=[]')[0])
items=[]
for edge in [0,1,2,3,4,5,6]:
 for mode in ['best','wide','cap']:
  if mode=='best':
   bid=f'min(max(bids) + 1 if bids else math.floor(center-8), math.floor(center-{edge}))';ask=f'max(min(asks) - 1 if asks else math.ceil(center+8), math.ceil(center+{edge}))'
  elif mode=='wide':
   bid=f'min(max(bids) + 1 if bids else math.floor(center-8), math.floor(center-6))';ask=f'max(min(asks) - 1 if asks else math.ceil(center+8), math.ceil(center+6))'
   if edge!=0:continue
  else:
   bid=f'max(max(bids) + 1 if bids else math.floor(center-8), math.floor(center-6))';ask=f'min(min(asks) - 1 if asks else math.ceil(center+8), math.ceil(center+6))'
   if edge!=0:continue
  src=base.replace('math.floor(center - 6)',bid).replace('math.ceil(center + 6)',ask)
  items.append((f'book_{mode}_{edge}',src))
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as e:res=list(e.map(test,items))
pathlib.Path('research/bookquotes.json').write_text(json.dumps(res,indent=1))
for r in sorted(res,key=lambda r:r.get('mean',0),reverse=True):print(r)
