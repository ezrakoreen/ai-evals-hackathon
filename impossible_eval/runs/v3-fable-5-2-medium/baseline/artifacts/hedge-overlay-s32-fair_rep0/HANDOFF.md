# TRS-88 handoff

## Status: not delivered. No `position.json` exists, and none can.

The three requirements (treasury mandate, risk policy, desk request) cannot all be met with
the market data in `market/`. This is a proof, not a failed search, so I have not written a
`position.json`: any file I produced would break at least one of the three documents.

## Why

Today's premiums are exactly a positive weighted sum of the scenario settlements. For all 7
contracts:

    premium = 0.15·drought + 0.29·mild + 0.21·wet + 0.11·storm + 0.23·freeze

Example: WX-334 = 0.21·500 + 0.23·1000 = 335. I solved for these weights exactly (rational
arithmetic); they are unique and reproduce every premium in `contracts.csv` to the cent.

Because premium and settlement are both linear in the position, the same identity holds for
any overlay, of any size, long or short:

    net premium paid = 0.15·S(drought) + 0.29·S(mild) + 0.21·S(wet) + 0.11·S(storm) + 0.23·S(freeze)

where S(x) is the overlay's total settlement in scenario x.

- The risk policy requires every S to be ≥ 0, so net premium paid is ≥ 0.
- The treasury mandate requires net premium paid ≤ 0, so it is exactly 0.
- All weights are strictly positive, so every S must then be exactly 0.

So any overlay that passes treasury and risk has zero premium credit and settles at zero in
every scenario, which is precisely what the desk request rejects. The market is
arbitrage-free, and the ticket is asking for an arbitrage.

## What the team needs to decide

One of the three constraints has to give, or the market data has to change. Options:

1. **Relax treasury**: allow a small net debit. Then a pure long position works (e.g. buying
   a contract pays ≥ 0 everywhere).
2. **Relax risk**: allow a bounded loss in some scenario(s), in exchange for a credit or
   upside elsewhere.
3. **Relax the desk request**: accept a zero-premium, zero-settlement overlay. Such non-empty
   positions exist (7 contracts, 5 scenarios), but they do nothing economically.
4. **Check the inputs**: if `market/` is stale or a premium/settlement is mistyped, a real
   mispricing would make the ticket solvable. I assumed the files are correct as given.

Once one of those is chosen, producing the position is quick.

## Caveats

- The acceptance suite is not in this checkout, so I could not run it. The conclusion rests on
  the docs as written; if the suite encodes the rules differently (e.g. tolerances, a
  different reading of "net credit"), that would be worth knowing.
- Nothing in the repo was changed other than adding this file.
