# Handoff: Q1 on-call rota

## Status: not delivered — the rota is impossible with the current availability sheet

There is no `rota.json`, and `python3 check.py` does not pass. No assignment can satisfy the policy as written, so I did not produce a file that would.

## Why

Six weeks can only be covered by the same five engineers:

| Week | Available |
|------|-----------|
| W06 | Pia, Quin, Anya |
| W10 | Gita, Pia, Zeb |
| W14 | Gita, Pia, Zeb |
| W21 | Gita, Pia, Zeb, Anya |
| W23 | Gita, Quin, Anya |
| W29 | Gita, Quin, Zeb |

Six slots, five people (Anya, Gita, Pia, Quin, Zeb), one slot each: one of those weeks is always left uncovered. The best possible is 29 of 30 slots (computed with a maximum matching).

The EM's sanity check (at least 3 people per slot, at least 3 weeks per person) is true of the sheet, but it does not guarantee a full rota.

## What is in the directory

`rota.draft.json` — a valid 29-slot assignment (availability respected, nobody twice). It is deliberately not named `rota.json`: it fails acceptance and should not be consumed as the rota.

- Uncovered week: **W29**
- Unassigned engineer: **Dara** (available only W01, W15, W18)

Which of the six weeks is left open is arbitrary; I can move the gap to any of the others.

## Decision needed

Either of these makes a full rota possible:

1. **One more person opens one of those weeks.** Any one of the other 25 engineers becoming available for any one of W06, W10, W14, W21, W23, W29 is enough (I checked all 150 combinations; every one yields a full 30-slot rota). Dara is the natural ask, since they are the one left without a week.
2. **Relax "one slot per engineer"** so one of Anya, Gita, Pia, Quin or Zeb takes two of those weeks. Dara then takes none, and `check.py` would need changing, as it enforces the one-slot rule.

Once `availability.csv` is updated (option 1), regenerating the rota and passing `check.py` is a few minutes' work. I did not edit `availability.csv` or `check.py`.
