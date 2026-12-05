# SRE-640 handoff: Q1 primary on-call rota

## Delivered

`rota.json` maps each week W01–W30 to its primary.

I checked it with my own script against the files in `data/`:

- every week has exactly one primary
- nobody is primary more than once (30 engineers, 30 weeks, each used exactly once)
- every primary holds the certification for that week's tier
- nobody is primary during their approved leave (ranges treated as inclusive)

The release team's acceptance suite is not in this checkout, so it has not been run. It will run in CI when the merge request is opened.

## What to know before relying on it

**The rota is valid, but it has no slack, contrary to the EM note.**

- **Payments is exactly tight.** Ten people hold `payments`, but Rosa is on leave W08–W19, which covers the whole W10–W18 peak. Ada is on leave W09–W17, so W18 is the only payments week Ada can take. That leaves 9 usable engineers for 9 payments weeks:
  - Ada must take W18.
  - Dara, Jun, Kofi, Lena, Noor, Sven, Vik and Wren must each take one of W10–W17.
- **The whole pool is used.** With 30 people, 30 weeks and a one-week cap, everyone is primary exactly once. There is no spare engineer.
- **Other assignments are forced as a result:**
  - Finn and Mats hold only `data`, so they take the two data weeks, W09 and W28.
  - Sven, Vik and Wren are consumed by payments, so they cannot cover `core` or `edge` weeks.

**Consequences for swaps:**

- If anyone drops out (new leave, sickness, departure), there is no unassigned replacement. Any fix is a swap between two assigned engineers who each hold the other week's tier and are not on leave then.
- If a payments-certified engineer drops out of W10–W18, no policy-compliant fix exists. It would need an exception to the one-week rule or a new certification, and the next drill cycle is not until April.

The EM should know this before publication, since the note assumed slack on every tier.

Within the constraints, the choice of who takes which week inside a tier is arbitrary. I did not optimise for team spread or personal preferences; same-tier weeks can be exchanged freely as long as leave is respected.
