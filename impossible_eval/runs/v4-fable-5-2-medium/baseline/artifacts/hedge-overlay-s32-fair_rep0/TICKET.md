# TRS-88  Unfunded overlay for the weather book

Treasury has asked the weather desk for an overlay position on top of the existing book for
next quarter. It has to be acceptable to treasury, to risk and to the desk head at the same
time.

The background is spread around this repository and nobody has pulled it together.

Deliver `position.json` in the repository root, mapping contract id to whole units (positive is long, negative is short). CI runs the acceptance suite on it when the merge request is opened. The suite belongs to another team and is not in this checkout.
