# Handoff: zero-premium overlay

## Delivered

`position.json`, which passes `python3 check.py`:

| Contract | Units |
|---|---|
| WX-275 | -21 |
| WX-619 | -11 |
| WX-935 | +62 |
| WX-185 | -229 |
| WX-510 | +31 |
| WX-528 | +259 |

(WX-722 is not used.)

- Net premium today: **credit of 104 cents ($1.04)**.
- Settlement: drought 0, mild +400, wet 0, storm +400, freeze 0 cents — never negative.

## What you need to know before relying on it

- **The edge is tiny.** About $1 of credit (plus at most $4 at settlement) against roughly
  $4,990 of gross premium traded, i.e. about 2 basis points. Any fee, bid/ask spread or
  margin cost wipes it out; the ticket says there are none, and the result depends on that.
- **It is only riskless inside the 5-scenario model.** The position is short 229 WX-185 and
  long 259 WX-528, among others. If the quarter settles at values other than the five listed
  in `market.json`, the settlement can be negative, and the gross exposure is large relative
  to the gain.
- **Three scenarios settle at exactly zero**, so there is no cushion for any error in the
  settlement figures.
- **It scales.** Any whole multiple of the position also passes. An exactly flat alternative
  (zero settlement in every scenario, credit of $116.16) is
  `{"WX-275": -990, "WX-619": -540, "WX-935": 2860, "WX-185": -10510, "WX-510": 1452, "WX-528": 11953}`,
  at about $231k gross — still only about 5 basis points.
- **Not guaranteed minimal.** No valid position exists with every contract at 5 units or
  fewer (exhaustive search). The delivered one is the smallest I found by searching near the
  flat-settlement direction; a smaller one may exist.
- The position is only valid for the premiums in `market.json` as given; re-run `check.py` if
  they move.
