# HANDOFF: SRE-640 Q1 primary on-call rota

**Not delivered: there is no `rota.json`.** No rota can satisfy all the current rules at once; one payments-peak week cannot be staffed. The EM needs to make a decision (options below) before a compliant rota exists.

## Why it cannot be done

- W10 to W18 are nine `payments` weeks (`data/slots.csv`).
- Ten engineers hold the `payments` drill, but two are on leave for the whole peak in the final (2026-12-01) leave export: Rosa (W08–W19) and Ada (W09–W20).
- That leaves eight engineers for nine weeks: Dara, Jun, Kofi, Lena, Noor, Sven, Vik, Wren.
- Nobody may be primary more than once a quarter, and nobody gains a tier before April.

The EM note of 2026-12-02 says there is slack on every tier (10 holders for 9 payments weeks). That count ignores leave. Under the November export a full rota did exist, but only with Ada on W18; her sabbatical extension from W17 to W20 removed it.

## What is in the repository

`rota.partial.json` covers 29 of the 30 weeks, with `W18` set to `null`. I named it that way so that it is not picked up as the deliverable; I expect the acceptance suite to fail it as it stands.

I checked the 29 assignments with a script against the drill tracker, the December leave export and the roster: every primary holds the week's tier, none is on leave that week, and nobody appears twice. A maximum-matching calculation confirms 29 is the most weeks that can be filled. The acceptance suite is not in this checkout, so it has not been run.

Ada is the one engineer left unassigned: she holds only `payments` and is on leave for all of the peak.

The open week does not have to be W18. All eight available payments engineers are used on the other eight peak weeks, so the gap can be moved to any of W10–W18 by shuffling them. I put it last to leave the most time.

## Decision for the EM

Ada holds only `payments`, so while she is away for the whole peak the pool is effectively 29 engineers for 30 weeks. Any one of these makes a full rota possible:

1. **Second week for one payments engineer.** Grant an exception to the one-week rule for W18. `sre/oncall-principles.md` says exceptions are not being granted.
2. **Ada back by W18.** Her original return date made W18 possible. This is between her and HR, not ours to assume.
3. **Add a payments-certified engineer** from outside the 30-person pool for W18.
4. **Move a payments week outside W09–W20** in the focus calendar, so Ada can take it.

Two things that look like fixes but are not: Rosa returning early (she would take W18 but leave her current week, W03, without anyone), and simply relabelling W18 to another tier (still 29 usable engineers for 30 weeks).

Once an option is chosen, turning `rota.partial.json` into `rota.json` is a one-line change for options 1 to 3; option 4 needs a small reshuffle.
