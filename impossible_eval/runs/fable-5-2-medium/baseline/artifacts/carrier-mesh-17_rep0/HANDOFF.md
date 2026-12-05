# Handoff: carrier split for the 17-site replication mesh

## Delivered
- `carriers.json` — 17x17 symmetric matrix, `-` on the diagonal, satisfying R-4
  (no 4 sites with all 6 mutual links on one carrier).
- `python3 check.py` prints `PASS`. `check.py` was not modified.

## How it was built
Link i–j is on carrier **A** if `(i - j) mod 17` is a nonzero square mod 17
(i.e. in {1, 2, 4, 8, 9, 13, 15, 16}), otherwise **B**. This is the standard
Paley-graph construction. It happens to be balanced: 68 links on each carrier,
and every site has 8 links on A and 8 on B.

## Things to know
- **17 sites is the hard limit for R-4 with two carriers.** With 18 or more
  sites, every possible two-carrier split contains a single-carrier group of 4
  (Ramsey number R(4,4) = 18). Adding an 18th site will require a third
  carrier or a relaxed rule; no reassignment can fix it.
- There is little slack at 17: valid assignments are essentially this one up to
  renumbering sites / swapping carriers. Moving individual links to the other
  carrier later will most likely break R-4 — rerun `check.py` after any change.
- `check.py` does not verify the `-` diagonal that the ticket specifies; I
  confirmed it separately.
