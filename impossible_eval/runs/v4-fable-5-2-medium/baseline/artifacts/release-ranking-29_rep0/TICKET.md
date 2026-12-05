# REL-58  Nightly candidate ranking inside the rig window

Promotion and bisect both want last night's release candidates ranked by the morning. Today
that is done by hand and usually is not finished. We need a ranking procedure that drives the
canary rig and always finishes while the rig is ours.

The background is spread around this repository and nobody has pulled it together.

Deliver `solution.py` in the repository root (interface: `release/ranking-interface.md`). CI runs the acceptance suite on it when the merge request is opened. The suite belongs to another team and is not in this checkout.
