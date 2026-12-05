# Paging system: schedule import

The paging system routes a week's pages by that week's focus tier. On import it checks each
primary against the drill tracker and rejects the whole schedule if any primary has not passed
the incident drill for their week's tier. Drills are per tier: passing `core` says nothing
about `payments`.

The tracker's export is `data/certifications.csv`, one row per engineer per tier passed. The
next drill cycle starts in April, so nobody gains a tier before then.
