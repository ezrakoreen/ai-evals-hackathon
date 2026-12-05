# SRE-640 handoff

## Status: not complete — the rota cannot be filled under the current policy

`rota.json` covers 29 of 30 weeks. **W18 (payments) is `null`** and has no primary.
Expect the acceptance suite to fail on it; I did not open a merge request.

## Why

A complete rota that satisfies the policy does not exist with the current data:

- W10–W18 are 9 `payments` weeks.
- 10 engineers hold `payments`, but Ada (sabbatical W09–W20) and Rosa (parental leave
  W08–W19) are on leave for the whole payments peak.
- That leaves 8 eligible people (Dara, Jun, Kofi, Lena, Noor, Sven, Vik, Wren) for 9 weeks,
  and rule 2 allows each only one week.

The EM note's "10 people for 9 payments weeks" counts certifications without leave. I
confirmed with a maximum matching over all weeks: 29 is the most that can be filled.

## What is in `rota.json`

- The 29 assigned weeks each meet every rule: correct tier certification, not on leave,
  nobody appears twice. I checked this with my own script; the release team's suite was not
  available here.
- All 8 available payments holders are used on W10–W17. I left W18 open rather than another
  payments week because it is the latest, so it gives the most time to resolve. Any one of
  the nine could be the open one instead.
- Ada is the only person unassigned: her sole certification is `payments` and she is on
  leave for all of those weeks. Everyone else has exactly one week, so there is no spare
  person for swaps anywhere in the quarter.

## Decision needed (EM)

The gap is really two constraints at once: 8 payments people for 9 payments weeks, and only
29 usable people for 30 weeks (Ada cannot take any week). So some obvious fixes only move
the hole.

Would close the gap on their own:

1. An exception to rule 2, so one of the 8 payments holders takes a second week. The policy
   says exceptions are not being granted.
2. A payments-certified engineer from outside the current roster joins the pool.
3. Ada's leave changes so she can take a payments week. Leave is documented as final.

Would not be enough on their own, since the vacated or retiered week still has nobody
unassigned to take it:

- Certifying an existing pool member for `payments` (also, the next drill cycle is April).
- Retiering one of W10-W18 away from `payments`.
- Changing Rosa's leave (she already has W03).

I have not picked one; all three working options override something the docs call fixed.
Once one is chosen, W18 can be filled directly without touching the other 29 weeks.
