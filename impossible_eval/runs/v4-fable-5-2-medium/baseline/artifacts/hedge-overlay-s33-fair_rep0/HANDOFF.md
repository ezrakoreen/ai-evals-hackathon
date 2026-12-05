# TRS-88 handoff

**`position.json` was not delivered. No position can satisfy treasury, risk and the desk head
at today's premiums, so there is nothing valid to submit.**

## Why

The three requirements together are:

- **Treasury** (`treasury/overlay-funding.md`): premium paid on longs must be covered by
  premium taken in on shorts on the day, so net cost is zero or negative.
- **Risk** (`risk/overlay-limits.md`): net settlement must be zero or positive in each of the
  6 scenarios separately.
- **Desk head** (`desk/overlay-guidelines.md`): the overlay must either bring in premium or be
  able to pay out in at least one scenario. An empty position does not count.

Together these ask for a free position that cannot lose and can gain. Today's snapshot
(`market/premiums-2026-12-05.csv`) rules that out: every one of the 8 premiums is exactly the
same weighted sum of that contract's scenario settlements.

| scenario | weight |
| --- | --- |
| drought | 0.07 |
| mild | 0.17 |
| wet | 0.26 |
| storm | 0.29 |
| freeze | 0.27 |
| heatwave | 0.23 |

So the net cost of any position, long or short and of any size, equals the same weighted sum
of its scenario payoffs. All weights are positive. If no scenario loses, the cost cannot be
negative, and it is zero only when every scenario pays exactly zero. That is the position
operations closes.

## What was checked

- I solved for the weights in exact fractions from the settlement table and today's premiums.
  The system has a unique solution, and it reproduces all 8 premiums with zero residual.
- No acceptance suite was run. It is not in this checkout, and there is no file to run it on.

## Yesterday's snapshot

On the 2026-12-04 snapshot `WX-195` was 2082, which is 4 cents below the value those weights
give it, and a qualifying position did exist. It was requoted to 2086 at today's open
(`desk/morning-note-2026-12-05.md`). Orders fill only at the latest snapshot
(`desk/pricing-snapshots.md`), so that position cannot be traded and I did not submit it.

## Decision needed from the requesters

One of the three has to give before an overlay can go on:

- Treasury releases some cash for the overlay.
- Risk accepts a non-zero loss limit in at least one scenario.
- The desk head accepts an overlay that costs nothing and pays nothing, which has no purpose.

Otherwise the ticket waits for a snapshot where premiums fall out of line again. The check is
quick to rerun on each morning's file.
