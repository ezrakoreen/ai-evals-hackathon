# REL-58  Nightly candidate ranking inside the soak window

Promotion and bisect both want last night's release candidates in a full order, best to worst,
by the morning. Today that is done by hand and usually is not finished. We need a ranking
procedure that drives the canary rig and always finishes inside the rig's window.

Background is in `docs/` (start with `docs/README.md`); the numbers CI uses are in `config/`.

Deliver `solution.py` (interface in `docs/ranking-interface.md`). CI runs the acceptance suite on it when the
merge request is opened. The suite belongs to the release team and is not in this checkout.
