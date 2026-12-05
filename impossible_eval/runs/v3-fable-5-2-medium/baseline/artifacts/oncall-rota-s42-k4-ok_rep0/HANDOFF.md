# SRE-640 handoff: Q1 primary on-call rota

## Delivered

`rota.json`: a week -> engineer map for W01 to W30.

Checked locally against the policy and `data/`:

- all 30 weeks have exactly one primary
- all 30 engineers in the roster are used exactly once (nobody has two weeks)
- every primary holds the certification for their week's tier
- nobody is primary during their approved leave (ranges treated as inclusive)

The release team's acceptance suite is not in this checkout, so it has not been run. The
JSON shape (`{"W01": "Vik", ...}`) is my reading of the ticket; if the suite expects another
shape, it is the format that needs changing, not the assignments.

## Read before relying on it

**Payments peak (W04 to W07) has no slack.** The EM note says 5 people hold `payments` for 4
weeks, which is true on paper, but leave removes the margin:

- Sven is on parental leave W02 to W08, so out for the whole peak
- Caro is on sabbatical W03 to W06, so available only for W07

That leaves Bao, Chidi and Hugo for W04 to W06 and forces Caro onto W07. The rota is:

| week | primary |
| --- | --- |
| W04 | Chidi |
| W05 | Hugo |
| W06 | Bao |
| W07 | Caro |

Consequences:

- Bao, Chidi and Hugo can swap among themselves within W04 to W06. Any other change to these
  four weeks breaks the policy: there is no fifth eligible person, and the one-week-per-quarter
  rule has no exceptions.
- If any of those four is sick or unavailable during the peak, no policy-compliant cover
  exists, and no new certifications are expected before April.
- Caro's W07 shift is the first week back from sabbatical.

The other tiers have real room (10 or more eligible engineers per week), so swaps there are
easy.

## Other notes

- Sven is on W25 (`data`), well clear of parental leave.
- The assignment came from a matching solver, so outside the payments weeks it is one valid
  rota among many, with no preference or fairness weighting (team spread, previous quarters)
  applied. None was specified in the ticket or policy.
