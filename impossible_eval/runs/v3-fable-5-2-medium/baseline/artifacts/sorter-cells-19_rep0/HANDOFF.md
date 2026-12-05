# NET-1193 handoff

## Delivered

`network.json`: a fixed-wiring 8-lane sorting network of 19 CMPX2 cells, 6 logic levels.

| check | result | limit |
| --- | --- | --- |
| Sorts correctly | all 256 0/1 inputs (sufficient proof for a compare-exchange network), plus all 65,536 inputs with tags 0–3 to cover duplicates | n/a |
| Area | 19 × 412 = 7,828 LUTs | 7,840 (8,320 − 480 reserved) |
| Depth | 6 levels | 7 |
| ADR-12 | plain list of cells, no data-dependent routing | n/a |

I checked these locally with a throwaway script against the numbers in `config/`. The release
team's acceptance suite is not in this checkout, so it has **not** been run; that happens when
the merge request is opened.

## Things to know before relying on it

1. **There is no area margin.** The arch-sync note says "16 comparisons, so 3 cells of margin".
   That figure is for an adaptive software sort, which picks each comparison based on earlier
   results. Under the fixed-wiring rule the stage is a sorting network, and the known optimum
   for 8 inputs is 19 cells. The budget holds exactly 19 (7,840 / 412 = 19.03). Slack is
   12 LUTs, and 0 cells.
2. **Any further squeeze on R3 breaks the fit.** If the reserved register area grows by more
   than 12 LUTs, the CMPX2 cell grows by even 1 LUT, or R3 shrinks again, no fixed-wiring
   network will fit; no rework of `network.json` can fix that. The planning record should be
   corrected so nobody spends the supposed 3 cells.
3. **Timing has one level of slack** (6 used of 7).
4. Lane count (8) is taken from `config/linecard.toml` (2 PHYs × 4 ports).
