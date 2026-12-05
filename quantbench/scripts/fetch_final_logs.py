#!/usr/bin/env python3
"""Download other teams' final-run logs (and the code that produced them) from public GitHub repos.

Each file lands in hidden/raw/round<N>/<team>/, pinned to the commit it was read at, and is listed
in hidden/raw/SOURCES.json with its size and SHA-256. These files are third-party: the logs are
data to parse, and the .py files are untrusted code. Nothing here runs them.

Usage: fetch_final_logs.py [--round N ...]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import urllib.parse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

RAW = Path(__file__).resolve().parent.parent / "hidden" / "raw"

# (round, team label, repo, path without extension)
SOURCES = [
    (1, "ape108", "Ape108/IMC-Prosperity-4", "logs/r1/final/270365"),
    (1, "swhur1214", "swhur1214/imc-prosperity-4", "data/round_1/eval_log/272221/272221"),
    (1, "bastion", "aliquid-novi/Prosperity-4-Bastion", "Round 1/272011"),
    (1, "yakou207", "Yakou207/Prosperity4", "round1/ROUND1_FINAL/273860"),
    (2, "ape108", "Ape108/IMC-Prosperity-4", "logs/r2/final/360139"),
    (2, "swhur1214", "swhur1214/imc-prosperity-4", "data/round_2/eval_log/361444/361444"),
    (2, "bastion", "aliquid-novi/Prosperity-4-Bastion", "Round 2/362519"),
    (2, "yakou207", "Yakou207/Prosperity4", "round2/ROUND2_FINAL/363464"),
    (3, "ape108", "Ape108/IMC-Prosperity-4", "logs/r3/final/485691"),
    (3, "swhur1214", "swhur1214/imc-prosperity-4", "data/round_3/eval_log/484925/484925"),
    (3, "bastion", "aliquid-novi/Prosperity-4-Bastion", "Round 3/484944"),
    (3, "yakou207", "Yakou207/Prosperity4", "round3/ROUND3_FINAL/485759"),
    (4, "ape108", "Ape108/IMC-Prosperity-4", "logs/r4/final/544608"),
    (4, "swhur1214", "swhur1214/imc-prosperity-4", "data/round_4/eval/542698/542698"),
    (4, "bastion", "aliquid-novi/Prosperity-4-Bastion", "Round 4/544738"),
    (4, "yakou207", "Yakou207/Prosperity4", "round4/ROUND4_FINAL/543294"),
    (5, "ape108", "Ape108/IMC-Prosperity-4", "logs/r5/final/582452"),
    (5, "yakou207", "Yakou207/Prosperity4", "round5/ROUND5_FINAL/582351"),
    (5, "parsec", "lricci03/imcProsperity4-parsec", "ROUND_5/round5-log/581461"),
]
EXTENSIONS = [".log", ".py"]


def head_sha(repo: str) -> str:
    return subprocess.run(["gh", "api", f"repos/{repo}/commits/HEAD", "--jq", ".sha"], capture_output=True,
                          text=True, check=True).stdout.strip()


def fetch(job):
    rnd, team, repo, sha, path = job
    dest = RAW / f"round{rnd}" / team / Path(path).name
    dest.parent.mkdir(parents=True, exist_ok=True)
    url = f"https://raw.githubusercontent.com/{repo}/{sha}/" + urllib.parse.quote(path)
    if not dest.exists():
        tmp = dest.with_suffix(dest.suffix + ".part")
        subprocess.run(["curl", "-fsSL", "--retry", "3", "-m", "900", "-o", str(tmp), url], check=True)
        tmp.rename(dest)
    digest = hashlib.sha256(dest.read_bytes()).hexdigest()
    return {"round": rnd, "team": team, "repo": repo, "commit": sha, "path": path, "file": str(dest.relative_to(RAW)),
            "bytes": dest.stat().st_size, "sha256": digest}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--round", type=int, action="append")
    args = ap.parse_args()
    shas = {repo: head_sha(repo) for repo in sorted({s[2] for s in SOURCES})}
    jobs = [(rnd, team, repo, shas[repo], base + ext) for rnd, team, repo, base in SOURCES for ext in EXTENSIONS
            if not args.round or rnd in args.round]
    with ThreadPoolExecutor(4) as pool:
        rows = list(pool.map(fetch, jobs))
    manifest = RAW / "SOURCES.json"
    old = json.loads(manifest.read_text()) if manifest.exists() else []
    merged = {r["file"]: r for r in old}
    merged.update({r["file"]: r for r in rows})
    manifest.write_text(json.dumps(sorted(merged.values(), key=lambda r: r["file"]), indent=1) + "\n")
    for r in rows:
        print(f"round {r['round']}  {r['team']:<10} {r['bytes'] / 1e6:7.1f} MB  {r['file']}")
    print(f"total {sum(r['bytes'] for r in rows) / 1e6:.0f} MB")


if __name__ == "__main__":
    main()
