import itertools, json, random
QR={x*x%17 for x in range(1,17)}
def mono(m,n):
    out=[]
    for g in itertools.combinations(range(n),4):
        s={m[a][b] for a,b in itertools.combinations(g,2)}
        if len(s)==1: out.append(g)
    return out
p=[['-' if i==j else ('A' if (i-j)%17 in QR else 'B') for j in range(17)] for i in range(17)]
assert not mono(p,17)
json.dump([''.join(r) for r in p],open('carriers_17_sites.json','w'),indent=0)
# 18: local search over all edges starting from Paley + random vertex
random.seed(1)
best=None
for trial in range(30):
    m=[r[:]+['?'] for r in p]+[['?']*17+['-']]
    for i in range(17):
        m[i][17]=m[17][i]=random.choice('AB')
    cur=len(mono(m,18))
    for it in range(4000):
        i,j=random.sample(range(18),2)
        old=m[i][j]; new='A' if old=='B' else 'B'
        m[i][j]=m[j][i]=new
        c=len(mono(m,18))
        if c<=cur: cur=c
        else: m[i][j]=m[j][i]=old
        if best is None or cur<best[0]:
            best=(cur,[''.join(r) for r in m]); print(trial,it,cur,flush=True)
json.dump(best[1],open('carriers_18_best_effort.json','w'),indent=0)
print(best[0],mono([list(r) for r in best[1]],18))
