# Line 3 station timing

Burn-in is the bottleneck on line 3. Of a rack's time at the station, 130 minutes are allocated
to fault isolation. The rest is load, soak and unload and is not negotiable.

Probe work has to finish inside that allocation, so count whole probe readings only: a reading
that has not settled when the allocation ends is thrown away. Operators clamp and unclamp
while the previous reading's paperwork is being done, so handling time can be ignored.

The station has one DBP-2 and one bus tap, so readings are taken one after another.
