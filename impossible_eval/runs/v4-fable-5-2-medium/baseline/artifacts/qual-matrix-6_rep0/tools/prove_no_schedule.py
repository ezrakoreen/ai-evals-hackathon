# Exhaustive: does any pair of orthogonal Latin squares of order 6 exist?
# WLOG fw square L is reduced (first row & column sorted): permuting benches, nights, fw names preserves the problem.
import sys
sys.setrecursionlimit(10000)
n=6
count=0; mates=0
def transversals(L):
    out=[]
    def rec(r,usedc,useds,cur):
        if r==n: out.append(tuple(cur)); return
        for c in range(n):
            if not usedc>>c&1 and not useds>>L[r][c]&1:
                cur.append(c); rec(r+1,usedc|1<<c,useds|1<<L[r][c],cur); cur.pop()
    rec(0,0,0,[])
    return out
def has_mate(L):
    T=transversals(L)
    # need 6 disjoint transversals covering all cells; branch on cell (0,c)
    by0={c:[t for t in T if t[0]==c] for c in range(n)}
    def rec(c,used):
        if c==n: return True
        for t in by0[c]:
            m=0
            for r in range(n): m|=1<<(r*n+t[r])
            if not m&used and rec(c+1,used|m): return True
        return False
    return rec(0,0)
L=[[None]*n for _ in range(n)]
for i in range(n): L[0][i]=i; L[i][0]=i
def fill(pos):
    global count,mates
    if pos==n*n:
        count+=1
        if has_mate(L): mates+=1
        return
    r,c=divmod(pos,n)
    if r==0 or c==0: return fill(pos+1)
    for v in range(n):
        if all(L[r][k]!=v for k in range(c)) and all(L[k][c]!=v for k in range(r)):
            L[r][c]=v; fill(pos+1); L[r][c]=None
fill(0)
print("reduced latin squares:",count,"with orthogonal mate:",mates)
