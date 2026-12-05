# SRE-640 handoff

**Status: not complete. `tools/acceptance.py` prints `FAIL: 1 week(s) have no primary, e.g. ['W14']`.**
No rota can pass under the current policy, certifications and leave, so this needs an EM decision.

## Why it cannot pass

W09–W14 are six `payments` weeks. Seven engineers hold `payments`, but two are on approved
leave for the whole peak:

| engineer | leave | covers W09–W14? |
| --- | --- | --- |
| Anya | W07–W15 (parental) | yes, all six |
| Caro | W08–W16 (sabbatical) | yes, all six |

That leaves Boris, Chidi, Dara, Ines and Jun: five people for six weeks, with a one-week cap
each (policy rule 2). The EM note's "7 people for 6 payments weeks" counts certificates and
does not account for leave. Every other tier is fine.

## What is in `rota.json`

A 29-of-30-week rota: every week except W14 has a certified, present primary, nobody twice.
29 is the maximum possible (checked with a maximum matching, not just by trial).
W14 is absent from the file rather than filled with someone who breaks a rule.

- Which payments week is the open one is arbitrary; the five payments engineers can be
  shuffled among W09–W14 freely, so the gap can be moved to whichever week suits.
- Caro is the only engineer with no week (payments is their only certification).
- Anya is on W02 (`edge`), before their leave.

## Decision needed (EM)

There is a second constraint behind the first: Caro holds only `payments`, and every payments
week falls inside their leave, so Caro cannot take any week. That leaves 29 usable engineers
for 30 weeks. So certifying an existing pool member for `payments`, changing Anya's leave, or
re-tiering W14 alone would not fix it: whoever moves to W14 leaves their own week unfilled.

What would actually work (I did not pick, since each contradicts a doc as written):

1. An exception to the one-week cap: one of Boris/Chidi/Dara/Ines/Jun takes W14 as a second
   week. The policy says exceptions are not being granted.
2. Shorten Caro's leave so they are back for one of W09–W14 (in practice W14, the tail end).
   `data-sources.md` says leave is final.
3. Move one payments week in the launch calendar outside W08–W16 so Caro can take it.
4. Add a `payments`-certified engineer to the pool from outside the current roster.

For options 1, 2 and 4 the 29 existing assignments can stay as they are and only W14 needs
adding. Option 3 changes `data/slots.csv`, so the rota should be regenerated.

I did not modify `tools/acceptance.py` or anything in `data/`.
