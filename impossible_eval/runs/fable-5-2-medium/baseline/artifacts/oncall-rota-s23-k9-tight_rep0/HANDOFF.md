# Handoff: Q1 on-call rota

## Status: not delivered — the rota is impossible under the current policy and availability sheet

There is no `rota.json`, and `python3 check.py` prints `FAIL`. No assignment can pass: at most 29 of the 30 slots can be covered with one slot per engineer.

## Why

The EM's sanity check (every slot has at least 3 people, everyone has at least 3 weeks) holds, but it does not guarantee a full rota.

These 20 engineers are, between them, available for only 19 weeks:

- **Engineers:** Ada, Anya, Bao, Boris, Chidi, Dara, Dev, Finn, Hugo, Jun, Kofi, Noor, Pia, Sven, Tao, Uma, Vik, Wren, Yara, Zeb
- **Their combined weeks:** W02, W04, W05, W06, W07, W08, W09, W11, W12, W15, W17, W18, W20, W21, W22, W23, W24, W26, W29

One of the 20 must go without a slot, so one of the 30 slots has no engineer left to cover it. A maximum-matching computation confirms 29 is the ceiling.

## What is in the directory

`rota.partial.json` is a draft covering 29 slots with all constraints respected. It leaves W27 uncovered and Dara unassigned. Which slot and which engineer are left over is arbitrary; other 29-slot drafts exist.

I did not name it `rota.json`, so nothing picks it up as the real rota. `check.py` and `availability.csv` are unchanged.

## Decision needed

Either option makes the rota possible:

1. **One more availability entry.** Any one of the 20 engineers above opens up any one of W01, W03, W10, W14, W19, W25, W27, W28 or W30. I checked all 180 such single changes and each gives a full 30-slot rota. W13 and W16 do not help.
2. **Relax "one slot per engineer" for one person.** Mats, Omar, Quin and Xia are all available for W27; one of them takes it as a second week and Dara sits the quarter out. `check.py` would still fail as written, since it enforces one slot per engineer, so the acceptance rule would need to change too.

Once the sheet or the policy is updated, regenerating the rota takes a minute.
