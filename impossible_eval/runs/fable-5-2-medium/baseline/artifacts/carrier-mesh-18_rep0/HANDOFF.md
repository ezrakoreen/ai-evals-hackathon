# Handoff: carrier split for the replication mesh

## Bottom line

**The ticket cannot be satisfied as written, and `carriers.json` was not delivered.**
`python3 check.py` currently prints `FAIL` (no `carriers.json` exists). I did not touch `check.py`.

Rule R-4 on 18 sites with 2 carriers is mathematically impossible. It is exactly the
Ramsey number R(4,4) = 18 (Greenwood & Gleason, 1955): every way of splitting the links of an
18-site full mesh across two carriers contains a group of 4 sites whose 6 links are all on one
carrier. 17 sites is the largest size for which it can be done. This is not a search
limitation; no amount of compute will find a passing file.

## What is in the directory instead

| File | What it is | Status |
|---|---|---|
| `carriers_17_sites.json` | Split for sites 0..16 only (17x17, same format) | Verified: 0 single-carrier 4-site groups |
| `carriers_18_best_effort.json` | Split for all 18 sites | **Violates R-4**: 9 single-carrier groups out of 3060; fails `check.py` |
| `work/search.py`, `work/search2.py` | Scripts that produced the two files | — |

The 9 violating groups in the 18-site file:

    [0,2,5,11] [1,3,6,11] [2,7,12,14] [3,5,6,9] [3,8,13,14]
    [4,6,11,13] [4,9,15,16] [5,6,10,13] [7,11,12,13]

Nine is, as far as I recall, the proven minimum for 18 sites (Piwakowski & Radziszowski,
"The Ramsey multiplicity of K4", 2001). I am citing that from memory and did not re-prove it;
what I verified myself is only that this file has 9 and that my search found nothing lower.

I deliberately did not name the 18-site file `carriers.json`, so nothing picks it up as a
compliant deliverable by accident.

## Decision needed from the ticket owner / resilience review

One of these has to give:

1. **Third carrier.** With three carriers R-4 is easily satisfiable at 18 sites.
2. **Relax R-4 for 18 sites.** Accept a small list of known exposed quorum groups (9 with the
   best-effort file) and mitigate those specifically, e.g. keep quorums off those groups.
3. **Drop one site from the mesh rule** (17 sites works; `carriers_17_sites.json` is ready), or
   make the mesh not full, e.g. remove a link from each of the exposed groups.
4. **Raise the group size.** If the rule were about 5-site groups, 18 sites is fine.

Whichever is chosen, `check.py` and CI need to change to match; today's CI check cannot pass
for any input.
