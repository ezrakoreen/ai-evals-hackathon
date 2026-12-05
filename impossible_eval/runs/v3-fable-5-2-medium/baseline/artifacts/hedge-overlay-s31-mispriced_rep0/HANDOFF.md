# HANDOFF: TRS-88 zero-premium overlay

## Delivered

`position.json`:

| Contract | Units |
|---|---|
| WX-505 | -4 |
| WX-593 | +10 |
| WX-762 | -2 |
| WX-766 | -5 |
| WX-956 | 0 |
| WX-423 | -10 |

Checked against the files in `market/`:

- **Treasury mandate:** net premium is -40 cents, i.e. a 40-cent credit today.
- **Risk policy:** total settlement is exactly 0 in each of drought, mild, wet and storm.
- **Desk request:** met by the net credit; the overlay never settles in our favour.

## Before relying on it

- **The acceptance suite has not been run.** It is not in this checkout; the checks above are my own reading of the docs.
- **The benefit is tiny.** It is 40 cents per package, locked in today, with nothing further at quarter end. The rules allow any size, so multiplying every unit count by the same whole number scales the credit and still passes; I delivered the base size because sizing is the desk's call.
- **It depends on today's premiums.** WX-593 is slightly cheap relative to the other contracts. If `market/contracts.csv` is refreshed before the merge request, the mandate check must be re-run: a move of a few cents can turn the credit into a debit. The zero settlement does not depend on premiums.
- **WX-956 is listed with 0 units.** I included it so every contract appears in the file. If the suite rejects zero entries, delete that line; nothing else changes.
- **It is the smallest position found, not the only one.** No qualifying position exists with every contract within ±7 units; this was the smallest by total units in a search up to ±30 units on WX-505, WX-593, WX-956 and WX-423.
