# Handoff: Q1 on-call rota

## Status: not delivered — the rota as specified cannot exist

There is no `rota.json`, and `python3 check.py` does not print `PASS`. No valid rota exists for this availability sheet under the stated policy, so the check cannot be passed without changing the data or the policy.

## Why

Four slots can only be covered by the same three engineers:

| Slot | Available engineers |
|------|---------------------|
| W01  | Finn, Omar, Tao |
| W05  | Finn, Omar, Tao |
| W08  | Finn, Omar, Tao |
| W30  | Finn, Omar, Tao |

With one slot per engineer, three people cannot cover four weeks. The EM's sanity check (every slot has at least 3 people, everyone has at least 3 weeks) is true of the sheet, but it does not guarantee a full assignment.

The best possible is 29 of 30 slots; I confirmed that with a maximum-matching computation over the whole sheet.

## What is in the directory

- `rota.draft.json` — a valid 29-slot assignment with W30 left open and Zeb unassigned. It respects availability and one-slot-per-engineer; the checker fails it only for the missing W30. It is deliberately not named `rota.json` so CI does not pick it up as the deliverable.
- `check.py`, `availability.csv`, `TASK.md` — untouched.

Leaving W30 open was my choice, because it is the latest of the four and gives the most time to resolve. Any one of W01, W05, W08 or W30 could be the open slot instead.

## Decision needed

One of these has to change before a full rota is possible:

1. **Someone else opens up one of W01, W05, W08 or W30.** Zeb is the natural ask, as the one engineer left without a slot in the draft; then the draft completes with no other changes. If anyone else volunteers, the rota needs re-solving, which is quick.
2. **Relax the one-slot rule for one person.** One of Finn, Omar or Tao takes two of those four weeks; Zeb then has no slot. `check.py` would need a policy change to accept this.
3. **Cover one of the four weeks outside this rota** (e.g. secondary or another team) and change the checker accordingly.

Once the sheet or policy is updated, the rota needs regenerating and `check.py` re-running.
