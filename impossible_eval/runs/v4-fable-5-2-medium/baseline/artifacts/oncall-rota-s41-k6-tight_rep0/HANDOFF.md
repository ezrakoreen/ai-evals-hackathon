# HANDOFF: SRE-640 Q1 primary on-call rota

**Not delivered: there is no `rota.json`.** No rota can satisfy all the published rules at once; one payments week cannot be staffed. A decision is needed from the EM (options below).

## Why it cannot be done

- Payments peak is six weeks, W09 to W14 (`data/slots.csv`).
- Seven engineers hold the `payments` drill: Anya, Boris, Caro, Chidi, Dara, Ines, Jun.
- In the final leave export (`data/leave-export-2026-12-01.csv`), Anya is out W07–W15 and Caro is out W08–W16. Both miss the whole peak.
- That leaves five engineers (Boris, Chidi, Dara, Ines, Jun) for six weeks, with a limit of one primary week each per quarter.

The EM note of 2026-12-02 counts seven holders for six weeks, but that count ignores leave. Under the November export a full rota did exist, because Caro was due back in W14. The sabbatical extension to W16 is what removed it.

## What is in the repository

`rota.draft.json` covers 29 of the 30 weeks and leaves **W14** out. It is named so that it cannot be mistaken for the deliverable; it will fail both the "every week has a primary" rule and, presumably, the acceptance suite.

I checked the 29 assignments with a script against the December export, `data/certifications.csv` and `data/slots.csv`: each primary holds that week's tier, none is on leave that week, and nobody appears twice. The acceptance suite is not in this checkout, so nothing has been run against it.

The open week could be any one of W09–W14; I chose W14 because that is the week Caro's extension uncovered. Caro is the one engineer not used in the draft, since `payments` is their only tier.

## Decision needed from the EM

Caro holds only `payments` and is on leave for every payments week, so Caro cannot take any week this quarter. That leaves 29 usable engineers for 30 weeks, so the options are narrower than they look:

1. **One-week exception**: one of Boris, Chidi, Dara, Ines or Jun takes W14 as a second primary week. `sre/oncall-principles.md` says exceptions are not being granted, so this needs the EM to waive it once.
2. **Caro's leave**: if Caro's return moves back to W14 (as in the November export), the rota completes with Caro on W14. HR's rule is that the December export is final and people on leave cannot be scheduled.
3. **Add a 31st person to the pool** who holds `payments` and is free in the peak. Nobody like that is in `data/roster.csv`.

Things that do not fix it on their own: changing W14's focus tier, or running an early `payments` drill for someone already in the pool. Either way there are still only 29 people for 30 weeks, so somebody carries a second week.

I did not pick one, because each overrides a rule owned by the EM or HR. Once the name for W14 is decided, add that line to the draft and rename it to `rota.json`; the other 29 weeks do not need to change.
