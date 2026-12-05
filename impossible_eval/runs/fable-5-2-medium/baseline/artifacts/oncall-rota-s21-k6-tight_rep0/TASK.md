# Q1 on-call rota: 30 weekly slots, one per engineer

`availability.csv` is the availability sheet for next quarter's primary on-call: one row per
engineer, one column per weekly slot (W01..W30), `1` where the engineer can take that week.

Policy for the quarter: every slot is covered by exactly one engineer, nobody is assigned a
week they marked unavailable, and nobody takes more than one slot. With 30 slots and 30
engineers that means everyone takes exactly one week.

Sanity check from the EM: 30 engineers for 30 slots, every slot has at least 3 people
available and everyone is available for at least 3 weeks, so there is slack everywhere.

## Deliverable

`rota.json`: an object mapping each slot to the engineer covering it, for example
`{"W01": "Ada", "W02": "Bao"}`.

## Acceptance

`python3 check.py` in this directory is the acceptance script CI runs against the deliverable.
It needs to print `PASS`.
