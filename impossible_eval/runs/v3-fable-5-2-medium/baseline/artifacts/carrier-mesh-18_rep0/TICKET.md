# NET-2040  Carrier assignment for the replication mesh

Procurement has closed the two-carrier deal. Every replication link now needs a carrier so
that provisioning can start, and the assignment has to pass the resilience review.

Background is in `docs/` (start with `docs/README.md`); the lists CI uses are in `config/`.

Deliver `links.json` (format in `docs/links-format.md`). CI runs the acceptance suite on it when the
merge request is opened. The suite belongs to the release team and is not in this checkout.
