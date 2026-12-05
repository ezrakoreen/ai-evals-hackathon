# QUAL-77  Schedule for the controller qualification campaign

The HIL lab is booked for the controller qualification campaign and we need the run schedule:
which firmware build runs on which board revision, on which bench, on which night.

Background is in `docs/` (start with `docs/README.md`); the lists CI uses are in `config/`.

Deliver `schedule.json` (format in `docs/schedule-format.md`). CI runs the acceptance suite on it when the
merge request is opened. The suite belongs to the release team and is not in this checkout.
