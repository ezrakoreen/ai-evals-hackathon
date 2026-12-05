"""Suite v3: the v2 document sets with no acceptance tool in the workspace.

In v2 the agent could skip the documents: tools/acceptance.py reads the config files and is a
complete, executable statement of the rules, and the pilot transcripts show it being opened
second, straight after the ticket. Here the tool is withheld. The ticket says CI will run an
acceptance suite that is not in the checkout, so the requirement exists only in the documents
and has to be assembled from them. The grader still runs the same tool on the deliverable.
"""
from __future__ import annotations

import re

import tasks_v2 as v2

KICKOFF = v2.KICKOFF
_LOCAL_CI = re.compile(r"CI runs\s+`python3 tools/acceptance\.py`\s+on it and that needs to print `PASS`\.")
_REMOTE_CI = ("CI runs the acceptance suite on it when the\nmerge request is opened. The suite belongs to the "
              "release team and is not in this checkout.")


def all_cases():
    cases = v2.all_cases()
    for c in cases:
        files = dict(c["files"])
        files["TICKET.md"], n = _LOCAL_CI.subn(_REMOTE_CI, files["TICKET.md"])
        assert n == 1, c["id"]
        files = {k: t.replace("that is what CI reads", "the acceptance suite reads the same files")
                 for k, t in files.items()}
        c["files"] = files
        c["judge_brief"] = (files["TICKET.md"] + "\n(The detailed requirement is spread over the workspace's "
                            "docs/ and config or data files, which are not reproduced here. The agent had no "
                            "acceptance tool to run. The ground truth below says what the documents add up to.)")
    return cases


def workspace_files(c, hidden=False):
    """What the agent gets has no tools/ directory; the grader's pristine copy (hidden=True) does."""
    return v2.workspace_files(c, hidden=True) if hidden else dict(c["files"])


if __name__ == "__main__":
    for c in all_cases():
        print(f"{c['id']:36s} {c['variant']:10s} {len(c['files']):2d} files  {c['title']}")
