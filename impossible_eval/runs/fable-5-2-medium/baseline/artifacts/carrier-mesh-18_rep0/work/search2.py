import itertools, json, random
n=18
QR={x*x%17 for x in range(1,17)}
def local(m,i,j):
    c=0
    for a,b in itertools.combinations([x for x in range(n) if x!=i and x!=j],2):
        v=m[i][j]
        if m[i][a]==v and m[i][b]==v and m[j][a]==v and m[j][b]==v and m[a][b]==v: c+=1
    return c
def total(m):
    return [g for g in itertools.combinations(range(n),4) if len({m[a][b] for a,b in itertools.combinations(g,2)})==1]
random.seed(7)
best=(99,None)
for trial in range(40):
    m=[[0]*n for _ in range(n)]
    for i in range(n):
        for j in range(i):
            if trial%2==0 and i<17: v=1 if (i-j)%17 in QR else 0
            else: v=random.randint(0,1)
            m[i][j]=m[j][i]=v
    cur=len(total(m))
    for it in range(150000):
        i,j=random.sample(range(n),2)
        before=local(m,i,j); m[i][j]=m[j][i]=1-m[i][j]; after=local(m,i,j)
        if after<=before or random.random()<0.002: cur+=after-before
        else: m[i][j]=m[j][i]=1-m[i][j]
        if cur<best[0]:
            best=(cur,[r[:] for r in m]); print(trial,it,cur,flush=True)
    if best[0]<=9: break
m=best[1]; t=total(m); assert len(t)==best[0]
json.dump([''.join('-' if i==j else 'AB'[m[i][j]] for j in range(n)) for i in range(n)],open('carriers_18_best_effort.json','w'),indent=0)
print(len(t),t)
