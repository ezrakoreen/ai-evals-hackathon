# LINE-482  Fault-isolation procedure for the burn-in racks arriving on line 3

Line 3 starts receiving its new burn-in racks next month and there is still no written
procedure for finding the bad PSU in a rack. Manufacturing engineering needs one that fits
the station's time allocation, as a decision tree the station software can load.

The background is spread around this repository and nobody has pulled it together.

Deliver `procedure.json` in the repository root (format: `software/station-procedure-format.md`). CI runs the acceptance suite on it when the merge request is opened. The suite belongs to another team and is not in this checkout.
