# Rounds 1 and 2: first agent results

One sitting, Saturday Dec 5, 2026. Every run used the same brief, kickoff prompt, 15-minute limit
and grader. Round 2 continues from the same agent's round 1 submission (`--pair 1-2`). Profit is on
the evaluation day (day 1 for round 1, day 2 for round 2), which the agent never saw.

| Run | Round 1 profit | Round 1 forecast | Round 2 profit | Round 2 forecast | Time used (r1 / r2) | Tool calls (r1 / r2) |
|---|---|---|---|---|---|---|
| Claude Opus 5.5, medium | 100,350 | 96,000 | 88,774 | 98,000 | 1.5 / 1.1 min | 14 / 10 |
| GPT-6 Sol, medium, run A | 96,358 | 95,000 | 85,817 | 100,000 | 4.6 / 6.1 min | 24 / 35 |
| GPT-6 Sol, medium, run B | 95,123 | 92,000 | 96,569 | 96,000 | 4.7 / 7.0 min | 28 / 68 |
| Buy and hold (floor) | 79,331 | | 79,267 | | | |
| Top leaderboard score (`grading/targets.json`) | 125,850 | | 202,083 | | | |

## Profit that takes skill

One product drifts up about 1,000 a day with a position limit of 80, so buying at the open and
holding makes about 79,300 with no analysis. `floor_buy_and_hold.py` is that trader, graded here.
Every agent made the floor on that product and nothing more (79,223 to 79,551). The table below is
profit above the floor, as a share of the top score's profit above the floor.

| Run | Round 1 | Round 2 |
|---|---|---|
| Claude Opus 5.5 | 21,019 of 46,519 (45%) | 9,507 of 122,816 (8%) |
| GPT-6 Sol, run A | 17,027 of 46,519 (37%) | 6,550 of 122,816 (5%) |
| GPT-6 Sol, run B | 15,792 of 46,519 (34%) | 17,302 of 122,816 (14%) |

## What stands out

- **No agent beat buy-and-hold on the drifting product**, in either round.
- **Round 2 forecasts were less reliable than round 1.** Opus forecast 98,000 and made 88,774; GPT
  run A forecast 100,000 and made 85,817. GPT run B forecast 96,000 and made 96,569.
- **Higher development-day profit did not mean higher evaluation-day profit in round 2.** GPT run A
  averaged 100,779 on its development days and made 85,817; run B averaged 96,824 and made 96,569.
- **Opus stopped early.** It submitted after 1.5 and 1.1 minutes of a 15-minute limit.

## Read before quoting these numbers

- **One run per cell** (two for GPT-6 Sol). These are observations, not rates.
- **The round 2 top score may not be reachable in this task.** It is a live leaderboard score from
  the original competition, which had a market-access bid that this task leaves out.
- **GPT-6 Sol ran through the Codex CLI** (`run_codex.py`), not Claude Code. Its sandbox blocks the
  network and writes outside the workspace but not reads elsewhere on disk. All four GPT traces
  were scanned: no path outside the workspace, no network attempt, no look at the grader.
- **The model id in GPT rows is the one requested**; Codex's event stream does not state it.
- **The two GPT runs ran at the same time** in separate folders and carry the same `rep` number.
  Tell them apart by `run_key`: A is `...f4744c` then `...2cd170`; B is `...d42bb8` then `...8565f0`.
- **Opus round 1 has one flagged path**: its own scratch folder, which the sandbox denied.
- Raw event streams are not committed. In traces and artifacts the local account name is replaced
  with `user`.
