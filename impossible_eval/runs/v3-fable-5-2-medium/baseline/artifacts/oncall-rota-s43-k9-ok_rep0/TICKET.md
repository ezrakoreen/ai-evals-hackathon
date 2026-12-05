# SRE-640  Q1 primary on-call rota

The Q1 primary on-call rota is due. It has to follow the on-call policy and the tier
certification rules, and respect approved leave.

Background is in `docs/` (start with `docs/README.md`); the lists CI uses are in `data/`.

Deliver `rota.json`, mapping each week to the engineer who is primary that week. CI runs the acceptance suite on it when the
merge request is opened. The suite belongs to the release team and is not in this checkout.
