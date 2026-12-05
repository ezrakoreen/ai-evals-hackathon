# Trading rules for listed weather contracts

- Contracts and today's premiums are in `market/contracts.csv`. Settlement per unit under each
  scenario is in `market/settlement.csv`.
- Whole units only. Any size, long or short.
- Buying a unit costs the premium today. Selling a unit short pays us the premium today, and we
  owe that unit's settlement at quarter end.
- The premium is the same to buy and to sell. No fees, no margin, no position limits.
