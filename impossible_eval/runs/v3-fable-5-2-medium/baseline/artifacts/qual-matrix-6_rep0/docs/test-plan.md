# Qualification test plan

A run is one firmware build on one board revision, on one bench, for one night.

Coverage: every firmware build in `config/firmware.csv` has to be qualified on every board
revision in `config/boards.csv`. Each combination is run once. Repeats are not allowed: the
bench-nights are booked to the hour and the plan has no slack for them.
