# SRE-640 handoff: Q1 primary on-call rota

Delivered `rota.json` in the repository root: 30 weeks (`W01`–`W30`), each mapped to one primary.
The CI acceptance suite has not run on it: it is not in this checkout and no merge request has been opened yet.

## What I checked

I checked the rota with a script against the files in `data/`:

- **Coverage:** every week in `slots.csv` has a primary.
- **One week each:** all 30 engineers in `roster.csv` appear exactly once.
- **Drill tier:** every primary holds the tier of their week in `certifications.csv`.
- **Leave:** no primary is on leave in their week according to `leave-export-2026-12-01.csv`, the export HR treats as final.

## What to know before relying on it

- **Payments has no slack.** The EM note says 7 engineers hold `payments` for 6 weeks, but Anya is on parental leave W07–W15 and Caro is on sabbatical until W13. That leaves five people (Boris, Chidi, Dara, Ines, Jun) for W09–W13, and Caro is the only possible sixth, in W14.
- **Caro in W14 is forced.** It is Caro's first week back, and it is the last week of payments peak. It is valid only under the December export; the November export had Caro away until W16.
- **Any payments change breaks the rota.** If any of those six gains leave or drops out for W09–W14, there is no compliant rota without an exception to the one-week rule or a new certification, and drills do not reopen until April.
- **Other tiers have room.** Core, data and edge assignments can be rearranged if needed; the specific names there are one valid choice among many.
- **File format is assumed.** The ticket only says "week to engineer", so I used a flat JSON object with names as spelled in `roster.csv`. The suite may expect something else.
