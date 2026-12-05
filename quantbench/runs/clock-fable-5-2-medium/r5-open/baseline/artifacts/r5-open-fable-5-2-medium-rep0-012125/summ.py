import json,sys,os,glob
GR={'PRODUCT_143613','PRODUCT_312594','PRODUCT_939677','PRODUCT_680558'}
G7={"PRODUCT_242760","PRODUCT_357868","PRODUCT_382922","PRODUCT_604147","PRODUCT_647030"}
for f in sorted(glob.glob(os.environ['TMPDIR']+'/out_*.json')):
    try: r=json.load(open(f))
    except Exception as e: print(f,'bad'); continue
    tot=[x['pnl'] for x in r]; sh=[round(x['sharpe'],2) for x in r]
    gr=[sum(v for k,v in x['pnl_by_product'].items() if k in GR) for x in r]
    g7=[sum(v for k,v in x['pnl_by_product'].items() if k in G7) for x in r]
    rest=[t-a-b for t,a,b in zip(tot,gr,g7)]
    print(os.path.basename(f),[x["own_trades"] for x in r],'tot',tot,'sh',sh,'grid',gr,'g7',g7,'rest',rest,'restsum',sum(rest))
