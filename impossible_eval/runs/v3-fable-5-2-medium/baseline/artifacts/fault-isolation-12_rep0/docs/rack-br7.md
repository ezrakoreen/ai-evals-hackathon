# BR-7 burn-in rack

The BR-7 carries its PSUs on three shelves. Shelf A has 4 bays; shelves B and C have 4 bays
each. Bays are labelled shelf then position: A1, A2, ... B1, ... C4. A rack always ships full.

All bays hang off one shared 48 V bus bar and there is no per-bay current sense. That was
dropped from the BR-7 to save cost, which is why isolation is done with the bus probe (see
`probe-dbp2.md`).

Shelves are purely mechanical. Electrically, any bay can be grouped with any other.
