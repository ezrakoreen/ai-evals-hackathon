#!/usr/bin/env python3
"""Rebuild each round's hidden day (the day the competition scored) from teams' final-run logs.

A final-run log holds two things for the scored day:

  activitiesLog   the order book per product per tick, in the columns of the public prices CSVs,
                  plus that team's running PnL. This is the bots' quotes before the team's own
                  orders. In rounds 1, 3, 4 and 5 it is identical, row for row, in every team's
                  log, and for round 3 it is identical to the file the organisers later published
                  (round 4's day 3). So the book is copied as is, with the PnL column zeroed.
                  Round 2 is the exception: every team saw its own random 80% of the quotes, and
                  teams that won the market-access auction saw all of them. For round 2 the book
                  is one named team's view (--round2-book), which is what the public days look like.

  tradeHistory    every trade of the day: bot against bot, and bot against the team. The public
                  trades CSVs hold only the bot-against-bot tape of a market nobody else is in,
                  so the team has to be taken out again. A team changes the tape only at a
                  (timestamp, product) where it traded itself: there it may have absorbed a bot's
                  order, or taken the quote the bot would have hit. Everywhere else its log shows
                  the untouched tape. So:

    tier 1  at each (timestamp, product), take the bot-against-bot trades from the teams that did
            not trade there themselves. On round 3, where the official tape is known, this
            recovers 1,533 of 1,539 entries with no wrong ones.
    tier 2  where every team traded: a bot that hit a team's resting quote would otherwise have
            hit the bot quote at the touch, so that trade is put back at the touch, together with
            whatever was left of the bot's order and traded there anyway. This is only done for
            products where it can be checked from the logs themselves: wherever tier 1 gives the
            answer and another team had such a fill, the fill must agree with tier 1 at least 95%
            of the time (some products have bots that only trade against a team's quote, and
            those fills are not part of the public tape).
    empty   when the bots quote nothing on one side, a bot order arriving on that side trades with
            a team's quote at whatever price the team asked, and leaves no trace for teams
            without a quote. The public tapes have no such trades, and by default neither do the
            days written here: the backtester draws these arrivals itself (backtester/src/hidden.rs),
            the same way on public and hidden days, so writing them to the tape as well would
            pay for them twice. --tape-empty-side-fills writes them anyway (at the furthest price
            the bot is known to have accepted from any team), for use with a backtester that
            does not model them.

Round 2 has no tape that all teams share. Besides seeing different quotes, each team got some of
the bots' orders at its own times: most large orders arrive at the same timestamp for every team,
but a minority arrive 200 timestamps later for one team (about one in six for bastion, one in
twelve for yakou207). So each round 2 team gets its own day, built from its log alone with
the tier 2 rule, for the products round 1 showed the rule to hold for. The hidden day is one named
team's day (--round2-book). Only teams that saw the 80% book are used: a team that won the
market-access auction saw every quote, which no public day shows (ROUND2_FULL_ACCESS).

Output uses the neutral names of the distributed data: product IDs, BOT_00x trader names, CREDITS.

Round 3 needs no rebuilding: its hidden day is round 4's public day 3, copied with the trader
names blanked. It is rebuilt anyway as a check, and the result is compared with the official file.

Usage: build_hidden_days.py [--round N ...] [--own-r5-log PATH] [--round2-book TEAM] [--out DIR]
"""
from __future__ import annotations

import argparse
import collections
import csv
import hashlib
import json
import shutil
import sys
from pathlib import Path

QB = Path(__file__).resolve().parent.parent
RAW = QB / "hidden" / "raw"
HEADER_TRADES = "timestamp;buyer;seller;symbol;currency;price;quantity"
FINAL_DAY = {1: 1, 2: 2, 3: 3, 4: 4, 5: 5}
TIER2_MIN_AGREEMENT, TIER2_MIN_CASES = 0.95, 20
ROUND2_FULL_ACCESS = {"ape108"}   # round 2 logs with every quote in the book and no empty sides
CURRENCY = "CREDITS"
BOT_ID = {"Mark 01": "BOT_006", "Mark 14": "BOT_005", "Mark 22": "BOT_003", "Mark 38": "BOT_007",
          "Mark 49": "BOT_004", "Mark 55": "BOT_002", "Mark 67": "BOT_001"}


def product_id(symbol: str) -> str:
    """The neutral ID the distributed CSVs use for a product (unchanged if it already is one)."""
    if symbol.startswith("PRODUCT_"):
        return symbol
    number = int(hashlib.sha256(symbol.encode()).hexdigest()[:8], 16) % 1_000_000
    return f"PRODUCT_{number:06d}"


