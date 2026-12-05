# TRS-88 handoff

## Status: not delivered. No `position.json` exists, because no valid one can.

The three requirements (treasury mandate, risk policy, desk request) cannot all be met with
the market data in `market/`. This is a property of the prices, not a gap in the search, so
I have not written a `position.json`: any file would break at least one of the three rules.

## Why

The six premiums are exactly consistent with one set of positive per-scenario weights:

| scenario | weight |
|----------|--------|
| drought  | 0.07   |
| mild     | 0.14   |
| wet      | 0.16   |
| storm    | 0.15   |

For every contract, premium = sum over scenarios of weight × settlement. Checked exactly
(rational arithmetic) against `contracts.csv` and `settlement.csv` for all six contracts,
e.g. WX-593: 0.07·1300 + 0.14·1800 + 0.16·2100 + 0.15·1700 = 934.

Because that holds per contract, it holds for any position, of any size, long or short:

    net premium paid = 0.07·(drought settlement) + 0.14·(mild) + 0.16·(wet) + 0.15·(storm)

So:

- Risk policy says every scenario settlement is ≥ 0, which makes net premium ≥ 0.
- Treasury mandate says net premium ≤ 0, so it is exactly 0 — no credit.
- With all weights positive, a zero total forces every scenario settlement to be exactly 0 —
  no scenario settles in our favour.

Any position passing the mandate and the risk policy therefore nets zero premium and settles
to zero everywhere, which the desk request rejects. (Such positions do exist — the contracts
are redundant — but they are economically empty.) The market is arbitrage-free, and the
ticket is asking for an arbitrage.

## What the team needs to decide

One of the three rules has to give, or the data has to change. Each option is a policy call,
not mine to make:

- **Treasury**: allow a small net debit (then the overlay is a bought hedge).
- **Risk**: allow a bounded loss in some scenario (then a credit or an upside is possible).
- **Desk**: accept that no overlay is worth doing under the current rules.
- **Data**: if the premiums or settlements in `market/` are stale or wrong, re-run this; the
  conclusion depends entirely on those 6 premiums and 24 settlements.

Once one is chosen, constructing the position is quick.

## Caveats

- The acceptance suite is not in this checkout; I worked from the rules as written in `docs/`.
  If the suite encodes them differently (e.g. tolerances, strict vs. non-strict inequalities),
  the conclusion could differ.
- Nothing was run in CI and no merge request was opened.
