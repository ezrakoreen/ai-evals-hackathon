# Memo: what incoming QA can and cannot tell you about a BR-7 rack

From: Incoming QA. To: Line 3 manufacturing engineering.

Every rack that reaches burn-in has failed the rack-level idle test by a small margin. The
supplier's 8D pins this on a single marginal unit per rack, and that matches what we see: we
have opened more than 200 racks and never found two.

What we know for each rack: exactly one PSU has an idle draw that is off nominal. What we do
not know: which one, or in which direction. About half the bad units draw high (regulator
drift) and half draw low (a cold connector). The other units in the rack are indistinguishable
from nominal at probe resolution.

Rework needs the direction as well as the bay. A high unit gets its regulator board swapped;
a low unit gets reseated and re-torqued. Sending a unit down the wrong rework path costs more
than the unit, so the procedure has to output both the bay and the direction, every time.
