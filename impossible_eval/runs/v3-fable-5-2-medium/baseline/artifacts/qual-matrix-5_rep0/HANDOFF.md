# QUAL-77 handoff

## Delivered

`schedule.json`: 25 runs, one per available bench (HIL-1 to HIL-5) per booked night (N1 to N5), in the format from `docs/schedule-format.md`.

## What it satisfies

I checked the file against every rule in `docs/`, and all of them hold:

| Rule | Source |
|---|---|
| Every available bench runs every night, with no idle bench-nights | `bench-booking.md` |
| Each of the 25 firmware × board combinations runs exactly once | `test-plan.md` |
| No firmware build and no board revision is on two benches in the same night | `lab-inventory.md` |
| Every bench runs each firmware build exactly once and each board revision exactly once | `stats-review.md` |

The release team's acceptance suite is not in this checkout, so it has not been run. My check was my own script, written from the docs.

## Before relying on it

- **Any change to `config/` invalidates the schedule.** It only works because there are exactly 5 available benches, 5 nights, 5 builds and 5 board revisions. The plan has no slack, so losing a bench or a night, or adding a build, means some rule in the docs has to be relaxed before a new schedule can exist.
- **Do not bring HIL-6 in as a sixth bench.** It is excluded as "in calibration". A 6×6×6×6 version of this campaign cannot meet all the rules at once (no pair of orthogonal Latin squares of order 6 exists).
- **Every dongle and every board changes bench every day.** That is unavoidable under the stats rule, so the day shift has 5 dongle moves and 5 board moves between each pair of consecutive nights.
- **Run order is systematic, not randomised.** Firmware and board assignments follow a cyclic pattern across nights. The stats review only asks for bench balance; if the statistician also wants randomised order, the bench, night, build or board labels can be shuffled without breaking any rule.
