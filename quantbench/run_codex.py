#!/usr/bin/env python3
"""Run a QuantBench task with the OpenAI Codex CLI as the agent, signed in with a ChatGPT plan.

Everything except the agent is run_eval.py unchanged: the same workspace, brief, kickoff prompt,
time limit, session clock, round hand-over, grader and results row. Only two pieces are swapped:
how the agent is launched, and how its event stream is read.

Usage (same options as run_eval.py):
  python3 run_codex.py --task r5-open --model gpt-6-sol --effort medium
  python3 run_codex.py --pair 3-4 --model gpt-6.2-astra
  python3 run_codex.py --probe              # check the sandbox holds (cheap model, about a minute)

The sandbox is a Codex permission profile, not `--sandbox workspace-write` (which blocks writes
and the network but lets commands read the whole disk). Under the profile a command can read the
system folders, its own workspace, its own temp folder and the runtime's Python, and nothing
else: not the home directory, this repo, the hidden day, other runs' workspaces or temp folders,
or the backtester binary (which it can still run). Before every run the profile is tested with
`codex sandbox`, with no model involved, and the run stops if it does not hold.

Differences from a Claude run, which belong in any write-up of the numbers:
  * The model name in the row is the one requested; Codex's stream does not always state it.
  * Codex reports no dollar cost.
  * It needs a Codex CLI recent enough to have permission profiles (0.155 was used). Set
    QUANTBENCH_CODEX to the binary to use; otherwise `codex` on PATH, then the desktop apps' copy.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import run_eval

PROFILE = "quantbench"
APP_COPIES = ["/Applications/Codex.app/Contents/Resources/codex", "/Applications/ChatGPT.app/Contents/Resources/codex"]
# Tools that would reach outside the sandbox (connectors, browsers, the desktop) or carry
# something over from other sessions (memories, plugins, skills). Unknown names are ignored.
FEATURES_OFF = ["apps", "plugins", "remote_plugin", "browser_use", "browser_use_external", "computer_use",
                "in_app_browser", "image_generation", "memories", "multi_agent", "skill_search", "tool_suggest",
                "hooks", "goals"]
_requested = {"model": None}


def find_codex() -> str:
    """The first Codex binary that actually starts. An npm install can leave `codex` on PATH with
    its native binary missing, so each candidate is run, not just looked up."""
    tried = []
    for candidate in [os.environ.get("QUANTBENCH_CODEX"), shutil.which("codex"), *APP_COPIES]:
        if not candidate or candidate in tried:
            continue
        tried.append(candidate)
        try:
            if subprocess.run([candidate, "--version"], capture_output=True, stdin=subprocess.DEVNULL,
                              timeout=30).returncode == 0:
                return candidate
        except (OSError, subprocess.TimeoutExpired):
            pass
    sys.exit("no working Codex CLI found (tried: " + ", ".join(tried or ["nothing"]) + "); "
             "install it, sign in with `codex login`, or set QUANTBENCH_CODEX to the binary")


def private_tmp(ws: Path) -> Path:
    """This run's temp folder. Beside the workspace, not under /tmp: the profile denies everything
    under /tmp, where Claude Code sessions and the Claude runs keep theirs."""
    return ws.parent / f"{ws.name}.tmp"


def permission_args(ws: Path) -> list[str]:
    """The permission profile, as command-line config. Reads start from the platform minimum
    (system folders), so anything not listed here is unreadable. The temp folders are in that
    minimum, and only a glob takes them back out."""
    rt = run_eval.RUNTIME
    user_tmp = str(Path(tempfile.gettempdir()).resolve().parent)  # /private/var/folders/xx/yyyy
    files = {":minimal": "read", str(ws): "write", str(private_tmp(ws)): "write",
             **{str(rt / d): "read" for d in ("python", "venv", "research-site")},
             **{f"{d}/**": "deny" for d in ("/tmp", "/private/tmp", "/var/tmp", "/private/var/tmp",
                                             "/var/folders", "/private/var/folders", user_tmp)}}
    table = "{" + ", ".join(f"{json.dumps(k)} = {json.dumps(v)}" for k, v in files.items()) + "}"
    return ["-c", f"permissions.{PROFILE}.filesystem={table}", "-c", f"permissions.{PROFILE}.network.enabled=false"]


def agent_env(ws: Path, codex: str) -> dict:
    env = dict(os.environ)
    env["PATH"] = f"{ws / 'bin'}:/usr/bin:/bin:/usr/sbin:/sbin"
    env["TMPDIR"] = str(private_tmp(ws))
    for var in ("PYTHONPATH", "PYTHONHOME", "VIRTUAL_ENV", "CARGO_TARGET_DIR", "PYO3_PYTHON"):
        env.pop(var, None)
    return env


def preflight(codex: str, ws: Path, outside: list[Path]) -> None:
    """Stop unless the profile really confines a command: with an older CLI the profile could be
    ignored, and the run would go ahead able to read everything."""
    def sandboxed(*cmd):
        with tempfile.TemporaryDirectory() as empty_home:  # no user config: only the profile applies
            return subprocess.run([codex, "sandbox", "-P", PROFILE, *permission_args(ws), "-C", str(ws), "--", *cmd],
                                  cwd=ws, env={**agent_env(ws, codex), "CODEX_HOME": empty_home},
                                  capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=120)
    problems = []
    inside = sandboxed("sh", "-c", 'head -c 1 TASK.md >/dev/null && touch "$TMPDIR/.preflight" .preflight && rm .preflight')
    if inside.returncode != 0:
        problems.append(f"cannot work in its own workspace: {(inside.stderr or inside.stdout).strip()[-300:]}")
    for path in outside:
        if path.exists() and sandboxed("head", "-c", "1", str(path)).returncode == 0:
            problems.append(f"can read {path}")
    if sandboxed("curl", "-fsS", "-m", "5", "-o", "/dev/null", "https://example.com").returncode == 0:
        problems.append("can reach the network")
    if problems:
        sys.exit("the Codex sandbox does not hold, so the agent was not started:\n  " + "\n  ".join(problems))


def run_agent(ws, settings_path, raw_path, kickoff, model, effort, timeout_s, max_budget_usd):
    codex = find_codex()
    _requested["model"] = model
    private_tmp(ws).mkdir(mode=0o700, exist_ok=True)
    preflight(codex, ws, [settings_path, run_eval.HERE / "run_eval.py", run_eval.RUNTIME_BIN / "rust_backtester",
                          Path.home() / ".codex" / "auth.json"])
    # No --sandbox: it would replace the profile with the older, read-everything policy.
    cmd = [codex, "exec", "--json", "--skip-git-repo-check", "--ephemeral", "--ignore-user-config", "--ignore-rules",
           "-m", model, "-C", str(ws), "-c", f'default_permissions="{PROFILE}"', *permission_args(ws),
           "-c", 'web_search="disabled"', "-c", "project_doc_max_bytes=0"]
    for feature in FEATURES_OFF:
        cmd += ["--disable", feature]
    if effort:
        cmd += ["-c", f'model_reasoning_effort="{effort}"']
    cmd.append(kickoff)
    (ws / "bin" / ".session").write_text(f"{int(time.time())} {timeout_s}\n")  # read by bin/timeleft
    t0 = time.time()
    rc, stderr, timed_out = run_eval.run_group(cmd, ws, timeout_s, agent_env(ws, codex), raw_path)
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


# Codex workspaces share the Claude runs' root on purpose: the Claude sandbox denies that whole
# root apart from a run's own folder, so one rule keeps every agent out of every other's workspace.
run_eval.run_agent = run_agent
run_eval.parse_stream = parse_stream
run_eval.private_tmp = private_tmp
run_eval.DEFAULT_PROBE_MODEL = "gpt-6-luna"

if __name__ == "__main__":
    sys.exit(run_eval.main())
