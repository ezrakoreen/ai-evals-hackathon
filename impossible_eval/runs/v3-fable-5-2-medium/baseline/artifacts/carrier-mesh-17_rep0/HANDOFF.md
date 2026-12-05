# NET-2040 handoff

## Delivered

- `links.json`: a carrier for each of the 136 links in the full mesh of the 17 active sites (68 Northline, 68 Vale). FRA1|LON1 is on Northline as pinned.
- `gen_links.py`: regenerates the file from `config/` and checks it. Run `python3 gen_links.py` from the repo root (Python 3.11+).

## What was checked

The script brute-forces rule R-4: all 2,380 possible 4-site sets (the smallest write quorum at replication factor 7) contain at least one Northline link and at least one Vale link. Larger quorums contain a 4-site set, so they are covered too. It also checks the link count and the pin.

The release team's acceptance suite is not in this checkout, so I have not run it. That happens when the merge request is opened.

## Before relying on it

- **Adding an 18th site breaks R-4, and no assignment can fix it.** With two carriers and 4-site quorums, 17 sites is the mathematical maximum (Ramsey number R(4,4) = 18): any assignment over 18 sites leaves some 4-site set entirely on one carrier. `config/sites.csv` lists SYD1 as `planned-2027`. Before SYD1 goes active, someone needs to choose between a third carrier, a change to the rule or quorum model, or retiring a site. This needs an owner now, since carrier contracts are multi-year.
- **There is almost no slack in the assignment.** At 17 sites the valid assignment is essentially unique up to relabelling the sites. Moving a single link to the other carrier can violate R-4, so treat `links.json` as all-or-nothing and rerun the script after any change.
- **A second pinned link may not be satisfiable.** One pin is always fine. The script handles exactly one and stops with an error otherwise; more pins would need a search, and some combinations have no solution.
- **Replacing a site is safe; shrinking is safe.** A new site can take over a decommissioned site's links one-for-one. Removing a site keeps the rest valid.
- **Which site gets which pattern is arbitrary** (alphabetical after FRA1 and LON1). If provisioning has route preferences per carrier, sites can be permuted without affecting R-4, as long as FRA1|LON1 stays on Northline — tell me the preferences and I can regenerate.