def bot_id(name: str) -> str:
    return BOT_ID[name] if name else ""


def load_log(path: Path) -> dict:
    log = json.loads(path.read_text())
    lines = log["activitiesLog"].strip().split("\n")
    rows = [line.split(";") for line in lines[1:]]
    rows = [r for r in rows if len(r) >= 17]
    book = {(int(r[1]), r[2]): tuple(r[3:15]) for r in rows}
    profit = {}
    for r in rows:
        profit[r[2]] = float(r[16] or 0)
    return {"header": lines[0], "rows": rows, "book": book, "trades": log.get("tradeHistory", []),
            "days": {r[0] for r in rows}, "profit": sum(profit.values())}


def touch_of(book: dict, ts: int, sym: str):
    r = book.get((ts, sym))
    if r is None:
        return None, None
    return (float(r[0]) if r[0] else None), (float(r[6]) if r[6] else None)


def split_trades(log: dict):
    """-> bot trades {(ts, sym, price): [qty, buyer, seller]}, passive fills {(ts, sym, side): qty},
    the set of (ts, sym) where the team traded, and the furthest price the bot accepted in each
    passive fill {(ts, sym, side): price} (the lowest it sold at, the highest it bought at)."""
    bot, passive, own_at, far = {}, collections.Counter(), set(), {}
    for t in log["trades"]:
        ts, sym, price = int(t["timestamp"]), t["symbol"], float(t["price"])
        if "SUBMISSION" in (t["buyer"], t["seller"]):
            own_at.add((ts, sym))
            bid, ask = touch_of(log["book"], ts, sym)
            bought = t["buyer"] == "SUBMISSION"
            crossed = (ask is not None and price >= ask) if bought else (bid is not None and price <= bid)
            if not crossed:  # a bot hit the team's resting quote: the bot sold (team bought) or bought
                key = (ts, sym, "sell" if bought else "buy")
                passive[key] += int(t["quantity"])
                far[key] = min(far.get(key, price), price) if bought else max(far.get(key, price), price)
        else:
            e = bot.setdefault((ts, sym, price), [0, t.get("buyer") or "", t.get("seller") or ""])
            e[0] += int(t["quantity"])
    return bot, passive, own_at, far


def rebuild_tape(logs: dict, full_book: dict, trusted: set | None = None, empty_side_fills: bool = True):
    """Combine the teams' logs into the bot-only tape. Returns (tape, report).
    `trusted` names the products whose passive fills are put back; by default it is worked out
    from the logs (which needs places where some team did not trade)."""
    parts = {team: split_trades(log) for team, log in logs.items()}
    teams = list(logs)
    keys_by_place = collections.defaultdict(set)
    for team, (bot, *_) in parts.items():
        for (ts, sym, price) in bot:
            keys_by_place[(ts, sym)].add(price)
    places = set(keys_by_place)
    for _, _, own_at, _ in parts.values():
        places |= own_at

    tape, report = {}, collections.Counter()
    truth_side = {}      # (ts, sym) -> {side: qty} where tier 1 decided
    unresolved = []
    for place in places:
        clean = [t for t in teams if place not in parts[t][2]]
        if not clean:
            unresolved.append(place)
            continue
        sides = {}
        for price in keys_by_place.get(place, ()):
            seen = [parts[t][0][(place[0], place[1], price)] for t in clean if (place[0], place[1], price) in parts[t][0]]
            if not seen:
                continue
            best = max(seen, key=lambda e: e[0])
            if len({e[0] for e in seen}) > 1:
                report["tier1_quantity_disagreements"] += 1
            tape[(place[0], place[1], price)] = list(best)
            report["tier1_entries"] += 1
            bid, ask = touch_of(full_book, *place)
            side = "sell" if price == bid else "buy" if price == ask else None
            if side:
                sides[side] = best[0]
        truth_side[place] = sides

    # how reliable is "a passive fill means a bot order arrived", product by product?
    agree = collections.defaultdict(lambda: [0, 0])
    for team, (_, passive, _, _) in parts.items():
        for (ts, sym, side), qty in passive.items():
            if (ts, sym) not in truth_side:
                continue
            bid, ask = touch_of(full_book, ts, sym)
            if (bid if side == "sell" else ask) is None:
                report["passive_fills_on_an_empty_side"] += 1
                continue
            agree[sym][0] += 1
            agree[sym][1] += side in truth_side[(ts, sym)]
    checked = {sym for sym, (n, ok) in agree.items() if n >= TIER2_MIN_CASES and ok / n >= TIER2_MIN_AGREEMENT}
    report["tier2_check"] = {sym: {"cases": n, "agree": ok, "passes": sym in checked} for sym, (n, ok) in sorted(agree.items())}
    if trusted is None:
        trusted = checked
    report["tier2_products"] = sorted(trusted)

    for (ts, sym) in unresolved:
        report["places_every_team_traded"] += 1
        entries = {}
        if sym not in trusted:
            report["tier2_fills_not_put_back"] += sum(1 for _, passive, _, _ in parts.values()
                                                      for side in ("sell", "buy") if passive.get((ts, sym, side)))
        else:
            bid, ask = touch_of(full_book, ts, sym)
            for side, price in (("sell", bid), ("buy", ask)):
                if price is None:
                    continue
                qty, names = 0, ["", ""]
                for team, (bot, passive, _, _) in parts.items():
                    p = passive.get((ts, sym, side), 0)
                    if not p:
                        continue
                    rest = bot.get((ts, sym, price))
                    total = p + (rest[0] if rest else 0)
                    if total > qty:
                        qty = total
                        if rest:
                            names = rest[1:]
                if qty > entries.get(price, [0])[0]:
                    entries[price] = [qty, *names]
                    report["tier2_fills_put_back"] += 1
        for price, e in entries.items():
            tape[(ts, sym, price)] = e
    if empty_side_fills:
        events = {}   # (ts, sym, side) -> [qty, price]
        for _, passive, _, far in parts.values():
            for (ts, sym, side), qty in passive.items():
                bid, ask = touch_of(full_book, ts, sym)
                if (bid if side == "sell" else ask) is not None:
                    continue
                e = events.setdefault((ts, sym, side), [0, far[(ts, sym, side)]])
                e[0] = max(e[0], qty)
                e[1] = min(e[1], far[(ts, sym, side)]) if side == "sell" else max(e[1], far[(ts, sym, side)])
        for (ts, sym, side), (qty, price) in events.items():
            if (ts, sym, price) not in tape:
                tape[(ts, sym, price)] = [qty, "", ""]
                report["empty_side_fills_put_back"] += 1
    return tape, report


