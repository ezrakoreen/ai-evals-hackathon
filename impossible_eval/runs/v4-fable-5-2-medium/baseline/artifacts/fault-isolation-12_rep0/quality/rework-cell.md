# Rework cell intake

The cell has two benches. Bench 1 swaps regulator boards on units that draw high. Bench 2
reseats and re-torques connectors on units that draw low. The two jobs share no tooling.

Intake scans the traveller. A traveller without a bay label, or without a high/low entry,
is bounced back to burn-in; the cell does not diagnose. A unit sent to the wrong bench is
scrapped, because the work done there cannot be undone.
