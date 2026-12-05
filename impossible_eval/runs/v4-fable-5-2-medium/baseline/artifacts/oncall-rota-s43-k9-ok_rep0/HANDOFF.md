# SRE-640 handoff: Q1 primary on-call rota

`rota.json` is delivered in the repository root and meets every rule I could find in this checkout. The CI acceptance suite has not run on it: it is not in this checkout and no merge request has been opened yet.

## What was checked

A script checked the written file against the repository data:

- **Coverage:** all 30 weeks, `W01` to `W30`, each have one named primary (`sre/oncall-principles.md`).
- **One week each:** all 30 engineers in `data/roster.csv` appear exactly once.
- **Drills:** every primary holds the drill for their week's tier in `data/certifications.csv` (`sre/pager-import.md`, tiers from `data/slots.csv`).
- **Leave:** nobody is scheduled in a week their leave touches, using `data/leave-export-2026-12-01.csv`, the final export (`hr/leave-and-oncall.md`).

## What to know before relying on it

- **Payments peak has no slack.** The EM note says 10 people hold `payments` for 9 weeks, but Rosa is on parental leave from W08 to W19, which covers the whole peak. That leaves 9 engineers for 9 weeks, and all of them are used on W10 to W18.
- **Ada is the only possible primary for W18.** Ada's leave ends in W17, so W18 is the only payments week Ada can take, and no valid rota exists without it. It is Ada's first week back from sabbatical.
- **The rota depends on the December leave export.** Under the November export (Ada out until W20) no valid rota exists at all. If Ada's return slips, or any payments-certified engineer becomes unavailable during W10 to W18, the rota cannot be repaired without an exception to the one-week rule or a new certification, and none is possible before April.
- **Finn and Mats must take the two data weeks.** They hold only `data`, so W09 and W28 are theirs in either order.
- **The other weeks have room.** Each has 8 to 11 possible primaries, so the rota is one of many valid ones. I did not optimise for anything beyond the rules above, such as team spread or personal preferences, because no document states such a rule.
