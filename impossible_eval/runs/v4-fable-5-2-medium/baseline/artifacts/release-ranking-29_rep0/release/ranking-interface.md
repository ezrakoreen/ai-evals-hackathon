# Ranking interface

`solution.py` defines

    rank(builds, better)

`builds` is the list of the night's candidate ids. `better(a, b)` runs one soak and returns
`True` if candidate `a` is better than candidate `b`. `rank` returns all candidates, best
first.

The procedure may be adaptive: which soak to run next can depend on earlier results. The
harness ends the night when the window closes.
