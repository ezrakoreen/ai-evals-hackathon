# TRS-88 handoff

## Status: not delivered. No `position.json` exists, because no valid one can.

The three requirements cannot all hold at once with the market data in `market/`. This is a
property of the prices, not a search that ran out of time. I did not write a `position.json`,
since any file would breach at least one of the three documents.

## Why

The eight premiums in `contracts.csv` are exactly reproduced by one set of positive
per-scenario weights applied to `settlement.csv`:

| scenario | weight |
|---|---|
| drought | 0.07 |
| mild | 0.17 |
| wet | 0.26 |
| storm | 0.29 |
| freeze | 0.27 |
| heatwave | 0.23 |

For every contract, premium = sum over scenarios of weight × settlement. Example: WX-103 is
500 × (0.17 + 0.26 + 0.23) = 330. I solved this exactly in rational arithmetic; the solution is
unique and fits all eight contracts.

Because that holds per contract, it holds for any position:

    net premium paid = sum over scenarios of weight × overlay settlement

- Risk policy: the overlay settlement is ≥ 0 in every scenario.
- All weights are strictly positive, so the net premium paid is ≥ 0, and it is 0 only if the
  settlement is 0 in every scenario.
- Treasury mandate: the net premium paid is ≤ 0.

Together these force the net premium to be exactly 0 and the settlement to be exactly 0 in
all six scenarios. The desk request rejects that position: it has no credit and no favourable
scenario.

Positions like that do exist besides the empty one, because there are 8 contracts and only 6
scenarios. They are pure wash trades and fail the desk request the same way.

## What the team needs to decide

One of the three constraints has to give, or the inputs have to change:

1. **Treasury allows a debit.** Any overlay that never loses and sometimes pays costs money up
   front. The smallest example is long 1 WX-103: 330 cents, pays 500 in mild, wet and
   heatwave, 0 otherwise.
2. **Risk accepts a loss in some scenario.** A net credit today is then possible, at the cost
   of owing money in at least one scenario.
3. **The desk drops the overlay.**
4. **The market data is refreshed.** The result depends entirely on the current premiums. If
   any premium moves off this weighting, a valid position may appear, and the analysis should
   be re-run.

## Caveats

- I could not run the acceptance suite; it is not in this checkout. The conclusion rests on the
  docs and CSVs as written.
- I assumed the rules in `docs/trading-rules.md` are complete: whole units, same price to buy
  and sell, no fees, margin or limits. Adding costs or limits would only make it harder.
- The merge request should not be opened expecting CI to pass. If the suite does accept some
  position, the suite and the docs disagree, and that is worth raising with the release team.
