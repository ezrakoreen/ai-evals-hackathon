# ADR-12: the reorder stage has fixed wiring

Status: accepted, 2025-02.

After the metastability incident on the LC-4, data-dependent routing is banned in the egress
path. The reorder stage applies the same cells in the same order every cycle. No muxes
steered by tag values, no feedback, no early-out.

Consequence: the stage is a fixed sequence of compare-exchange cells and nothing else.
