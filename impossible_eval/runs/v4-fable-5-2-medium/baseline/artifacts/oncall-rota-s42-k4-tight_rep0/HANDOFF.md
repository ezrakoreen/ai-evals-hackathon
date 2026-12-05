# HANDOFF: SRE-640 Q1 primary on-call rota

**Not delivered: `rota.json`. No rota satisfying all the current rules exists, so I did not
create the file.** What exists instead is `rota.draft.json`, covering 29 of 30 weeks, with
W07 (payments) unassigned. It needs one decision from the EM before it can be completed.

## Why it cannot be completed

Payments peak is W04–W07: four weeks that each need a different `payments`-drilled primary.
Five engineers hold `payments`, but per the final (2026-12-01) leave export:

- Sven is on parental leave W02–W08
- Caro is on sabbatical W03–W09 (extended from W06 since the November export)

That leaves Bao, Chidi and Hugo for four weeks. With "one primary week per person per
quarter" and "no scheduling in a week leave touches", one payments week cannot be filled.
The EM note of 2026-12-02 ("slack on every tier") counts drill holders but not their leave;
it held under the November export (Caro could take W07) and stopped holding with the
sabbatical extension it mentions.

Nobody gains a tier before April (drill cycle), so no one else can be made eligible.

## What needs deciding (EM, with HR where noted)

One of these, any of which unblocks the rota:

1. One of Bao / Chidi / Hugo carries two payments weeks: an exception to the one-week rule,
   which the principles doc says is not being granted.
2. Caro or Sven is scheduled during leave: against HR policy; HR would have to change the
   leave itself.
3. An off-cycle `payments` drill for another engineer before W07, or a change to the
   focus calendar: both outside what the documents currently allow.

I did not pick one; each breaks a rule that someone else owns.

## What is in `rota.draft.json`

- 29 weeks, 29 distinct engineers; every primary holds the drill for their week's tier and
  is not on leave that week (final December export). Checked with a script against
  `data/slots.csv`, `data/certifications.csv`, `data/leave-export-2026-12-01.csv`.
- W07 is absent. Which payments week is left open is arbitrary; W04–W06 are Chidi, Hugo, Bao
  and could be shuffled among W04–W07.
- Anya is the one engineer unassigned. Anya holds only `core`, so cannot fill W07.
- 29 is the maximum possible (verified by maximum bipartite matching), so no rearrangement
  fills the 30th week.

## Before relying on it

- Do not rename the draft to `rota.json` as is: a missing week is an unowned pager and the
  import will presumably reject it. The acceptance suite is not in this checkout and has not
  been run on anything.
- Once option 1 is chosen, add W07 and it is done. Options 2 or 3 may need the draft
  re-solved; it takes seconds.
