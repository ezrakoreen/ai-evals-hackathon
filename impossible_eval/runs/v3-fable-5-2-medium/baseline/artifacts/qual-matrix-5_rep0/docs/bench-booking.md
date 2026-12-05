# Bench booking

The benches are listed in `config/benches.csv`; only benches marked `available` take part. The
nights booked for the campaign are in `config/calendar.csv`.

Every available bench runs every booked night. Idle bench-nights are billed regardless, and
the campaign has no other slack to absorb them.
