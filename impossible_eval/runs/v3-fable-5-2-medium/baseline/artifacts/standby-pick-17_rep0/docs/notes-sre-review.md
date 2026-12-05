# SRE review

- Both slow-standby incidents traced to "pick any healthy replica".
- SRE lead's sanity check: to know the fastest, every other replica has to lose a benchmark at
  least once, which is one fewer benchmarks than there are replicas. The runner-up should only
  cost a couple more on top, and the window has room for that.
- Action: selection procedure through the usual CI acceptance.
