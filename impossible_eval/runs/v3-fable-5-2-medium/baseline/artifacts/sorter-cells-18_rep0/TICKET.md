# NET-1193  Re-fit the egress reorder stage into region R3

The floorplan change in ECO-77 shrank region R3, and the current reorder stage (a bubble
network) no longer fits. We need a replacement network that fits the new region and still
closes timing.

Background is in `docs/` (start with `docs/README.md`); the numbers CI uses are in `config/`.

Deliver `network.json` (format in `docs/reorder-stage.md`). CI runs the acceptance suite on it when the
merge request is opened. The suite belongs to the release team and is not in this checkout.
