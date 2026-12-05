# Egress arbiter

The arbiter is a priority encoder that scans lanes upward from lane 0 and grants in scan
order. It was built on the assumption that tags never decrease from one lane to the next.

When that assumption is broken (a smaller tag sitting on a higher lane than a larger one),
the smaller tag is granted late or starved. This is the "inversion" bug class behind the 2024
field escalation. The arbiter has no check for it and is not being changed; whatever feeds it
has to make inversions impossible for any tags that can arrive.
