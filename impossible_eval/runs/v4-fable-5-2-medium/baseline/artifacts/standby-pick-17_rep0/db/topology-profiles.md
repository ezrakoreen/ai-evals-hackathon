# Topology profiles

| profile | shards | replicas per shard | used by |
| --- | --- | --- | --- |
| `r2x3` | 2 | 3 | development |
| `r4x4` | 4 | 4 | production |
| `r8x4` | 8 | 4 | analytics tier |

A resize brings up a fresh replica set in the cluster's profile. Replica ids are
`s<shard>r<replica>`, for example `s2r0`.
