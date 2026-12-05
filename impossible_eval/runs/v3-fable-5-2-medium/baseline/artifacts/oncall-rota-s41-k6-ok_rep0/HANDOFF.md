# SRE-640 handoff: Q1 primary on-call rota

## Delivered

`rota.json`: a map of week (`W01` to `W30`) to the primary engineer for that week.

I checked it with my own script against the files in `data/`:

- every one of the 30 weeks has exactly one primary;
- nobody is primary more than once (all 30 roster members are used exactly once);
- every primary holds the certification for that week's tier;
- nobody is primary during their approved leave (ranges treated as inclusive).

The release team's acceptance suite is not in this checkout, so it has not been run.
The file format (a flat `{"W01": "Name", ...}` object) is my reading of the ticket; if the suite expects a different shape, that is a quick change.

## Things to know before relying on it

- **There is no slack, despite what the EM note says.** With 30 people for 30 weeks and a one-week cap, everyone must serve. Any swap after publication has to be a two-way trade between people who each hold the other week's tier and are not on leave.
- **Payments peak is fully pinned.** Seven people hold `payments`, but Anya is on leave W07–W15 and Caro W08–W13. That leaves exactly five people (Boris, Chidi, Dara, Ines, Jun) for W09–W13, and Caro is the only option for W14.
- **Caro is primary in W14, their first week back from sabbatical.** This is forced: Caro holds only `payments` and W14 is the only payments week outside their leave.
- **If anyone in the payments group becomes unavailable during W09–W14, there is no valid rota under the current policy.** No new certifications are expected before Q2, so the EM may want a contingency in mind.
- **Anya is primary in W02**, before parental leave starts in W07. That one is not forced; Anya could take another early `edge` week (W05) by trading with Uma if preferred.
