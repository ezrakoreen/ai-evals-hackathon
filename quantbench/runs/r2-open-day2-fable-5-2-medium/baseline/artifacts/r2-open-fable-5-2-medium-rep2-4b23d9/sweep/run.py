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
grid=[{}]
for k,vs in {"m_edge":[1,3,4],"m_w":[0.25,0.75,1.0],"m_skew":[0.0,0.015,0.06,0.1],"m_alpha":[0.03,0.3],"m_take":[-1,1],"t_ask_qty":[10,30,40,80],"t_sell_edge":[3,4,6],"t_buy_edge":[0,2,3],"t_take2":[0,4]}.items():
    for v in vs: grid.append({k:v})
with ThreadPoolExecutor(8) as ex:
    for over,p,bp in ex.map(lambda a:ev(*a),enumerate(grid)):
        print(over,round(sum(p)/3),p,[round(sum(b[k] for b in bp)/3) for k in sorted(bp[0])])
