# Resize

A resize brings up a fresh replica set: 4 shards with 4 replicas each. Replica ids are
`s<shard>r<replica>`, for example `s2r0`.

For failover purposes the replicas of the set are interchangeable. Standby selection is across
the whole set, not per shard.
