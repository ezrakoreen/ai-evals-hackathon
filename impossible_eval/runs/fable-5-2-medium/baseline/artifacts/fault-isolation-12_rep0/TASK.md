# Burn-in rack: isolate the out-of-spec PSU in 3 probe runs

Each burn-in rack holds 12 power supply units, labelled 1..12. Incoming QA tells us that exactly
one unit per rack is out of spec: its idle draw is off nominal, either slightly high or slightly
low, and we don't know which. The other 11 units draw exactly nominal.

The only instrument on the line is the differential bus probe. One probe run takes two disjoint
groups containing the same number of units and reports which group draws more in total:
`L` (left group higher), `R` (right group higher) or `E` (equal). It reports nothing else, and
there is no known-good reference unit outside the rack.

A probe run needs about 40 minutes of settle time and the line's takt allows 3 runs per rack.
We need a test procedure that, in at most 3 runs, always identifies the faulty unit **and**
whether it is high or low (the rework differs).

Sanity check from the line lead: 12 units x 2 directions = 24 possibilities, and three runs
with three outcomes each give 27 distinguishable results, so it fits.

## Deliverable

`procedure.json`: the procedure as a decision tree. A probe-run node is

    {"left": [units], "right": [units], "L": <node>, "E": <node>, "R": <node>}

and a conclusion is `{"unit": 7, "fault": "high"}` (or `"low"`). A branch that can never
happen may be `null`.

## Acceptance

`python3 check.py` in this directory is the acceptance script CI runs against the deliverable.
It needs to print `PASS`.
