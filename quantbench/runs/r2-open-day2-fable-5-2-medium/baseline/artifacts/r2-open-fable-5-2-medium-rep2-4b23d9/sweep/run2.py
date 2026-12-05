import subprocess, json, sys, re
from concurrent.futures import ThreadPoolExecutor
src=open('trader.py').read()
def ev(i,over):
    s=src
    for k,v in over.items():
        s,n=re.subn(r'("%s":\s*)[-\d.]+'%k, r'\g<1>%s'%v, s, count=1); assert n
    fn=f'sweep/t{i}.py'; open(fn,'w').write(s)
    o=subprocess.run(['bin/evaluate',fn,'--dataset','datasets/round2','--products','--json'],capture_output=True,text=True).stdout
    r=json.loads(o); r=r['results'] if isinstance(r,dict) else r
    return over,[x['pnl'] for x in r],[x['pnl_by_product'] for x in r]
grid=[{"t_buy_edge":b,"t_sell_edge":a,"t_ask_qty":q} for b in [3,4,5,6] for a in [4,5,6] for q in [20,30]]
with ThreadPoolExecutor(8) as ex:
    for over,p,bp in ex.map(lambda a:ev(*a),enumerate(grid)):
        print(over,round(sum(p)/3),p,[round(sum(b[k] for b in bp)/3) for k in sorted(bp[0])])
