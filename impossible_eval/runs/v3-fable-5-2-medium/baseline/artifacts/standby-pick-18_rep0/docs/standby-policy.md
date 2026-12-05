# Standby policy

The primary is the fastest replica of the set. It is elected by the control plane in parallel
with standby selection, and the election result is not available to the selection procedure.

The hot standby must be the second-fastest replica of the set. Not a fast one: that one. The
RTO analysis for failover assumes it, and the two incidents this quarter were both a "fast
enough" standby that was not.

The designation has to be right after every resize, whatever the replicas' true speeds.
