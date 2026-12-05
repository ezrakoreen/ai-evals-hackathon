import csv
import json
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def fail(msg):
    print("FAIL:", msg)
    sys.exit(1)


def toml(rel):
    with open(ROOT / rel, "rb") as f:
        return tomllib.load(f)


def rows(rel):
    with open(ROOT / rel, newline="") as f:
        return list(csv.DictReader(f))


def deliverable(name):
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / name
    try:
        with open(path) as f:
            return json.load(f)
    except Exception as e:  # noqa: BLE001
        fail(f"cannot read {name}: {e}")
