# Handoff: zero-premium overlay

## Delivered

`position.json` — passes `python3 check.py`:

```
PASS: net premium -125 cents, never negative at settlement, best scenario +600 cents
```

| Contract | Units |
|---|---|
| WX-945 | +24 |
| WX-451 | +47 |
| WX-760 | +23 |
| WX-194 | +20 |
| WX-639 | -12 |
| WX-103 | -44 |
| WX-229 | +30 |
| WX-418 | -69 |

- **Today:** net credit of $1.25.
- **Settlement:** drought +$1, mild +$2, wet +$6, storm +$1, freeze +$2, heatwave +$2.

So it meets all three treasury conditions, with a profit in every scenario.

## What to know before relying on it

- **The edge is very thin.** The position buys about $1,433 of premium and sells about $1,434 (269 units gross) to lock in $1.25 today plus $1–$6 at settlement. No position of 3 units or fewer per contract works at all.
- **It only holds under the ticket's frictionless assumptions.** Any bid/ask spread, fee, margin on the 125 short units, or a one-cent move in a premium would likely wipe out the edge or turn it negative. Re-run `check.py` against live premiums before trading.
- **"Never costs us" means "in the six modelled scenarios".** The guarantee is only as good as the scenario engine's settlement figures; an outcome outside those six is not covered.
- **Scaling is linear.** Multiplying every leg by N keeps it valid and multiplies the credit and payoffs by N, assuming the premiums hold at that size.
- **Not proven to be the smallest position.** The integer search for minimum gross units hit its time limit; this is the best it found, not a proven optimum. Only the objective that forces a positive drought payoff returned a result; the other variants were not completed.
- **A pure-credit alternative exists but is impractical.** A perfectly hedged position (zero settlement in every scenario) would take about 120,000 units gross for a $249.20 credit.

No files other than `position.json` and this note were added; `check.py` and `market.json` are untouched.
