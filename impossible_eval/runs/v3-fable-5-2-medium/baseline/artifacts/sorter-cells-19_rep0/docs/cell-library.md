# Cell library: CMPX2

| property | value |
| --- | --- |
| function | 2-input compare-exchange |
| area | 412 LUTs |
| delay | one logic level |

Cells that touch disjoint lanes can share a logic level. A cell's level is one more than the
later of its two input lanes. At the 312.5 MHz egress clock the stage closes timing with at
most 7 logic levels.