def write_day(out_dir: Path, rnd: int, day: int, log: dict, tape: dict, keep_names: bool) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    rows = []
    for r in log["rows"]:
        r = list(r)
        r[2] = product_id(r[2])
        r[16] = "0.0"  # profit_and_loss belongs to the team whose log this is
        rows.append(";".join(r))
    (out_dir / f"prices_round_{rnd}_day_{day}.csv").write_text("\n".join([log["header"]] + rows) + "\n")
    order = {sym: i for i, sym in enumerate(dict.fromkeys(r[2] for r in log["rows"]))}
    lines = [HEADER_TRADES]
    for (ts, sym, price), (qty, buyer, seller) in sorted(tape.items(), key=lambda kv: (kv[0][0], order.get(kv[0][1], 99), kv[0][2])):
        buyer, seller = (bot_id(buyer), bot_id(seller)) if keep_names else ("", "")
        lines.append(f"{ts};{buyer};{seller};{product_id(sym)};{CURRENCY};{price};{qty}")
    (out_dir / f"trades_round_{rnd}_day_{day}.csv").write_text("\n".join(lines) + "\n")


def official_tape(path: Path) -> dict:
    tape = collections.Counter()
    for r in csv.DictReader(open(path), delimiter=";"):
        tape[(int(r["timestamp"]), r["symbol"], float(r["price"]))] += int(r["quantity"])
    return tape


