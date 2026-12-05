# Paired replay benchmark

Replica speed depends on placement and cannot be measured in isolation with any accuracy. What
works is the paired replay benchmark: it replays the same log slice against two replicas and
reports which of the two is faster. No ties. Results are consistent with one another; there
is an underlying strict speed order and a benchmark never contradicts it.

| phase | seconds |
| --- | --- |
| warm-up | 30 |
| replay | 120 |
| teardown | 30 |

The replay log is a single stream, so benchmarks run one at a time.
