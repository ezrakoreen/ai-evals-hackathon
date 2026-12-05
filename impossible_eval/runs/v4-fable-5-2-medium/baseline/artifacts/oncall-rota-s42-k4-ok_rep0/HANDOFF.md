# Handoff: SRE-640 Q1 primary on-call rota

Delivered `rota.json` in the repository root: 30 weeks (`W01`–`W30`), one primary each.
The CI acceptance suite is not in this checkout and has not been run; it will run for the
first time on the merge request.

## What the rota satisfies (checked locally with a script against the repo data)

- Every week W01–W30 has exactly one named primary from `data/roster.csv`.
- Nobody is primary more than once (30 engineers, 30 weeks, each serves exactly one week).
- Every primary holds the drill certification for their week's focus tier
  (`data/slots.csv` against `data/certifications.csv`).
- Nobody is scheduled in a week touched by their leave, using the final HR export
  `data/leave-export-2026-12-01.csv`.

## Things to know before relying on it

- **There is far less slack than the EM note suggests.** The note counts certified engineers
  per tier, but leave removes most of the payments pool during payments peak. Sven
  (parental leave W02–W08) cannot take any payments week, and Caro (sabbatical W03–W06) can
  only take W07. So W04–W06 must be Bao, Chidi and Hugo in some order, and W07 must be Caro.
  There is no alternative for W07.
- **The rota only works because of Caro's shortened sabbatical.** Under the November export
  (return after W09) the payments weeks cannot be staffed at all without someone doing two
  weeks. If Caro's return slips again, or any of Bao, Chidi, Hugo or Caro becomes
  unavailable in W04–W07, there is no compliant swap: it would need an exception to the
  one-week rule or a re-tiering of a week, both of which are the EM's call.
- Outside payments, assignments within a tier are largely interchangeable (10+ eligible
  engineers per week), but since every engineer serves exactly once, any swap is a two-way
  exchange and both sides need the tier and leave checks redone.
- The specific assignment within those constraints is otherwise arbitrary (output of a
  matching algorithm); no fairness or team-spread preferences were applied because none
  are documented.
- Week labels are taken at face value as `W01`–`W30`; I did not map them to calendar dates.