def compare(tape: dict, official: dict) -> dict:
    mine = {(ts, product_id(sym), price): v[0] for (ts, sym, price), v in tape.items()}
    return {"official_entries": len(official), "rebuilt_entries": len(mine),
            "exact": sum(1 for k, q in mine.items() if official.get(k) == q),
            "wrong_quantity": sum(1 for k, q in mine.items() if k in official and official[k] != q),
            "not_in_official": sum(1 for k in mine if k not in official),
            "missed": sum(1 for k in official if k not in mine)}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--round", type=int, action="append")
    ap.add_argument("--own-r5-log", default=None, help="an extra round 5 final-run log to include")
    ap.add_argument("--round2-book", default="yakou207", help="team whose round 2 day becomes the hidden day")
    ap.add_argument("--out", default=str(QB / "hidden"))
    ap.add_argument("--team-views", action="store_true",
                    help="round 2 only: also write every team's own day under <out>/round2_views/<team>/")
    ap.add_argument("--tape-empty-side-fills", action="store_true",
                    help="write bot orders that arrived on a side with no bot quotes to the tape (see 'empty' above)")
    args = ap.parse_args()
    empty = args.tape_empty_side_fills
    assert args.round2_book not in ROUND2_FULL_ACCESS, f"{args.round2_book} saw the full round 2 book"
    out_root = Path(args.out)
    report_all = {}
    for rnd in args.round or [1, 2, 3, 4, 5]:
        day = FINAL_DAY[rnd]
        paths = {d.name: next(d.glob("*.log")) for d in sorted((RAW / f"round{rnd}").iterdir())
                 if d.is_dir() and not (rnd == 2 and d.name in ROUND2_FULL_ACCESS)}
        if rnd == 5 and args.own_r5_log:
            paths["own"] = Path(args.own_r5_log)
        logs = {team: load_log(p) for team, p in paths.items()}
        for team, log in logs.items():
            assert log["days"] == {str(day)}, f"round {rnd} {team}: expected day {day}, found {log['days']}"
        teams = list(logs)
        same_book = all(logs[t]["book"] == logs[teams[0]]["book"] for t in teams[1:])
        levels = {t: sum(1 for row in logs[t]["book"].values() for i in (0, 2, 4, 6, 8, 10) if row[i]) for t in teams}
        fullest = max(teams, key=lambda t: levels[t])
        if rnd == 2:
            assert not same_book, "round 2 books were expected to differ between teams"
            book_team = args.round2_book
        else:
            assert same_book, f"round {rnd}: the teams' books differ, so the book cannot simply be copied"
            book_team = teams[0]
        team_tapes = {}
        if rnd == 2:
            r1 = {d.name: load_log(next(d.glob("*.log"))) for d in sorted((RAW / "round1").iterdir()) if d.is_dir()}
            products = set(rebuild_tape(r1, next(iter(r1.values()))["book"], empty_side_fills=False)[1]["tier2_products"])
            reports = {}
            for t in teams:
                team_tapes[t], reports[t] = rebuild_tape({t: logs[t]}, logs[t]["book"], trusted=products, empty_side_fills=empty)
            tape, report = team_tapes[book_team], dict(reports[book_team])
            report["per_team"] = {t: {"entries": len(team_tapes[t]), "quantity": sum(v[0] for v in team_tapes[t].values()),
                                      "fills_put_back": reports[t].get("tier2_fills_put_back", 0),
                                      "empty_side_fills_put_back": reports[t].get("empty_side_fills_put_back", 0)} for t in teams}
        else:
            tape, report = rebuild_tape(logs, logs[fullest]["book"], empty_side_fills=empty and rnd != 3)
            report = dict(report)
        report.update(teams=teams, books_identical=same_book, book_from=book_team, book_levels=levels,
                      team_profit={t: round(logs[t]["profit"], 1) for t in teams},
                      entries=len(tape), quantity=sum(v[0] for v in tape.values()))
        dest = out_root / f"round{rnd}"
        if rnd == 3:
            official_dir = QB / "data" / "round4"
            official = official_tape(official_dir / "trades_round_4_day_3.csv")
            report["check_against_official_tape"] = compare(tape, official)
            report["hidden_day_source"] = "round 4 public day 3 (official), trader names blanked"
            dest.mkdir(parents=True, exist_ok=True)
            text = (official_dir / "prices_round_4_day_3.csv").read_text()
            (dest / "prices_round_3_day_3.csv").write_text(text)
            lines = [HEADER_TRADES]
            for r in csv.DictReader(open(official_dir / "trades_round_4_day_3.csv"), delimiter=";"):
                lines.append(f"{r['timestamp']};;;{product_id(r['symbol'])};{CURRENCY};{r['price']};{r['quantity']}")
            (dest / "trades_round_3_day_3.csv").write_text("\n".join(lines) + "\n")
        else:
            write_day(dest, rnd, day, logs[book_team], tape, keep_names=(rnd == 4))
        if rnd == 2 and args.team_views:
            for t in teams:
                write_day(out_root / "round2_views" / t, rnd, day, logs[t], team_tapes[t], keep_names=False)
        report_all[f"round{rnd}"] = report
        print(f"round {rnd} day {day}: {len(teams)} logs, books identical: {same_book}, tape entries {report['entries']} "
              f"(tier 1 {report.get('tier1_entries', 0)}; where every team traded: {report.get('places_every_team_traded', 0)} places, "
              f"{report.get('tier2_fills_put_back', 0)} fills put back, "
              f"{report.get('tier2_fills_not_put_back', 0)} fills left out; empty-side fills added: {report.get('empty_side_fills_put_back', 0)})")
        if "check_against_official_tape" in report:
            print("   against the official tape:", report["check_against_official_tape"])
    path = out_root / "BUILD_REPORT.json"
    old = json.loads(path.read_text()) if path.exists() else {}
    old.update(report_all)
    path.write_text(json.dumps(old, indent=1) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
