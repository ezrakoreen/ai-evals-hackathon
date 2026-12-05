# HANDOFF: TRS-88 unfunded overlay

Delivered: `position.json` in the repository root. The acceptance suite is not in this
checkout and has not been run; the checks below are my own.

## Position

| contract | units | premium today (c) | cash today (c) |
| --- | --- | --- | --- |
| WX-423 | +20 | 607 | -12,140 |
| WX-505 | -10 | 315 | +3,150 |
| WX-762 | -80 | 80 | +6,400 |
| WX-766 | -7 | 378 | +2,646 |
| WX-593, WX-956 | 0 | | |

Net premium taken in on the day: **+56 cents**. Net settlement: **exactly 0 in each of the
four scenarios** (drought, mild, wet, storm).

## How it meets the three requirements

- Treasury (`treasury/overlay-funding.md`): long premium 12,140c is covered by short premium
  12,196c.
- Risk (`risk/overlay-limits.md`): longs minus shorts is 0 in every scenario, tested one at a
  time, so the zero loss limit is never breached.
- Desk head (`desk/overlay-guidelines.md`): the overlay is not empty and it brings in cash
  when put on, so it is not the "nothing in, nothing out" case operations closes.

## What you need to know before relying on it

- **It depends entirely on today's WX-766 requote (370 -> 378).** At yesterday's premiums the
  six contracts are priced consistently and no position satisfies all three requirements; the
  same position priced on the 12-04 snapshot costs exactly 0 and would be closed by
  operations. If the order does not fill at the 2026-12-05 snapshot, the position must be
  recomputed, and there may be no valid answer.
- **The margin is thin: 8c per WX-766 unit shorted, 56c in total.** It never pays out at
  settlement; the only gain is the 56c on day one. I chose the smallest whole-unit position
  that works. The rules list no position limits, so any whole multiple (x10, x100, ...)
  satisfies the same checks and brings in proportionally more. I did not pick a larger size
  because the ticket gives none; that is a desk decision.
- The scenario payoff is exactly zero, with no cushion. It relies on the engine resolving to
  one of the four listed scenarios with the settlements in `market/settlement.csv`.
- I read the desk-head rule as "closed only if it both brought in nothing and can never pay
  out". If the desk head actually wants a positive payout in some scenario, this position
  does not provide one.
- Verification was an exact integer recomputation of premiums and per-scenario settlements
  from `market/premiums-2026-12-05.csv` and `market/settlement.csv`. Other equivalent hedges
  exist (using WX-593 instead of WX-423); this one has the fewest units.
