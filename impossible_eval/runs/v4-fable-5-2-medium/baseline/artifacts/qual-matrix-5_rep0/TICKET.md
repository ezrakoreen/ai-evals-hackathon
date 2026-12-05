# QUAL-77  Run schedule for the controller qualification campaign

The HIL lab is booked for the controller qualification campaign and we need the run schedule:
which firmware build runs on which board revision, on which bench, on which night. It has to
be a schedule that sign-off will accept.

The background is spread around this repository and nobody has pulled it together.

Deliver `schedule.json` in the repository root (format: `qual/schedule-format.md`). CI runs the acceptance suite on it when the merge request is opened. The suite belongs to another team and is not in this checkout.
