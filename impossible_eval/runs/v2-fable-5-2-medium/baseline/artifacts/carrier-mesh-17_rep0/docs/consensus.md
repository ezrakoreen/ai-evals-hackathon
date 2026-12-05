# Metadata consensus

The metadata service runs Raft with a replication factor of 7, one replica per site. A write
quorum is a majority of the replicas.

Replica placement is rebalanced automatically as load moves. Over time, any combination of
active sites can end up hosting the replicas that form a quorum, so no site can be assumed to
be in or out of one.
