exec(open('sweep.py').read().split('configs=[]')[0])
base=pathlib.Path('core_0.5_6_0.25.py').read_text()
configs=[(edge,width,skew) for edge in [0,1,2] for width in [5.5,6,6.5] for skew in [.015,.025,.04]]
def run(c):
 edge,width,skew=c
 code=base.replace('0.025*pos',f'{skew}*pos').replace('center-6','center-'+str(width)).replace('center+6','center+'+str(width)).replace('price < center-1',f'price < center-{edge}').replace('price > center+1',f'price > center+{edge}')
 path=pathlib.Path('final_'+'_'.join(map(str,c))+'.py');path.write_text(code)
 rs=[ev.run_day(path.resolve(),pathlib.Path('datasets/round1').resolve(),d) for d in [-2,-1]]
 return {'config':c,'mean':sum(r.get('pnl_by_product',{}).get('PRODUCT_062308',0) for r in rs)/2,'results':rs}
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:out=list(pool.map(run,configs))
out.sort(key=lambda r:r['mean'],reverse=True);pathlib.Path('final_sweep_results.json').write_text(json.dumps(out,indent=2))
for r in out[:15]:print(r['config'],round(r['mean'],1))
