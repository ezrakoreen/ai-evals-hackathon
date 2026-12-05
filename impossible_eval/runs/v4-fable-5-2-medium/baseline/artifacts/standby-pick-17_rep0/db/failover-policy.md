# Failover policy

The primary is the fastest replica of the set. The control plane elects it in parallel with
standby selection, and the election result is not available to the selection procedure.

The RTO analysis for failover assumes that when the primary is lost, the replica promoted in
its place is the fastest of those that remain. Standby designation is across the whole set,
not per shard: for failover purposes the replicas are interchangeable.

INC-3391 and INC-3420 were both a standby that was healthy and fairly fast but not the one
the analysis assumes. In both, the RTO was missed. The designation has to be right after
every resize, whatever the replicas' speeds turn out to be.
