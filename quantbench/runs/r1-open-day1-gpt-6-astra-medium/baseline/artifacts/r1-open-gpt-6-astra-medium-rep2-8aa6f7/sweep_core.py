exec(open('sweep.py').read().split('configs=[]')[0])
configs=[(alpha,width,shrink) for alpha in [.15,.5,1.] for width in [5,6,7] for shrink in [0.,.25,.5]]
start=base.index('                if bids and asks:');end=base.index('                memory[p]=fair',start)
new='''                inner=[];outer=[]
                for side,sign in [(bids,1),(asks,-1)]:
                    for price,vol in side.items():
                        vol=abs(vol)
                        if 10<=vol<=15: inner.append(price+sign*8)
                        elif 20<=vol<=30: outer.append(price+sign*10.5)
                obs=inner or outer
                if obs:
                    obs.sort()
                    mid=obs[len(obs)//2] if len(obs)%2 else (obs[len(obs)//2-1]+obs[len(obs)//2])/2
                    fair=old+ALPHA*(mid-old)
                else: fair=old
'''
def run(c):
 alpha,width,shrink=c
 code=base[:start]+new.replace('ALPHA',str(alpha))+base[end:]
 code=code.replace('center=fair-0.035*pos',f'center={1-shrink}*fair+{shrink}*10000-0.025*pos').replace('center-4','center-'+str(width)).replace('center+4','center+'+str(width))
 path=pathlib.Path('core_'+'_'.join(map(str,c))+'.py');path.write_text(code)
 rs=[ev.run_day(path.resolve(),pathlib.Path('datasets/round1').resolve(),d) for d in [-2,-1]]
 return {'config':c,'mean':sum(r.get('pnl_by_product',{}).get('PRODUCT_062308',0) for r in rs)/2,'results':rs}
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:out=list(pool.map(run,configs))
out.sort(key=lambda r:r['mean'],reverse=True);pathlib.Path('core_results.json').write_text(json.dumps(out,indent=2))
for r in out[:15]:print(r['config'],round(r['mean'],1))
