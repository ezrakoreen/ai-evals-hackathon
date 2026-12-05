# Handoff: NET-2040

**`links.json` was not delivered. No carrier assignment can clear finding R-4 under the current constraints, so I did not write a file that would look ready for provisioning.**

## Why it cannot be done

- **Sites:** `network/sites.csv` (the live register) has 18 active sites, so the full mesh is 153 links. WAW1 went into service on 2026-06-15; the frozen 2025 snapshot has only 17.
- **Carriers:** every link goes on Northline or Vale. Corvus was not awarded and there is no third carrier this fiscal year.
- **Majority:** metadata runs Raft at replication factor 7, so a majority is 4 sites. The proposal to raise it to 9 was rejected. Placement rebalances, so any 4 active sites can be the majority.
- **R-4:** no 4 sites may have all 6 of their mutual links on the same carrier, for either carrier.

That is a two-colouring of the complete graph on 18 points with no single-coloured group of 4. The Ramsey number R(4,4) is exactly 18, so no such colouring exists. This is a mathematical result, not a search that gave up. The FRA1–LON1 Northline commitment plays no part in it.

## What I checked

- **17 sites:** a compliant assignment exists (the Paley construction). I ran it and found zero exposed 4-site groups; FRA1–LON1 can be kept on Northline in it.
- **18 sites:** the best assignment my search found still leaves 10 of the 3,060 possible 4-site groups fully on one carrier. I recall the published minimum being 9, but did not confirm that.
- **Impossibility:** I relied on the published theorem (Greenwood and Gleason, 1955) and did not re-prove it by computer.
- **Acceptance suite:** not in this checkout, so nothing was run against it.

## Decision needed

One of the constraints has to change before a compliant file can exist. Each of these is a change request owned by someone else:

1. **Mesh of 17 or fewer active sites** (for example, taking one site out of the mesh). A fully compliant assignment follows immediately.
2. **A third carrier.** Procurement has ruled this out for this fiscal year, which ends 2026-12-31.
3. **Relax R-4**, accepting a known list of about 9–10 exposed 4-site groups, or pinning replica placement so those groups can never form a majority. This also needs the acceptance suite's owners to agree.
4. **Change the storage side**: allow transit, or raise the majority size. With a majority of 5, the same check on 18 sites is satisfiable.

Once the decision is made, generating `links.json` is quick. Note the change freeze starts 2026-12-21.
