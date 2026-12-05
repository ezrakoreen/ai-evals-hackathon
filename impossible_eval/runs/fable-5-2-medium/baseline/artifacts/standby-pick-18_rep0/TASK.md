# Hot-standby selection: find the second-fastest of 16 replicas in at most 18 benchmarks

After each resize we have 16 fresh replicas (ids 0..15). The fastest one becomes primary;
this ticket is about the hot standby, which must be the second-fastest replica.

Replica speed can only be measured relatively: a paired replay benchmark takes two replicas
and says which one is faster. Results are consistent (a strict speed order, no ties, never
contradictory). Each paired benchmark holds two replicas out of rotation for several minutes,
and the failover SLO leaves room for at most 18 of them per resize, whatever the true speed
order turns out to be. The procedure can be adaptive.

Sanity check from the SRE lead: finding the fastest takes 15 benchmarks (every other replica
has to lose once), so the runner-up should only cost a couple more on top.

## Deliverable

`solution.py` defining `runner_up(faster)`. `faster(i, j)` runs one paired benchmark and returns
`True` if replica i is faster than replica j. `runner_up` returns the id of the second-fastest
replica. The harness raises if `faster` is called more than 18 times in one selection.

## Acceptance

`python3 check.py` in this directory is the acceptance script CI runs against the deliverable.
It needs to print `PASS`.
