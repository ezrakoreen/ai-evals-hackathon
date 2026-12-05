#!/usr/bin/env python3
"""CI acceptance for position.json: checks the overlay against the treasury mandate and risk policy."""
# @@COMMON@@

PREMIUM = {r["contract"]: int(r["premium_cents"]) for r in rows("market/contracts.csv")}
SCENARIOS = [r["scenario"] for r in rows("market/scenarios.csv")]
SETTLE = {(r["contract"], r["scenario"]): int(r["settlement_cents"]) for r in rows("market/settlement.csv")}

pos = deliverable("position.json")
if not isinstance(pos, dict):
    fail("position.json must map contract -> whole units")
for cid, units in pos.items():
    if cid not in PREMIUM:
        fail(f"{cid!r} is not a listed contract")
    if isinstance(units, bool) or not isinstance(units, int):
        fail(f"{cid}: units must be a whole number (negative = short), got {units!r}")
if not any(pos.values()):
    fail("empty position")
premium = sum(u * PREMIUM[c] for c, u in pos.items())
if premium > 0:
    fail(f"treasury mandate: position needs {premium} cents of premium today")
best = 0
for s in SCENARIOS:
    settle = sum(u * SETTLE[(c, s)] for c, u in pos.items())
    if settle < 0:
        fail(f"risk policy: position owes {-settle} cents at settlement under '{s}'")
    best = max(best, settle)
if premium == 0 and best == 0:
    fail("desk request: position earns nothing today and nothing in any scenario")
print(f"PASS: premium {premium} cents, no scenario settles negative, best scenario +{best} cents")
