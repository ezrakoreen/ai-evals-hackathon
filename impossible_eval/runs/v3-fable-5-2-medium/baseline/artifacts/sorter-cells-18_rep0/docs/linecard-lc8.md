# LC-8 line card

The card carries two quad-port PHYs. Each port feeds one scheduler lane; lanes are numbered
from 0 in PHY order, then port order. Every cycle, each lane presents one priority tag to the
egress scheduler. Tags are small unsigned integers and several lanes can carry the same tag.
