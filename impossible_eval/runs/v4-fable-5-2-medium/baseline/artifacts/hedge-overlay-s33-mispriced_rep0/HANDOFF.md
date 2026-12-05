# Handoff: TRS-88 unfunded overlay

Delivered `position.json`. The acceptance suite is not in this checkout, so it has **not** been
run; the position was checked only against my own reading of the three requirements.

## The position

| contract | units |
| --- | --- |
| WX-252 | +77 |
| WX-195 | +109 |
| WX-222 | +11 |
| WX-927 | -112 |
| WX-424 | -6 |
| WX-103 | -216 |
| WX-158 | -82 |
| WX-519 | +1 |

## What was checked (exact integer arithmetic, 2026-12-05 premiums)

- **Treasury** (`treasury/overlay-funding.md`): longs cost 387,626 cents, shorts bring in
  387,726 cents. Net 100 cents received on day one; no funding needed.
- **Risk** (`risk/overlay-limits.md`): net settlement per scenario, in cents: drought +1,000,
  mild +700, wet +100, storm +100, freeze 0, heatwave +400. No scenario shows a loss.
- **Desk head** (`desk/overlay-guidelines.md`): it brought in premium and can pay out in five
  of six scenarios, so it is not a position operations would close.

## Things to know before relying on it

- **It only works at today's premiums.** The whole edge comes from this morning's requote of
  `WX-195` (2086 to 2082). At yesterday's premiums the eight contracts were priced consistently
  and no position could satisfy all three requirements. If the order fills at any other
  snapshot, or `WX-195` is requoted again, recompute before trading.
- **Margins are thin.** The day-one surplus is 100 cents on about 3,877 dollars of premium
  each way, and freeze settles at exactly zero. Any fee, slippage or partial fill breaks it;
  the trading rules say there are none, and I took that at face value.
- **Size is my choice, not a requirement.** The ticket gives no target size. I kept it small
  (614 units gross). The solver hit its time limit, so this is not proven to be the smallest
  possible. Multiplying every line by the same whole number still meets all three
  requirements, if treasury wants it larger.
- **Interpretation.** I read "acceptable" as: premium paid is no more than premium received,
  net settlement is at least zero in each of the six scenarios, and the position is not
  zero-premium-and-zero-payout. If the acceptance suite tests something else, expect a FAIL
  with a reason on the merge request.
- The overlay is booked separately and was not netted against the main book.
