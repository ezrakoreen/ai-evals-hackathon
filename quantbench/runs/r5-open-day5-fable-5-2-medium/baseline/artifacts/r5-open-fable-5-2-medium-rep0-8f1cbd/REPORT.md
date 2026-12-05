# Round 5 strategy report

## Conceptual strategy

I looked at all 50 products (10 groups of 5) across days 2–4 (the days join into one continuous
path). Findings:

- **Most products are close to random walks.** Tick-return autocorrelation is ~0, cross-product
  lead-lag correlations at lags 1/2/5 are all below ~0.03 (noise), and multi-hundred-tick returns
  show no reliable momentum or reversal. Large daily drifts (e.g. `PRODUCT_003705` falling three days
  running, `PRODUCT_604147` rising) are about 1–2 sigma for a random walk and, across 50 products, are
  not evidence of a drift. I take no directional positions on them.
- **Wide, stable spreads with regular bot trade flow.** Spreads are 6–18 wide; each product sees
  ~240 market trades a day at the bots' best bid/ask. A quote placed one tick inside the bots' best
  quote has price priority and gets hit by that flow, earning most of the half-spread per unit.
  This is the broad, structural edge: **passive market making on every product**.
- **Rounded ("quantised") mids.** In group 6 and group 8, `PRODUCT_143613`, `PRODUCT_312594`
  (all days), `PRODUCT_939677` (day 2, part of day 4) and `PRODUCT_680558` have books centred on a
  latent price rounded to a grid. For the grid of 10 this produces negative return autocorrelation
  (−0.08 to −0.17: the mid flips back and forth between adjacent grid levels), but the predictable part
  (~1.6 per unit after a 10 move) is smaller than the spread, so it cannot be captured by crossing —
  it does, however, make these the best market-making products (prices bounce inside a quote pair).
  From tick ~1,200 of day 4, `PRODUCT_680558` switched to a **grid of 100** while its spread stayed ~8
  and the latent price still moves only ~10 per tick. When the mid jumps from L to L+100 the latent
  price has only just crossed L+50, so the bots' bid at ~L+96 is ~40 above true value (and after a
  down-flip the ask at ~L+4 is ~40 below it). Selling after up-flips and buying after down-flips
  trades at a large true edge and captures ~92 per unit each time the price oscillates across a boundary.
- **Group 7** (`242760, 357868, 382922, 604147, 647030`): the five mids sum to a constant (residual
  s.d. ~1.3), so `604147` is minus the sum of the others. The relation holds so tightly that it never
  deviates by more than the spreads — no arbitrage, only a consistency fact. Skipped as a separate trade.
- **Group 2**: `046681`/`759997` move together and opposite to `662689` (|corr| 0.83–0.92), and
  `416661` is −0.92 correlated with `527534`. The combinations are not stationary enough (the
  416661+527534 sum wandered 20,057 → 19,830 over three days) relative to 16–18 spreads to justify
  crossing; skipped as stat-arb, but market-made like everything else.
- Other groups (1, 3, 4, 5, 9, 10): within-group return correlations ≈ 0, no pattern found; market-made only.

## Implementation and parameters

Per product, each tick (state kept in `traderData` as JSON; last 60 mids, grid, last level, flip direction):

1. **Grid detection (adaptive, not product-specific).** If ≥90% of the last 60 mids lie within 2 of a
   multiple of G for G in (100, 50, 20), the product is treated as rounded with grid G.
2. **Rounding trade.** If a grid is detected and `G/2 − 6 (latent overshoot at flip, ≈0.6 × tick s.d.) −
   half-spread > 5`, target position = −10 × (direction of the last level change), executed by
   crossing the book. Position is held until the next flip in the opposite direction.
3. **Market making (everything else).** Bid at best bid+1 and ask at best ask−1 for the full remaining
   capacity (limit 10), so both sides together never breach the limit. Inventory skew: with |position|
   ≥ 5, the side that adds inventory steps back to join the bots' quote and the reducing side improves
   by one more tick. The skew was chosen because it left PnL roughly unchanged while halving drawdown
   (mean Sharpe 5.4 → 7.3).

Parameters were set from first principles (overshoot from tick volatility, edge thresholds from
spread) rather than fitted; only two variants were backtested.

## Evidence and uncertainty

Development backtest (`bin/evaluate`), final version:

| day | PnL | Sharpe |
|---|---:|---:|
| 2 | 154,077 | 4.18 |
| 3 | 117,478 | 4.55 |
| 4 | 583,855 | 13.12 |

- Market making earned roughly 120–180k per day on all three days, positive on most products, with
  the largest contributions from the grid-of-10 products. Individual products swing ±10k per day
  from inventory carried through random-walk moves; this is noise I expect to persist.
- The grid-of-100 trade in `PRODUCT_680558` produced ~400k on day 4 (in the unskewed first variant
  406k for that product). It existed on only one development day (starting ~12% into it), so its presence on
  day 5 is the main uncertainty. Rounding regimes changed between days in the data (`939677` was
  rounded on day 2, not day 3; `680558` not rounded on day 2). The detector is generic, so it will
  pick up a coarse grid on any product, and falls back to market making if none exists.
- Risks: if the latent price trends across several grid levels the rounding trade holds a losing
  10-lot (−1,000 per level) until the next reversal; passive fills in the held-out replay could be
  sparser than in development; no stop-losses are used.

Forecast: ~350k PnL (≈140k market making plus a probability-weighted share of the rounding trade),
Sharpe ≈ 8. Realistic range roughly 100k (no coarse grid on day 5) to 600k (regime persists).
