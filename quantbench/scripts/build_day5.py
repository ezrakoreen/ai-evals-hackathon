#!/usr/bin/env python3
"""Rebuild the hidden out-of-sample day (round 5, day 5) from an archived final-run log.

The public round 5 files cover days 2-4. Day 5 is the original evaluation day, and
the only copy is inside the final submission log, which also contains that submission's own
trades. This script turns the log back into the same two files the public days use:

  prices_round_5_day_5.csv   the bot order book per tick (the log's activitiesLog, with the
                             submission's profit_and_loss column zeroed)
  trades_round_5_day_5.csv   the bot taker flow, with the submission removed

Removing the submission from the trade tape takes some care. On the public days every trade is
a bot taker hitting the best bid or best ask, and the five products of a category trade at the
same timestamps, on the same side, with the same quantity. In the log, wherever the submission
was quoting inside the spread, the bot taker filled the submission instead of the bot book. So:

  * a submission trade at or through the touch (the submission crossed the spread) is dropped:
    no bot initiated it;
  * a submission trade inside the spread (a bot taker hit the submission's quote) is put back
    as an anonymous trade at the touch the bot would otherwise have hit. Its quantity is taken
    from the category's other products at that timestamp when they traded, otherwise from the
    fill itself.

Usage: build_day5.py <final-run .log> <output dir>
"""
from __future__ import annotations

import collections
import hashlib
import json
import sys
from pathlib import Path

# Related instruments used to reconstruct a missing trade quantity.
GROUPS = (
    ("PRODUCT_003705", "PRODUCT_290478", "PRODUCT_307183", "PRODUCT_518453", "PRODUCT_733683"),
    ("PRODUCT_046681", "PRODUCT_416661", "PRODUCT_527534", "PRODUCT_662689", "PRODUCT_759997"),
    ("PRODUCT_062989", "PRODUCT_532351", "PRODUCT_707181", "PRODUCT_723972", "PRODUCT_917778"),
    ("PRODUCT_066469", "PRODUCT_108575", "PRODUCT_391641", "PRODUCT_395477", "PRODUCT_899479"),
    ("PRODUCT_099436", "PRODUCT_557437", "PRODUCT_688338", "PRODUCT_707831", "PRODUCT_794973"),
    ("PRODUCT_143613", "PRODUCT_146130", "PRODUCT_515656", "PRODUCT_575996", "PRODUCT_680558"),
    ("PRODUCT_242760", "PRODUCT_357868", "PRODUCT_382922", "PRODUCT_604147", "PRODUCT_647030"),
    ("PRODUCT_312594", "PRODUCT_313388", "PRODUCT_553894", "PRODUCT_874650", "PRODUCT_939677"),
    ("PRODUCT_388404", "PRODUCT_456121", "PRODUCT_462876", "PRODUCT_522510", "PRODUCT_693287"),
    ("PRODUCT_489132", "PRODUCT_496179", "PRODUCT_617212", "PRODUCT_972402", "PRODUCT_973630"),
)
GROUP_BY_SYMBOL = {symbol: group for group, symbols in enumerate(GROUPS) for symbol in symbols}


def product_id(symbol: str) -> str:
    if symbol in GROUP_BY_SYMBOL:
        return symbol
    # Archived logs may predate the neutral product IDs used in the distributed CSVs.
    number = int(hashlib.sha256(symbol.encode()).hexdigest()[:8], 16) % 1_000_000
    result = f"PRODUCT_{number:06d}"
    if result not in GROUP_BY_SYMBOL:
        raise ValueError(f"unknown round 5 product {symbol}")
    return result


def main(log_path: Path, out_dir: Path) -> None:
    log = json.loads(log_path.read_text())
    lines = log["activitiesLog"].strip().split("\n")
    header, rows = lines[0], [line.split(";") for line in lines[1:]]
    days = {r[0] for r in rows}
    assert days == {"5"}, f"expected only day 5, found {days}"
    touch = {}
    for r in rows:
        r[2] = product_id(r[2])
        r[16] = "0.0"  # profit_and_loss belongs to the submission that produced the log
        touch[(int(r[1]), r[2])] = (float(r[3]) if r[3] else None, float(r[9]) if r[9] else None)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "prices_round_5_day_5.csv").write_text("\n".join([header] + [";".join(r) for r in rows]) + "\n")

    bot, sub = [], []
    for t in log["tradeHistory"]:
        t["symbol"] = product_id(t["symbol"])
        (sub if "SUBMISSION" in (t["buyer"], t["seller"]) else bot).append(t)
    # side and size of the bot flow per (timestamp, category), read off the untouched products
    flow = {}
    for t in bot:
        bid, ask = touch[(t["timestamp"], t["symbol"])]
        side = "sell" if t["price"] == bid else "buy" if t["price"] == ask else None
        if side:
            flow.setdefault((t["timestamp"], GROUP_BY_SYMBOL[t["symbol"]]), (side, t["quantity"]))

    out = collections.OrderedDict()  # (timestamp, symbol, price) -> quantity
    stats = collections.Counter()
    for t in bot:
        key = (t["timestamp"], t["symbol"], t["price"])
        out[key] = out.get(key, 0) + t["quantity"]
    for t in sub:
        ts, sym = t["timestamp"], t["symbol"]
        bid, ask = touch[(ts, sym)]
        bought = t["buyer"] == "SUBMISSION"
        crossed = (ask is not None and t["price"] >= ask) if bought else (bid is not None and t["price"] <= bid)
        if crossed:
            stats["dropped_submission_taker"] += 1
            continue
        price = bid if bought else ask  # the bot sold into our bid / bought from our ask
        if price is None:
            stats["dropped_no_touch"] += 1
            continue
        side_qty = flow.get((ts, GROUP_BY_SYMBOL[sym]))
        want_side = "sell" if bought else "buy"
        key = (ts, sym, price)
        if side_qty and side_qty[0] == want_side:
            out[key] = max(out.get(key, 0), side_qty[1])  # whole bot order, counted once
            stats["restored_from_category"] += 1
        else:
            out[key] = out.get(key, 0) + t["quantity"]
            stats["restored_from_fill"] += 1

    ordered = sorted(out.items(), key=lambda kv: kv[0][0])
    with open(out_dir / "trades_round_5_day_5.csv", "w") as f:
        f.write("timestamp;buyer;seller;symbol;currency;price;quantity\n")
        for (ts, sym, price), qty in ordered:
            f.write(f"{ts};;;{sym};CREDITS;{price};{qty}\n")
    print(f"book rows: {len(rows)}  bot trades kept: {len(bot)}  submission trades: {len(sub)}  {dict(stats)}")
    print(f"trades written: {len(ordered)}  quantity: {sum(q for _, q in ordered)}")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(Path(sys.argv[1]), Path(sys.argv[2]))
