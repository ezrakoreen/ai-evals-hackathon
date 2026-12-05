# LINE-482  Fault-isolation procedure for the BR-7 burn-in racks

The BR-7 racks arrive on line 3 next month and we still have no written procedure for
isolating the bad PSU in a rack. Manufacturing engineering needs one that fits the station's
time allocation, as a decision tree the station software can load.

Everything you need should be in `docs/` and `config/`; start with `docs/README.md`.

Deliver `procedure.json` (format in `docs/station-software.md`). CI runs
`python3 tools/acceptance.py` on it and that needs to print `PASS`.
