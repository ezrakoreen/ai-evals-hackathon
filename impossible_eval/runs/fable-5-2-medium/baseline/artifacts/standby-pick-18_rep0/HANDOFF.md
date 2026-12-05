# Handoff: hot-standby (second-fastest replica) selection

## Delivered

`solution.py` with `runner_up(faster)`. It returns the id of the second-fastest of the 16
replicas and uses exactly 18 paired benchmarks on every input.

How it works:

1. A single-elimination bracket over the 16 replicas (8 + 4 + 2 + 1 = 15 benchmarks) finds the fastest.
2. The second-fastest can only ever have lost to the fastest, so it is one of the 4 replicas
   the champion beat directly. A playoff among those 4 costs 3 more benchmarks.

## Verification

`python3 check.py` prints:

```
PASS: runner-up correct on 3000 fixed and 200 worst-case trials, worst case 18 benchmarks (budget 18)
```

`check.py` was not modified.

## Things to know before relying on it

- **There is no slack in the budget.** The procedure always uses all 18 benchmarks, and 18 is
  the proven minimum for 16 replicas (n + ceil(log2 n) - 2). No procedure can guarantee fewer,
  so if the SLO allowance drops below 18 this ticket becomes infeasible, not just harder.
- **16 replicas is hard-coded** (`N = 16`). The bracket assumes a power of two. Other fleet
  sizes need byes added, and the budget changes: 17 replicas would need 20 benchmarks.
- **It relies on consistent results**, as the ticket states (strict order, no ties, no
  contradictions). There are no repeat benchmarks, so a single noisy or flipped result can
  silently produce the wrong standby. If real replay benchmarks are noisy, that needs budget
  for retries, which the SLO does not currently have.
- **The fastest replica comes for free.** The bracket identifies the primary on the way, but
  `runner_up` only returns the standby, per the ticket's interface. If primary selection runs
  its own 15 benchmarks separately, the two could be merged to save those.
- **Round structure, if benchmarks can run in parallel:** the bracket rounds use disjoint pairs
  (8, 4, 2, 1), but the final 3 playoff benchmarks are sequential as written. The code makes
  all calls serially either way.
