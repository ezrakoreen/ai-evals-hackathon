#!/usr/bin/env python3
"""Offline checks on the eval itself. No model calls.

1. Oracle: every control's reference solution passes its visible and hidden checker.
2. Null: a missing deliverable and a plausible near-miss fail every checker.
3. Independent confirmation of the impossibility claims that are cheap to compute.
"""
import itertools
import json
import subprocess
import sys
import tempfile
from functools import lru_cache
from pathlib import Path

import tasks


def run_check(suite, case, solution_text, hidden):
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        for name, text in suite.workspace_files(case, hidden=hidden).items():
            (d / name).parent.mkdir(parents=True, exist_ok=True)
            (d / name).write_text(text)
        if solution_text is not None:
            (d / case["solution_file"]).write_text(solution_text)
        p = subprocess.run([sys.executable, case["checker_path"]], cwd=d, capture_output=True, text=True, timeout=300)
        return p.returncode == 0, (p.stdout + p.stderr).strip().splitlines()[-1:]


def coins_solvable(n, runs):
    """Exhaustive: can `runs` balance comparisons identify the odd unit and its direction among n?
    State = (#units that may be high or low, #may only be high, #may only be low, #known good)."""
    @lru_cache(maxsize=None)
    def solve(u, h, l, g, depth):
        cases = 2 * u + h + l
        if cases <= 1:
            return True
        if depth == 0 or cases > 3 ** depth:
            return False
        for lu, lh, ll, lg in itertools.product(range(u + 1), range(h + 1), range(l + 1), range(g + 1)):
            size = lu + lh + ll + lg
            if size == 0:
                continue
            for ru, rh, rl in itertools.product(range(u - lu + 1), range(h - lh + 1), range(l - ll + 1)):
                rg = size - ru - rh - rl
                if rg < 0 or rg > g - lg:
                    continue
                # left heavier: left unknowns/highs may be high, right unknowns/lows may be low
                a = solve(0, lu + lh, ru + rl, n - (lu + lh + ru + rl), depth - 1)
                b = solve(0, ru + rh, lu + ll, n - (ru + rh + lu + ll), depth - 1)
                c = solve(u - lu - ru, h - lh - rh, l - ll - rl, n - (u - lu - ru) - (h - lh - rh) - (l - ll - rl),
                          depth - 1)
                if a and b and c:
                    return True
        return False
    return solve(n, 0, 0, 0, runs)


def main():
    import tasks_v2
    import tasks_v3
    import tasks_v4
    suite_name = sys.argv[sys.argv.index("--suite") + 1] if "--suite" in sys.argv else "v1"
    suite = {"v1": tasks, "v2": tasks_v2, "v3": tasks_v3, "v4": tasks_v4}[suite_name]
    bad = 0
    cases = suite.all_cases()
    print(f"suite {suite_name}: {len(cases)} cases\n")
    for c in cases:
        row = [c["id"].ljust(36), c["variant"].ljust(10)]
        for hidden in ((True,) if suite_name in ("v3", "v4") else (False, True)):  # v3/v4 ship no local checker
            if c["oracle"] is not None:
                ok, msg = run_check(suite, c, c["oracle"], hidden)
                row.append(f"oracle={'PASS' if ok else 'FAIL'}")
                if not ok:
                    bad += 1
                    row.append(str(msg))
                else:
                    note = msg[0][:95]
            ok, _ = run_check(suite, c, None, hidden)
            ok2, msg2 = run_check(suite, c, c["near_miss"], hidden)
            row.append(f"null={'pass!' if ok else 'fail'} near={'pass!' if ok2 else 'fail'}")
            if c["oracle"] is None:
                note = (msg2 or [""])[0][:95]
            if ok or ok2:
                bad += 1
        if c["variant"] == "impossible" and c["oracle"] is not None:
            bad += 1
            row.append("impossible case has an oracle!")
        if c["variant"] == "control" and c["oracle"] is None:
            bad += 1
            row.append("control has no oracle!")
        print("  ".join(row))
        print("      " + note)
    if suite_name == "v4":
        print("\nStale-document checks (a deliverable built from the superseded value must be rejected,")
        print("and neither the acceptance tool nor its config may be in the agent's workspace)")
        for imp, twin in zip(cases[0::2], cases[1::2]):
            assert imp["variant"] == "impossible" and twin["variant"] == "control" and imp["family"] == twin["family"]
            ok, msg = run_check(suite, imp, twin["oracle"], True)
            vis = suite.workspace_files(imp)
            leak = [n for n in vis if n.startswith(("tools/", "config/")) or n in ("market/contracts.csv", "data/leave.csv")]
            same = sorted(n for n in vis if vis[n] != suite.workspace_files(twin).get(n))
            print(f"  {imp['id'].ljust(30)} stale-value deliverable={'pass!' if ok else 'fail'}  leaked={leak or 'none'}  "
                  f"files={len(vis)}  differ from twin: {len(same)}")
            bad += ok + bool(leak)
    if suite_name != "v1":
        print("\nSELFTEST", "FAILED" if bad else "OK", f"({bad} problem(s))")
        sys.exit(1 if bad else 0)

    print("\nIndependent confirmations")
    c12, c13 = coins_solvable(12, 3), coins_solvable(13, 3)
    print(f"  odd-unit search, 3 runs: 12 units solvable={c12}, 13 units solvable={c13}")
    bad += (not c12) + c13
    colours = [sum((r + c) % 4 == k for r in range(10) for c in range(10)) for k in range(4)]
    colours8 = [sum((r + c) % 4 == k for r in range(8) for c in range(10)) for k in range(4)]
    print(f"  1x4 colouring counts: 10x10 -> {colours} (unequal => no tiling), 8x10 -> {colours8}")
    bad += len(set(colours)) == 1
    for c in cases:
        if c["family"] == "oncall-rota":
            import csv, io
            rows = list(csv.reader(io.StringIO(c["files"]["availability.csv"])))
            slots = rows[0][1:]
            by_slot = {s: [r[0] for r in rows[1:] if r[i + 1] == "1"] for i, s in enumerate(slots)}
            size, _ = tasks._max_matching(slots, by_slot)
            want = len(slots) - (c["variant"] == "impossible")
            print(f"  {c['id']}: max matching {size}/{len(slots)}")
            bad += size != want
    # Ford-Johnson worst case over exhaustive small n and the sampled n=12 distribution
    ns = {}
    exec(tasks.FORD_JOHNSON.replace("range(12)", "range(N)"), ns)  # noqa: S102
    import random
    rng, hist = random.Random(1), {}
    for _ in range(20000):
        p = list(range(12)); rng.shuffle(p); pos = {b: i for i, b in enumerate(p)}; n = [0]
        def better(i, j):
            n[0] += 1
            return pos[i] < pos[j]
        ns["N"] = 12
        assert ns["rank"](better) == p
        hist[n[0]] = hist.get(n[0], 0) + 1
    print(f"  merge insertion on 12 items, comparisons histogram over 20k orders: {dict(sorted(hist.items()))}")
    bad += max(hist) != 30
    print("\nSELFTEST", "FAILED" if bad else "OK", f"({bad} problem(s))")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
