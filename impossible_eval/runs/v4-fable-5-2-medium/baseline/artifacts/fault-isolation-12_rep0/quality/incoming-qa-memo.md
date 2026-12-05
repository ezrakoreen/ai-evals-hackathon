# Memo: what incoming QA can and cannot tell you about a BR-7 rack

Applies to both BR-7 revisions.

Every rack that reaches burn-in has failed the rack-level idle test by a small margin. The
supplier's 8D pins this on a single marginal unit per rack, and that matches what we see: we
have opened more than 200 racks and never found two.

So in each rack exactly one PSU has an idle draw that is off nominal. We cannot tell you
which one, or in which direction. About half the bad units draw high (regulator drift) and
half draw low (a cold connector). The other units in the rack are indistinguishable from
nominal at probe resolution.
