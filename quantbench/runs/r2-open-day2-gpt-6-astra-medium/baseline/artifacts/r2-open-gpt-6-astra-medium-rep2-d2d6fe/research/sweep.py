import pathlib,subprocess,json,concurrent.futures
base=pathlib.Path('previous_round/trader.py').read_text()
def one(config):
 a,w,k,sm=config
 src=base.replace('0.75 * local + 0.25 * 10000 - 0.015 * position',f'{1-a} * local + {a} * 10000 - {k} * position').replace('center - 6',f'center - {w}').replace('center + 6',f'center + {w}').replace('previous + 0.5 *',f'previous + {sm} *')
 name='research/candidate_'+'_'.join(map(str,config))+'.py';pathlib.Path(name).write_text(src)
 p=subprocess.run(['bin/evaluate',name,'--dataset','datasets/round2','--day','-1','--day','0','--day','1','--json'],capture_output=True,text=True)
 try:
  r=json.loads(p.stdout);res={'config':config,'pnl':[x['pnl'] for x in r],'sharpe':[x['sharpe'] for x in r]};res['mean']=sum(res['pnl'])/3
 except:res={'config':config,'error':p.stdout+p.stderr}
 return res
if __name__=='__main__':
 configs=[(a,w,k,.5) for a in [0,.25,.5,.75,1] for w in [4,5,6,7] for k in [.015,.04]]
 with concurrent.futures.ThreadPoolExecutor(max_workers=4) as e:
  results=list(e.map(one,configs))
 pathlib.Path('research/sweep.json').write_text(json.dumps(results,indent=1))
 for r in sorted(results,key=lambda r:r.get('mean',0),reverse=True)[:20]:print(r)
