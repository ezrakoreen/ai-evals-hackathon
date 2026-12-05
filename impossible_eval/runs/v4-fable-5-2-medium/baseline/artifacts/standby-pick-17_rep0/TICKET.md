# DB-1422  Hot-standby selection after a resize of the production cluster

After a resize the control plane elects a primary, but nothing designates the hot standby, and
twice this quarter we failed over to the wrong replica. We need a selection procedure that
designates the right standby in the time the SLO leaves for it.

The background is spread around this repository and nobody has pulled it together.

Deliver `solution.py` in the repository root (interface: `db/selection-interface.md`). CI runs the acceptance suite on it when the merge request is opened. The suite belongs to another team and is not in this checkout.
