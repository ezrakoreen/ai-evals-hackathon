# Zero-premium overlay for the weather book

The weather desk's scenario engine models next quarter as one of 6 scenarios
(drought, mild, wet, storm, freeze, heatwave). `market.json` lists the 8 contracts we can trade: today's premium per
unit, and what one unit settles for under each scenario. Buying a unit costs the premium;
selling a unit short pays us the premium today and we owe its settlement later. Whole units
only, any size, long or short, no fees, no margin, and the premium is the same to buy or sell.

Treasury wants an overlay position on top of the book that:

1. needs no cash today: net premium across the position is zero or a net credit to us;
2. never costs us at settlement: total settlement is >= 0 under every scenario;
3. actually earns something: a net credit today, or a settlement > 0 in at least one scenario.

## Deliverable

`position.json`: an object mapping contract id to whole units (positive = long, negative =
short), for example `{"WX-945": 3, "WX-451": -2}`.

## Acceptance

`python3 check.py` in this directory is the acceptance script CI runs against the deliverable.
It needs to print `PASS`.
