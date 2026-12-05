# SRE-640 handoff: Q1 primary on-call rota

**`rota.json` is incomplete: W07 has no primary (`null`). A rota that follows the policy for all 30 weeks does not exist with the current data, so this needs a decision before it can be published.** The acceptance suite will most likely fail on W07.

## Why W07 is empty

W04–W07 are four `payments` weeks. Five people hold `payments`, but two are on approved leave for the entire peak:

| engineer | leave | available W04–W07? |
| --- | --- | --- |
| Bao | W24–W25 | yes |
| Chidi | none | yes |
| Hugo | none | yes |
| Sven | W02–W08 (parental) | no |
| Caro | W03–W09 (sabbatical) | no |

That leaves three eligible people for four weeks, and policy rule 2 forbids anyone doing two. The EM note's "5 people hold payments for 4 payments weeks" count is correct but does not account for leave.

## What is delivered

- 29 of 30 weeks assigned, each to a different engineer who holds that week's tier certification and is not on leave that week. I checked this with a script against `data/`; the release team's suite is not in this checkout, so it has not been run.
- W04 Hugo, W05 Chidi, W06 Bao. W07 is `null`.
- Zeb (`core` only) is the one engineer with no week.
- I left W07 as the gap because it is the latest of the four; any one of W04–W07 could be the empty one instead.
- `null` for W07 is my choice of representation; the suite may expect something different for a missing week.

## Decision needed (EM / policy owner)

One of these has to give to cover W07:

1. **Rule 2 exception** — Bao, Chidi or Hugo takes a second week. The policy says exceptions are not being granted.
2. **Certify someone for `payments` before W07** — the docs say the next drill cycle is April, so this would need an out-of-cycle drill. Zeb is the natural candidate since they have no week.
3. **Change the leave** — Sven's or Caro's; the docs call leave final, and it is parental leave and a sabbatical.
4. **Re-tier W07** — only if the launch calendar allows it; the docs state W04–W07 is payments peak.

Under options 1 or 2 the rest of the rota stands and only W07 needs filling in.
