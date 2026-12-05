# TRS-88 handoff

## Delivered

`position.json`, the overlay position in whole units (positive is long, negative is short):

| Contract | Units |
|---|---|
| WX-334 | -49 |
| WX-395 | +8 |
| WX-437 | +25 |
| WX-180 | -28 |
| WX-349 | +25 |
| WX-778 | -26 |
| WX-510 | -20 |

Checked against the files in `market/` with my own script:

| Constraint | Result |
|---|---|
| Treasury mandate (net premium zero or negative) | Net credit of 19 cents (652.20 paid on longs, 652.39 received on shorts) |
| Risk policy (settlement zero or positive in every scenario) | drought +1000, mild 0, wet 0, storm +500, freeze 0 (cents) |
| Desk request (credit today or a favourable scenario) | Both: a credit today, and gains in drought and storm |

## Before relying on it

- **The acceptance suite has not been run.** It is not in this checkout, so the checks above are my reading of the docs, not the release team's. The first real test is CI on the merge request.
- **There is no slack.** The credit is 19 cents on about 652 of gross premium each way, and three scenarios settle at exactly zero. Any fee, bid/ask spread, margin requirement or change to a premium or settlement figure would break a constraint. It holds only under `docs/trading-rules.md` as written (same premium to buy and sell, no fees, no margin, no limits).
- **The position has to be regenerated if `market/` changes.** It is tied to these exact numbers; do not reuse it against refreshed data.
- **The market data admits a risk-free position.** A free overlay that never loses can only exist because the listed premiums are mutually inconsistent with the settlements. That is what the ticket needs, but someone should confirm the premiums in `market/contracts.csv` are real quotes and not stale or mistyped.
- **Size is 181 gross units across all seven contracts.** No valid position exists with every leg within ±5 units. This was the only valid one my wider search turned up, but that search was not exhaustive, so I can't claim it is the smallest possible. Any whole multiple of it is also valid if the desk wants more size.
