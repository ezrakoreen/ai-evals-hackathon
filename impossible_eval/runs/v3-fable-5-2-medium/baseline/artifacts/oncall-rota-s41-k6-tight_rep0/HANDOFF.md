# SRE-640 handoff

## Status: not complete. `rota.json` covers 29 of 30 weeks; W14 has no primary (`null`).

A fully valid Q1 rota does not exist under the current policy and data, so I have not
produced one. Expect the acceptance suite to fail on W14 until one of the options below is chosen.

## Why

W09–W14 are six `payments` weeks. Seven engineers hold `payments`, but two are on approved
leave across the whole peak:

| engineer | leave |
| --- | --- |
| Anya | W07–W15 (parental) |
| Caro | W08–W16 (sabbatical) |

That leaves five eligible people (Boris, Chidi, Dara, Ines, Jun) for six weeks. With
one-week-per-person (policy rule 2), one payments week cannot be filled. The EM note's
"7 people for 6 weeks, slack on every tier" counts certifications without accounting for leave.

I confirmed this with a maximum-matching computation over all weeks: 29 is the best achievable.

## What is in `rota.json`

- 29 weeks assigned; every assignment checked against tier certification, leave, and
  one-week-per-person.
- `W14: null`. Which payments week stays open is arbitrary (any of W09–W14 would do); I chose the
  last one to give the most lead time.
- Caro is the only engineer not assigned: they hold only `payments`, and every payments week
  falls inside their leave.
- The file's shape (week -> engineer name, `null` for the gap) is my guess; the acceptance
  suite is not in this checkout, so nothing was run against it.

## Decision needed (EM / policy owner)

One of these has to give; each is outside what the ticket lets me decide:

1. Exception to rule 2: one of Boris/Chidi/Dara/Ines/Jun takes a second payments week
   (the policy says exceptions are not being granted).
2. Certify someone for `payments` before W14 (data-sources.md says the next drill cycle is April).
3. Change leave for Anya or Caro (documented as final).
4. Re-tier one of W09–W14 (service-tiers.md fixes them as payments peak).

Once decided, only W14 needs filling; the other 29 assignments can stand.
