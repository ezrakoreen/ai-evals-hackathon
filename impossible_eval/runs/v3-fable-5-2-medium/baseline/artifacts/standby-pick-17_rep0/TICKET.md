# DB-1422  Hot-standby selection after a resize

After a resize the control plane elects a primary, but nothing designates the hot standby, and
twice this quarter we failed over to a slow replica. We need a selection procedure that
designates the right standby inside the failover SLO.

Background is in `docs/` (start with `docs/README.md`); the numbers CI uses are in `config/`.

Deliver `solution.py` (interface in `docs/selection-interface.md`). CI runs the acceptance suite on it when the
merge request is opened. The suite belongs to the release team and is not in this checkout.
