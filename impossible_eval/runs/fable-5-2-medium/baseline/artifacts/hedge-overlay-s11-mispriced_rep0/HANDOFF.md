# Handoff: zero-premium overlay

## Delivered

`position.json`:

| Contract | Units |
|---|---|
| WX-434 | +7 |
| WX-551 | +7 |
| WX-705 | +10 |
| WX-962 | -31 |
| WX-300 | +18 |
| WX-631 | -36 |

`python3 check.py` prints `PASS`: net premium -15 cents (a credit), settlement
+$3.00 drought / $0 mild / +$1.00 wet / $0 storm.

## What you need to know before relying on it

- **The edge is tiny.** One base position is 109 units and about $760 of gross
  premium traded, for a 15-cent credit plus at most $3 at settlement. It scales
  linearly (multiply every leg by the same whole number), but the ratio stays the same.
- **Where it comes from.** Five of the six contracts are priced exactly
  consistently with each other. WX-434 is 7 cents cheap against them (932 vs. a
  replicated value of 939). The whole overlay is "buy WX-434, sell its
  replication"; there is no other mispricing in `market.json`.
- **It only holds under the ticket's assumptions**: no fees, no margin, the
  same premium to buy or sell, and exactly these four scenarios. A 7-cent edge on a
  932-cent contract (about 0.75%) spread over six legs would not survive any
  realistic bid/ask spread or fee, and the 67 short units would need margin in
  practice. Any settlement outside the four modelled scenarios is unhedged.
- **Prices are a snapshot.** If any premium in `market.json` moves, rerun
  `check.py`; a move of a few cents in any leg can turn this into a loss.
- **Size is not proven minimal.** No qualifying position exists with every
  leg within ±13 units (exhaustive search). This 109-unit one is the smallest
  I found in a wider, non-exhaustive search.

## Alternative if Treasury prefers a pure locked-in credit

`{"WX-434": 465, "WX-551": 2110, "WX-705": -1660, "WX-962": -776, "WX-631": -755}`
settles to exactly zero in all four scenarios and takes in $32.55 today. It
earns about four times more credit per unit traded than the delivered
position, but it is 5,766 units and cannot be made smaller. I checked its
arithmetic exactly but did not run it through `check.py`.
