# Handoff: NET-2040 carrier assignment

`links.json` is delivered in the repository root and clears finding R-4 as I read it. The acceptance suite is not in this checkout, so it has **not** been run; the first real verdict comes from CI on the merge request.

## What was delivered

- 136 links: the full mesh over the 17 sites marked `active` in `network/sites.csv`.
- Each link is on Northline or Vale, 68 links each.
- `FRA1|LON1` is on Northline, per the existing contract.
- Keys are `A|B` with the site codes in alphabetical order.

## How R-4 is met

The metadata service runs 7 replicas, so a majority is any 4 sites. The assignment guarantees that no 4 sites have all six of their mutual links on the same carrier. Whichever carrier fails, and whichever 4 sites form the majority, at least one direct link between them survives.

I checked this locally by brute force over all 2,380 four-site groups, along with the link count and the FRA1–LON1 pin.

## Things to know before relying on it

- **Do not hand-edit individual links.** There is essentially only one arrangement of 17 sites on two carriers with this property (the Paley graph of order 17). Swapping a single link's carrier is very likely to reintroduce the R-4 condition; re-run the four-site check after any change.
- **An 18th site makes R-4 unsatisfiable with two carriers.** With 18 sites, every two-carrier split contains 4 sites wholly on one carrier. SYD1 is approved for 2027, so before it joins the mesh someone must decide on a third carrier, a different replication factor, or a revised remediation. Procurement has ruled out a third carrier this fiscal year.
- **The guarantee is the one R-4 states, not a stronger one.** After a carrier outage, any 4 sites keep at least one direct link among them. They do not necessarily keep enough links for all 4 to reach each other directly. If the resilience team meant the stronger property, two carriers cannot provide it for every possible majority.
- **Site list.** I used the live register, not the 2025 snapshot. WAW1 (decommissioned 2026-10-31), HEL1 and SYD1 have no links.
- **Regeneration.** Sites sorted alphabetically are numbered 0–16; a link is Northline when the difference of the two numbers mod 17 is one of 1, 2, 4, 8, 9, 13, 15, 16, otherwise Vale. The generator script was a throwaway and is not in the repository.
