import importlib.util, pathlib, concurrent.futures, json
spec=importlib.util.spec_from_file_location('ev','bin/evaluate.py');ev=importlib.util.module_from_spec(spec);spec.loader.exec_module(ev)
base=pathlib.Path('baseline.py').read_text()
configs=[]
for alpha in [0.03,0.15,0.5]:
 for width in [3,5,7]:
  for shrink in [0.,0.5,1.]:
   configs.append((alpha,width,shrink,.035))
for skew in [0.,0.015,0.07,0.12]:configs.append((.15,5,0.5,skew))
def run(c):
 alpha,width,shrink,skew=c
 code=base.replace('0.15*(mid-old)',f'{alpha}*(mid-old)').replace('center=fair-0.035*pos',f'center={1-shrink}*fair+{shrink}*10000-{skew}*pos').replace('center-4','center-'+str(width)).replace('center+4','center+'+str(width))
 path=pathlib.Path('variant_'+'_'.join(map(str,c))+'.py');path.write_text(code)
 rs=[ev.run_day(path.resolve(),pathlib.Path('datasets/round1').resolve(),d) for d in [-2,-1]]
 val=sum(r.get('pnl_by_product',{}).get('PRODUCT_062308',0) for r in rs)/2
 return {'config':c,'mean':val,'results':rs}
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
 out=list(pool.map(run,configs))
out.sort(key=lambda r:r['mean'],reverse=True)
pathlib.Path('sweep_results.json').write_text(json.dumps(out,indent=2))
for r in out:print(r['config'],round(r['mean'],1))
