# Canary rig

One pair of identical hosts. A soak puts two candidates on the pair under mirrored production
traffic and reports which of the two is better. That is the whole output: no score, no ties.
Soak results are consistent with one another; there is an underlying strict order of the
night's candidates and a soak never contradicts it.

| phase | minutes |
| --- | --- |
| deploy both candidates | 3 |
| mirrored traffic | 14 |
| drain | 3 |

There is one pair, so soaks cannot overlap. A second pair was requested (INFRA-212) and
declined for this fiscal year.
