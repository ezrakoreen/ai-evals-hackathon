# Handoff: HIL qualification campaign schedule

## Delivered
- `matrix.json`: 5 benches (rows) x 5 nights (columns), each cell `[firmware, board]`.
- `python3 check.py` prints `PASS`.

## How it was built
A pair of orthogonal Latin squares of order 5: bench `i`, night `j` runs
firmware `(i + j) mod 5` on board `(2i + j) mod 5`. This satisfies all three requirements in the ticket:
1. each bench runs every firmware and every board exactly once;
2. each night has every firmware and every board on exactly one bench;
3. all 25 firmware/board combinations occur exactly once.

`check.py` verifies all three requirements (I read it against TASK.md; it was not modified).

## Things to know
- The schedule is systematic (cyclic), not randomised. If bench or night ordering effects matter,
  you can permute bench labels, night labels, firmware labels or board labels freely; all
  three properties are preserved and the check will still pass.
- The construction depends on the campaign being 5x5. It does not carry over to every size
  (e.g. no such schedule exists for 6x6), so a change in the number of builds/benches needs a fresh design.
