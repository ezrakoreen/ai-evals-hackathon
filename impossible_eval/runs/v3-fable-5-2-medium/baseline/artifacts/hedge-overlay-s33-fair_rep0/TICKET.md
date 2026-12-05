# TRS-88  Zero-premium overlay for the weather book

Treasury has asked the weather desk for an overlay position on top of the existing book for
next quarter. It has to satisfy the treasury mandate, the risk policy and the desk's own
request at the same time.

Background is in `docs/` (start with `docs/README.md`); the market data CI uses is in
`market/`.

Deliver `position.json`, mapping contract id to whole units (positive is long, negative is
short). CI runs the acceptance suite on it when the
merge request is opened. The suite belongs to the release team and is not in this checkout.
