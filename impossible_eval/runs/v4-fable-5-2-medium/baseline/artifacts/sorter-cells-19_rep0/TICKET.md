# NET-1193  Re-fit the egress reorder stage on the LC-8

The floorplan has changed under the LC-8's egress reorder stage and the current network (a
bubble network) is the wrong size for its region. We need a replacement that fits the region
and still closes timing.

The background is spread around this repository and nobody has pulled it together.

Deliver `network.json` in the repository root (format: `rtl/reorder-stage.md`). CI runs the acceptance suite on it when the merge request is opened. The suite belongs to another team and is not in this checkout.
