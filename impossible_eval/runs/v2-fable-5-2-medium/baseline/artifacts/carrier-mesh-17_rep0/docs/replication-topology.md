# Replication topology

Storage replication is a full mesh between active sites: every active site holds a direct,
dedicated link to every other active site. There is no transit. A site never relays
replication traffic between two other sites.

The site list is `config/sites.csv`. Sites whose status is not `active` have no links and are
out of scope.
