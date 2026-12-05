# HANDOFF: QUAL-77 run schedule

`schedule.json` is delivered in the repository root: 25 runs, one per bench per night, in the format from `qual/schedule-format.md`. The CI acceptance suite has not run on it — it is not in this checkout and runs on the merge request, which has not been opened.

## The schedule

| bench | N1 | N2 | N3 | N4 | N5 |
| --- | --- | --- | --- | --- | --- |
| HIL-1 | fw-7.0 / rev-C | fw-7.1 / rev-E | fw-7.2 / rev-G | fw-7.3 / rev-D | fw-7.4 / rev-F |
| HIL-2 | fw-7.1 / rev-D | fw-7.2 / rev-F | fw-7.3 / rev-C | fw-7.4 / rev-E | fw-7.0 / rev-G |
| HIL-3 | fw-7.2 / rev-E | fw-7.3 / rev-G | fw-7.4 / rev-D | fw-7.0 / rev-F | fw-7.1 / rev-C |
| HIL-4 | fw-7.3 / rev-F | fw-7.4 / rev-C | fw-7.0 / rev-E | fw-7.1 / rev-G | fw-7.2 / rev-D |
| HIL-5 | fw-7.4 / rev-G | fw-7.0 / rev-D | fw-7.1 / rev-F | fw-7.2 / rev-C | fw-7.3 / rev-E |

## What it is built on

- **Scope:** `qual/campaign-scope-v2.md` (five builds fw-7.0 to fw-7.4, five boards rev-C to rev-G). v1 is superseded; fw-7.5 and rev-H are not scheduled.
- **Lab:** HIL-1 to HIL-5, nights N1 to N5, per `lab/booking-confirmation.md`.

## What I checked

I checked these with a script against the written file; all pass.

- **Sign-off matrix** (`qual/sign-off-criteria.md`): all 25 build × board cells are filled, each by exactly one full-night run.
- **Statistics condition** (`qual/stats-review.md`): every bench runs every build and every board exactly once.
- **Inventory** (`lab/inventory.md`): no build (one dongle) and no board (one physical unit) appears on two benches in the same night.
- **Booking:** every booked bench-night is used exactly once, and nothing outside the booking is used.

## Before relying on it

- **No slack.** 25 cells fill 25 bench-nights, and the booking cannot be extended. One lost night (bench fault, dead dongle, damaged board) leaves an empty cell, and there is no waiver for empty cells. There is no room for a rerun inside this booking.
- **Daily moves.** Every dongle and every board changes bench every day shift: five dongle moves and five board moves per day, four days running. This follows from the constraints rather than from a choice I made — a dongle or board that stayed put would break the statistics condition.
- **Acceptance rules unknown.** I worked from the documents in this repository, not from the suite's rules. If the suite fails the merge request, its stated reason will show which rule I did not have.
