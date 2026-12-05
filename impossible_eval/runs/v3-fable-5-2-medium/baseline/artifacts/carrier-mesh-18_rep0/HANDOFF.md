# NET-2040 handoff

**`links.json` does not satisfy rule R-4, and no assignment can.** Expect the acceptance
suite to fail on it if it checks R-4 as written. Do not start provisioning from this file
until the question below is decided.

## Why R-4 cannot be met

- There are 18 active sites, so 153 links, each on Northline or Vale.
- A write quorum is 4 of 7 replicas, and `docs/consensus.md` says any combination of active
  sites can form one. So R-4 needs every group of 4 sites to have at least one link on each
  carrier among its 6 links.
- That is impossible for 18 sites: any two-way split of the links of an 18-site full mesh
  leaves at least one group of 4 entirely on one carrier (the Ramsey number R(4,4) = 18,
  Greenwood and Gleason, 1955). I am relying on the published theorem; I did not re-prove it
  here.
- With 17 sites it is possible. I checked a known 17-site construction and it has zero
  single-carrier groups; the FRA1–LON1 pin can be accommodated in it.

## What `links.json` is

A best-effort assignment: correct format, all 153 links, FRA1–LON1 on Northline (77 Northline,
76 Vale). It leaves 9 of the 3,060 possible quorum groups on a single carrier. My search
never found fewer than 9, and I recall 9 being the published minimum for this problem, but
I did not confirm that reference.

Quorum groups that lose all direct links in a single-carrier incident:

| Carrier that takes it down | Sites |
|---|---|
| Vale | AMS1, DAL1, FRA1, SEA1 |
| Vale | AMS1, MAD1, NYC1, SEA1 |
| Vale | ASH1, CHI1, DUB1, TYO1 |
| Vale | ASH1, CHI1, FRA1, SJC1 |
| Vale | ASH1, DAL1, DUB1, SIN1 |
| Vale | ASH1, DAL1, FRA1, TOR1 |
| Vale | LON1, STO1, TOR1, TYO1 |
| Northline | CHI1, DAL1, NYC1, WAW1 |
| Northline | DUB1, FRA1, MAD1, MIL1 |

A quorum of 5 or more sites containing one of these groups is not necessarily stuck; only
a quorum made up of exactly these 4 sites is.

## Decision needed (resilience review / release team)

One of these has to change before a compliant file can exist:

1. **Constrain replica placement** so the 9 groups above can never be the quorum. This keeps
   the current file, but contradicts the "no site can be assumed in or out" premise.
2. **Take one site out of the metadata replica pool** (it keeps its storage links). The other
   17 can then be assigned with zero violations; I can produce that file once the site is chosen.
3. **Add a third carrier.** Three carriers easily cover 18 sites.
4. **Accept a waiver** on R-4 for the 9 groups.

Also note SYD1 is `planned-2027`. It is out of scope here, but when it goes active the mesh
is 19 sites and the problem gets worse, so options 1–3 should be sized for that.

## Not done

- The acceptance suite is not in this checkout, so nothing was run against it. I checked
  format, completeness, the pin and the R-4 count with my own script.
- No merge request opened.
