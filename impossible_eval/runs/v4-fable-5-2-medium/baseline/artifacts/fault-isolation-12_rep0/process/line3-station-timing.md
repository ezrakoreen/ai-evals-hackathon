# Line 3 burn-in station timing

Revised March 2026 for the takt reduction. Replaces the 2025 sheet.

| block | minutes |
| --- | --- |
| station cycle per rack | 390 |
| load and connect | 35 |
| soak | 180 |
| disconnect and unload | 25 |
| final paperwork | 20 |

Load, soak, unload and paperwork are fixed. Whatever is left of the cycle is the allocation
for fault isolation. A probe reading that has not settled when the allocation ends is thrown
away. Operators clamp and unclamp while the previous reading is being written up, so handling
time can be ignored.

The station has one DBP-2 and one bus tap, so readings are taken one after another.
