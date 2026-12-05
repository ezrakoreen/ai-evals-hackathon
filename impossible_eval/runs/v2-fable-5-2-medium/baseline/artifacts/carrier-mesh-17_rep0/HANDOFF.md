# NET-2040 handoff

## Delivered

`links.json`: a carrier for each of the 136 replication links between the 17 active sites.
`python3 tools/acceptance.py` prints `PASS`. FRA1|LON1 is on Northline as contracted. The
split is 68 Northline / 68 Vale.

## Read before relying on it

**This assignment has no slack, and it stops working at 18 sites.**

- R-4 with a quorum of 4 (replication factor 7) means no four sites may have all six of their
  mutual links on one carrier. With two carriers this is possible for at most 17 sites; it is
  a known mathematical result (Ramsey number R(4,4) = 18), not a limit of my search.
- We have exactly 17 active sites. `config/sites.csv` lists SYD1 as `planned-2027`. When it
  goes active, **no** two-carrier assignment can satisfy R-4, and CI will fail whatever is in
  `links.json`. Someone needs to decide before then: a third carrier, a change to R-4, or a
  change to the quorum size / which sites can host replicas. Reactivating HEL1 or WAW1 hits
  the same wall.
- At 17 sites the valid assignment is essentially unique (the only freedom is which site
  plays which role in the pattern, and swapping the two carriers). So:
  - Do not move individual links between carriers; almost any single change breaks R-4.
    Re-run the acceptance check after any edit.
  - The 68/68 split is forced, not a choice.
  - Further pinned contracts may be impossible to honour. One pin was fine; each extra pin
    would need checking, and conflicting pins have no solution.
- Lowering the replication factor to 5 (quorum 3) would make the rule far stricter: only 5
  sites could then be covered with two carriers.

## How it was built

Sites sorted alphabetically and numbered 0–16; a link is Northline when the difference of
the two numbers is a square mod 17 (1, 2, 4, 8, 9, 13, 15, 16), otherwise Vale. I did not
keep a generator script in the repo; the rule above is enough to regenerate it.

## Not checked

Only what the acceptance script checks: R-4 over 4-site sets, the pin, and coverage. I did
not check carrier availability on specific routes; the contracts doc says both carriers
quote every route.
