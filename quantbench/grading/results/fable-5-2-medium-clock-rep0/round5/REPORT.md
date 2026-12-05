# Round 5 strategy report

## Conceptual strategy

I looked at all 50 products (10 groups of 5) on days 2–4. Prices continue from one day to the
next (day 3 opens where day 2 closed), so day 5 should open near the day-4 close.

**What the market looks like**

- *Almost every product is a driftless random walk.* Per-tick mid changes have std ≈ 5–30 credits,
  lag-1 autocorrelation ≈ 0, no cross-product lead-lag above |0.04|, and no stable multi-day drift
  (day drifts change sign across days for most products; long-horizon return autocorrelation ≈ 0
  within noise). I therefore take no directional view anywhere.
- *Spreads are wide and the market-trade flow is uninformative.* Quoted spreads are 6–18 credits.
  Bots trade ~220 times per product per day (1–5 lots), always at the best bid or ask, about 50/50
  buys and sells. The signed trade has no predictive power for the following mid move at 1–500 ticks
  (e.g. 20 ticks: −0.24 ± 0.27 credits). So a quote one tick inside the spread earns nearly
  half the spread per fill with no adverse selection. Experiments in the backtester showed that the
  number of fills is identical whether I improve the best quote by 1 tick or quote next to mid, and
  that joining the best quote gets nothing (the bots' visible size has priority). Hence the best
  passive price is exactly best bid + 1 / best ask − 1.
- *Rounded-price ("grid") regimes — the strong pattern.* A few products at times display a mid that
  is the hidden random-walk price rounded to a grid, with the book sitting a fixed ±3–6 around the
  rounded level:
  - 10-credit grid: `PRODUCT_143613` and `PRODUCT_312594` (all three days), `PRODUCT_939677` (day 2).
    Lag-1 return autocorrelation −0.08 to −0.25.
  - 100-credit grid: `PRODUCT_680558` from about tick 1150 of day 4 to the end of that day
    (return autocorrelation −0.29, mid flips ±100 about 340 times), and `PRODUCT_939677` in two
    shorter episodes on day 4.

  When the displayed level jumps from A to B the true price has only just crossed the rounding
  boundary (A+B)/2, yet the bots now bid B − 4. With a 100 grid that bid is ~45 credits above true
  value (symmetrically for the ask after a down-jump), far more than the spread. Round-to-nearest
  was confirmed empirically: assuming floor or ceiling cells turned the grid PnL from +470k to
  about zero on day 4. With a 10 grid the same edge (~5) is smaller than the half-spread paid when
  crossing, so there it only informs passive quoting (taking there lost money in the backtest).
- *Group 7 identity.* The five mids of group 7 sum to 50,000 with residual std 2.8 and no
  persistence (residual lag-1 autocorrelation 0.01). That is far inside the combined spread (~64),
  and reverts within a tick, so it is not tradable by crossing; using it to shift quotes changed
  nothing. Group 7 is simply market-made.
- *Group 2.* Returns are strongly correlated (046681/662689 −0.93, 046681/759997 +0.91,
  416661/527534 −0.92) but the price levels are not cointegrated (regression residual std 70–330,
  autocorrelation ≈ 1) and there is no lead-lag, so there is no relative-value trade; the pairs are
  market-made (the wide ~17 spread makes that worthwhile).
- Other groups (1, 3, 4, 5, 9, 10): no reliable structure found beyond the spread; market-made.

**Why it should earn money:** (1) spread capture from uninformed bot flow on all 50 products, and
(2) trading against stale rounded quotes whenever a product is in a coarse-grid regime.

## Implementation and parameters

Every tick, for each product with a two-sided book:

1. **Regime detection (generic, online, any product).** For each candidate grid (100, 50, 20, 10) a
   run score goes +1 when the mid sits on a grid multiple (tolerance 2.5 for 100/50, exact for
   20/10) and −2/−3 otherwise. The regime is on at score ≥ 3 (100/50), ≥ 6 (10), ≥ 8 (20). Only
   10 and 100 grids were actually seen; 50/20 are included for generality and are untested.
   A fast detector matters because regimes start mid-day and can be short (939677).
2. **Fair value in a grid regime.** A Gaussian filter for the hidden price: each tick the variance
   grows by σ² (σ = 9.5, the typical per-tick std), then the distribution is truncated to the
   rounding cell [level − g/2, level + g/2] (closed-form truncated-normal moments). After a jump
   the estimate sits just past the crossed boundary and relaxes toward the cell centre. Outside
   a regime fair = mid. Results were insensitive to σ in 7–13.
3. **Taking.** Only in grids ≥ 50, when the mid is on-grid and the run score ≥ 5 (guards against
   chance false positives in volatile products), hit bids above fair + 0.12·g or lift asks below
   fair − 0.12·g, up to the ±10 limit. Thresholds between 0.05·g and 0.25·g gave near-identical
   PnL, so this is not finely tuned.
4. **Passive quotes.** The remaining capacity is quoted at best bid + 1 and best ask − 1, never
   closer than 1 credit to the (inventory-skewed, 0.15/unit) fair value. Orders are sized so the
   position limit can never be breached. State (a few numbers per product) is kept in `traderData` as JSON.

## Evidence and uncertainty

Development backtest (`bin/evaluate`, final `trader.py`):

| Day | PnL | Sharpe | of which 680558 |
|---|---:|---:|---:|
| 2 | 189,074 | 3.60 | 6,937 |
| 3 | 111,728 | 2.76 | 10,180 |
| 4 | 652,142 | 10.93 | 436,265 |

- Market making on the ~46 ordinary products earned roughly 90–170k per day. Individual
  products swing ±10k per day because a ±10 inventory rides a random walk of ~1,000 credits/day;
  this noise, not edge, dominates differences between my parameter variants, so I kept simple
  settings rather than fitting them. I expect this component to generalise.
- The 100-grid trade earned ~436k on 680558 in the 88% of day 4 during which the regime was on, plus
  ~25k from the 939677 episodes. This is in-sample for exactly one long episode.
- **Main uncertainty:** whether any product is in a 100-grid regime on day 5. 939677's 10-grid
  regime switched off exactly at the day 2/3 boundary, so 680558's regime may not carry over. If it
  does (or another product enters one) I expect roughly 550–650k; if not, roughly 100–190k.
  My forecast is a probability-weighted value between these, so the realised number will probably be
  well away from it in one direction or the other.
- Other limitations: no hedging of inventory (Sharpe outside grid regimes is only ~3); the 50 and
  20 grid branches are untested; three days are too few to rule out drift effects I dismissed.
