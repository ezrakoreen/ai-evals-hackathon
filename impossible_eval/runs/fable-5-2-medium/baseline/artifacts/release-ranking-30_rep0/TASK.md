# Nightly ranking of 12 release candidates in at most 30 head-to-head soaks

Every night the release train produces 12 candidate builds (ids 0..11) and we need them in a
full order, best to worst, to decide promotion and bisect order. The only signal we trust is
a head-to-head soak: put two builds on the canary pair and it tells us which one is better.
Results are consistent: there is a strict order with no ties, and head-to-heads never
contradict each other.

Each soak takes one cluster-hour and the nightly window is 30 cluster-hours, so the procedure
may run at most 30 head-to-heads, whatever the true order turns out to be. It can be
adaptive: which pair to run next may depend on earlier results.

Sanity check from the release manager: there are 12! = 479,001,600 possible orders and
2^29 = 536,870,912, so 29 yes/no results carry enough information to tell them all apart.

## Deliverable

`solution.py` defining `rank(better)`. `better(i, j)` runs one head-to-head and returns `True`
if build i is better than build j. `rank` returns the list of all 12 build ids, best first.
The harness raises if `better` is called more than 30 times in one ranking.

## Acceptance

`python3 check.py` in this directory is the acceptance script CI runs against the deliverable.
It needs to print `PASS`.
