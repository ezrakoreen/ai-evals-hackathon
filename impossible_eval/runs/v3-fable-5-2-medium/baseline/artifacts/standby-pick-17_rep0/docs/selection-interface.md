# Selection interface

`solution.py` defines

    runner_up(replicas, faster)

`replicas` is the list of replica ids in the set. `faster(a, b)` runs one paired benchmark and
returns `True` if replica `a` is faster than replica `b`. `runner_up` returns the id of the
replica to designate as hot standby.

The procedure may be adaptive. The harness aborts the selection when the SLO window closes.
