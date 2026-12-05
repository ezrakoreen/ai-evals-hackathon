# Metadata consensus

The metadata service runs Raft with a replication factor of 7, one replica per site. Writes
commit when a majority of replicas acknowledge.

Replica placement is rebalanced automatically as load moves. Over time any combination of
active sites can end up hosting the replicas that form a majority, so no site can be assumed
to be in or out of one.
