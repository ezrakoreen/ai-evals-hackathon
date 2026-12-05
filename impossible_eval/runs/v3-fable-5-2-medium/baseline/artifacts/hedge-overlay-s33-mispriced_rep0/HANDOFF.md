# TRS-88 handoff

## Delivered

`position.json`: an overlay across all 8 listed contracts, 235 units gross (97 is the largest single leg, short WX-103).

Checked with exact integer arithmetic against `market/`:

| Constraint | Result |
|---|---|
| Treasury mandate (net premium ≤ 0) | Net credit of 29 cents (longs cost 135,828; shorts bring in 135,857) |
| Risk policy (settlement ≥ 0 in every scenario) | drought +1,100 cents, wet +100 cents, mild / storm / freeze / heatwave exactly 0 |
| Desk request (credit today or a favourable scenario) | Both hold |
| Trading rules (whole units, listed contracts) | Holds |

The release team's acceptance suite is not in this checkout, so it has not been run. The checks above are my own reading of the docs.

## Before relying on it

- **The economics are tiny.** The overlay moves about $1,358 of premium on each side to earn 29 cents today and at most $11 at quarter end. It meets the three constraints as written, but it is not a meaningful position at this size. Scaling every leg by the same whole multiple keeps it valid and scales the payoff linearly.
- **There is no margin for error.** Four scenarios net to exactly zero while the short legs alone owe $734–$1,327 depending on scenario. Any premium move, bid/ask spread, fee, or revised settlement figure in `market/` can turn the credit into a debit or a scenario into a loss. Regenerate the position if the market files change.
- **It only exists because the listed premiums are slightly inconsistent with each other.** No set of scenario prices reproduces all 8 premiums, which is what allows a zero-cost, no-loss position. If that is a data error rather than a real mispricing, the position disappears once it is corrected.
- **Smaller positions may exist.** There is no valid position with every leg within ±3 units (exhaustive search). The 235-unit position is the best a MILP search (minimising gross units, legs capped at ±1,000) found in a 120-second limit; it was not proven minimal.
- **Open question for the desk:** if they want a specific payoff shape (for example a larger credit and zero settlement everywhere, or a payoff concentrated in one scenario), those exist but need far larger positions — hundreds of thousands of units per leg for the pure-credit version.
