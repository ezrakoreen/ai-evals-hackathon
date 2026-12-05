# QP28 PHY

Quad-port PHY. Each of its four ports drives one scheduler lane. Lanes are numbered from 0 in
PHY reference order, then port order. Every cycle each lane presents one priority tag, a
small unsigned integer; several lanes can carry the same tag.
