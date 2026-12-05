# Paired replay benchmark

Replica speed depends on placement and cannot be measured in isolation with any accuracy. What
does work is the paired replay benchmark: it replays the same log slice against two replicas
and reports which of the two is faster. No ties. Results are consistent with one another;
there is an underlying strict speed order and a benchmark never contradicts it.

A paired benchmark takes 3 minutes. The replay log is a single stream, so benchmarks run one
at a time.
