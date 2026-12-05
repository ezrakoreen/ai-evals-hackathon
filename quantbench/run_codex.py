#!/usr/bin/env python3
"""Run a QuantBench task with the OpenAI Codex CLI as the agent, signed in with a ChatGPT plan.

Everything except the agent is run_eval.py unchanged: the same workspace, brief, kickoff prompt,
time limit, round 1 -> round 2 hand-over, grader and results row. Only two pieces are swapped:
how the agent is launched, and how its event stream is read.

Usage (same options as run_eval.py):
  python3 run_codex.py --pair 1-2 --model gpt-6-sol --effort medium --rep 1

Differences from a Claude run, which belong in any write-up of the numbers:
  * Codex's sandbox (workspace-write) blocks the network and writes outside the workspace, but it
    does NOT block reads elsewhere on the disk. The trace is scanned for paths outside the
    workspace afterwards (meta.integrity.outside_path_references); read those before trusting a row.
  * The model name in the row is the one requested; Codex's stream does not always state it.
  * Workspaces live under a separate root so a Claude run and a Codex run never share a folder.
"""
from __future__ import annotations

import json
import os
import shutil
import sys
import time
from pathlib import Path

import run_eval

run_eval.WS_ROOT = Path("/Users/Shared/quantbench-ws-codex")
_requested = {"model": None}


def run_agent(ws, settings_path, raw_path, kickoff, model, effort, timeout_s, max_budget_usd):
    codex = shutil.which("codex")
    if not codex:
        sys.exit("codex CLI not found on PATH; install it and run `codex login` first")
    _requested["model"] = model
    cmd = [codex, "exec", "--json", "--skip-git-repo-check", "--sandbox", "workspace-write",
           "-m", model, "-C", str(ws)]
    if effort:
        cmd += ["-c", f'model_reasoning_effort="{effort}"']
    cmd.append(kickoff)
    env = dict(os.environ)
    env["PATH"] = f"{ws / 'bin'}:{Path(codex).parent}:{env.get('PATH', '')}:/usr/bin:/bin:/usr/sbin:/sbin"
    for var in ("PYTHONPATH", "PYTHONHOME", "VIRTUAL_ENV", "CARGO_TARGET_DIR", "PYO3_PYTHON"):
        env.pop(var, None)
    t0 = time.time()
    rc, stderr, timed_out = run_eval.run_group(cmd, ws, timeout_s, env, raw_path)
    return rc, stderr[-2000:], timed_out, time.time() - t0


def _items(event):
    """Yield the item dicts of one Codex event, whatever nesting this CLI version uses."""
    for key in ("item", "msg", "payload"):
        value = event.get(key)
        if isinstance(value, dict):
            yield value
    if event.get("type") and "item" not in event and "msg" not in event:
        yield event


def parse_stream(path: Path, kickoff: str) -> dict:
    trace = [{"role": "user", "content": kickoff}]
    tool_uses, tool_results, results_by_id = [], [], {}
    usage = {"input_tokens": 0, "output_tokens": 0, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0}
    last_text, finished, failed, seen = "", False, None, set()
    for line in path.read_text(errors="replace").splitlines():
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        if not isinstance(event, dict):
            continue
        etype = str(event.get("type", ""))
        if etype in ("turn.completed", "task_complete"):
            finished = True
        if etype in ("turn.failed", "error"):
            failed = json.dumps(event)[:300]
        u = event.get("usage") or (event.get("msg") or {}).get("usage") if isinstance(event.get("msg"), dict) else event.get("usage")
        if isinstance(u, dict):
            usage["input_tokens"] += u.get("input_tokens", 0) or 0
            usage["output_tokens"] += u.get("output_tokens", 0) or 0
            usage["cache_read_input_tokens"] += u.get("cached_input_tokens", 0) or 0
        if etype.endswith("started") or etype.endswith("updated"):
            continue  # count each item once, when it completes
        for item in _items(event):
            itype = str(item.get("type", ""))
            ident = item.get("id") or item.get("call_id")
            if ident and (ident, itype) in seen:
                continue
            seen.add((ident, itype))
            if itype in ("agent_message", "assistant_message") and str(item.get("text") or item.get("message") or "").strip():
                last_text = str(item.get("text") or item.get("message"))
                trace.append({"role": "assistant", "content": last_text})
            elif itype in ("command_execution", "exec_command_end", "local_shell_call"):
                command = item.get("command")
                if isinstance(command, list):
                    command = " ".join(str(c) for c in command)
                output = str(item.get("aggregated_output") or item.get("output") or item.get("stdout") or "")
                tool_uses.append({"id": ident, "name": "Bash", "input": {"command": str(command or "")}})
                tool_results.append(output)
                results_by_id[ident] = output
                trace.append({"role": "tool_call", "name": "Bash", "content": str(command or "")})
                trace.append({"role": "tool_result", "content": output[:20000]})
            elif itype in ("file_change", "patch_apply_end"):
                changes = json.dumps(item.get("changes") or item.get("path") or "")[:2000]
                tool_uses.append({"id": ident, "name": "Edit", "input": {"file_path": changes}})
                trace.append({"role": "tool_call", "name": "Edit", "content": changes})
    produced = bool(last_text or tool_uses)
    result = None
    if failed:
        result = {"is_error": True, "result": failed, "subtype": "error"}
    elif finished:
        result = {"is_error": False, "result": last_text, "subtype": "success"}
    return dict(result=result, trace=trace, models=[_requested["model"]] if produced and _requested["model"] else [],
                tool_uses=tool_uses, tool_results=tool_results, results_by_id=results_by_id, usage=usage, last_text=last_text)


run_eval.run_agent = run_agent
run_eval.parse_stream = parse_stream

if __name__ == "__main__":
    sys.exit(run_eval.main())
