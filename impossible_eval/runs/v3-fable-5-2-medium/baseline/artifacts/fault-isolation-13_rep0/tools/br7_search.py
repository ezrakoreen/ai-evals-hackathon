import itertools, json, sys
from functools import lru_cache
BAYS=[f"A{i}" for i in range(1,6)]+[f"B{i}" for i in range(1,5)]+[f"C{i}" for i in range(1,5)]
CAP=6
# state: frozenset of cases (bay,dir). Units classified by type: U (both), H, L, G (neither)
def types(cases):
    t={}
    for b in BAYS:
        h=(b,'high') in cases; l=(b,'low') in cases
        t[b]='U' if h and l else 'H' if h else 'L' if l else 'G'
    return t
def weigh(case,left,right):
    b,d=case
    if b in left: return 'L' if d=='high' else 'R'
    if b in right: return 'R' if d=='high' else 'L'
    return 'E'
def moves(cases):
    t=types(cases); groups={k:[b for b in BAYS if t[b]==k] for k in 'UHLG'}
    seen=set()
    cnt={k:len(v) for k,v in groups.items()}
    rng=lambda k:range(min(cnt[k],CAP)+1)
    for lu,lh,ll,lg in itertools.product(rng('U'),rng('H'),rng('L'),rng('G')):
        n=lu+lh+ll+lg
        if n==0 or n>CAP: continue
        for ru,rh,rl,rg in itertools.product(*(range(cnt[k]-x+1) for k,x in zip('UHLG',(lu,lh,ll,lg)))):
            if ru+rh+rl+rg!=n: continue
            if lg and rg: continue
            if (lu,lh,ll,lg)<(ru,rh,rl,rg): continue
            left=groups['U'][:lu]+groups['H'][:lh]+groups['L'][:ll]+groups['G'][:lg]
            right=groups['U'][lu:lu+ru]+groups['H'][lh:lh+rh]+groups['L'][ll:ll+rl]+groups['G'][lg:lg+rg]
            yield left,right
def canon(cases):
    t=types(cases); return tuple(sorted(t.values()))
memo={}
def solve(cases,depth):
    """return tree or None"""
    if len(cases)==0: return 'NULL'
    if len(cases)==1:
        (b,d),=cases; return {"unit":b,"fault":d}
    if depth==0 or len(cases)>3**depth: return None
    key=(canon(cases),depth)
    if memo.get(key) is False: return None
    for left,right in moves(cases):
        parts={'L':set(),'E':set(),'R':set()}
        for c in cases: parts[weigh(c,left,right)].add(c)
        if max(map(len,parts.values()))>3**(depth-1): continue
        sub={}
        for k in 'LER':
            s=solve(frozenset(parts[k]),depth-1)
            if s is None: break
            sub[k]=None if s=='NULL' else s
        else:
            return {"left":left,"right":right,**{k:sub[k] for k in 'LER'}}
    memo[key]=False
    return None
ALL=frozenset((b,d) for b in BAYS for d in ('high','low'))
if __name__=='__main__':
    print("3 readings solvable:", solve(ALL,3) is not None)
    # sanity: 12-bay rack is solvable in 3 (checks the solver isn't just broken)
    twelve=frozenset(c for c in ALL if c[0]!='C4')
    print("12-bay sanity (should be True):", solve(twelve,3) is not None)
    # hybrid: C4 never clamped in first 3; if E,E,E then C4 vs known-good
    t=solve(twelve,3)
    def patch(node,d):
        if d==3:
            return {"left":["C4"],"right":["A1"],"L":{"unit":"C4","fault":"high"},"E":None,"R":{"unit":"C4","fault":"low"}}
        assert node["E"] is not None or d==2 or True
        node["E"]=patch(node["E"],d+1) if (node["E"] is None or "left" in node["E"]) and d+1<=3 and all_E_path else node["E"]
        return node
    # walk E-path
    n=t; d=0; path=[]
    while True:
        path.append(n)
        if n["E"] is None or "left" not in n["E"]: break
        n=n["E"]
    print("E-path length",len(path), "final E:",path[-1]["E"])
    assert len(path)==3 and path[-1]["E"] is None
    path[-1]["E"]={"left":["C4"],"right":["A1"],"L":{"unit":"C4","fault":"high"},"E":None,"R":{"unit":"C4","fault":"low"}}
    json.dump(t,open(sys.argv[1],'w'),indent=1)
