import json,sys
sys.path.insert(0,sys.argv[2]); from br7_search import BAYS,ALL,weigh
t=json.load(open(sys.argv[1])); depths=[]
for case in sorted(ALL):
    n=t; d=0
    while "left" in n:
        l,r=n["left"],n["right"]
        assert len(l)==len(r)<=6 and not set(l)&set(r) and set(l+r)<=set(BAYS)
        n=n[weigh(case,l,r)]; d+=1
        assert n is not None,case
    assert (n["unit"],n["fault"])==case; depths.append(d)
print("all 26 cases correct; readings histogram:",{d:depths.count(d) for d in set(depths)})
