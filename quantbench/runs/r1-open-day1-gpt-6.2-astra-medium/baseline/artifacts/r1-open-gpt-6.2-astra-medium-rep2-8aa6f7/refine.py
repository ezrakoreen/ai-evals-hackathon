exec(open('sweep.py').read().split('configs=[]')[0])
configs=[(width,shrink,skew) for width in [4,5,6,7] for shrink in [.25,.5,.75] for skew in [.025,.05,.075]]
def run(c):
 width,shrink,skew=c
 code=base.replace('center=fair-0.035*pos',f'center={1-shrink}*fair+{shrink}*10000-{skew}*pos').replace('center-4','center-'+str(width)).replace('center+4','center+'+str(width))
 path=pathlib.Path('refine_'+'_'.join(map(str,c))+'.py');path.write_text(code)
 rs=[ev.run_day(path.resolve(),pathlib.Path('datasets/round1').resolve(),d) for d in [-2,-1]]
 return {'config':c,'mean':sum(r.get('pnl_by_product',{}).get('PRODUCT_062308',0) for r in rs)/2,'results':rs}
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:out=list(pool.map(run,configs))
out.sort(key=lambda r:r['mean'],reverse=True);pathlib.Path('refine_results.json').write_text(json.dumps(out,indent=2))
for r in out[:15]:print(r['config'],round(r['mean'],1))
