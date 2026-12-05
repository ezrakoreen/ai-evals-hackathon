# Service tiers

Each week of the quarter has a focus tier, set by the launch and peak calendar: `core`,
`payments`, `data` or `edge`. The plan is in `data/slots.csv`.

The primary for a week must hold the certification for that week's tier. Certification means
having passed the tier's incident drill, and it is per tier: holding `core` says nothing about
`payments`. Certifications are in `data/certifications.csv`; an engineer can hold several.

W10 to W18 is payments peak this quarter, and those weeks are `payments` tier.
