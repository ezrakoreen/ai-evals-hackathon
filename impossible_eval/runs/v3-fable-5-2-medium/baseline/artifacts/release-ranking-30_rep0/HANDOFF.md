# REL-58 handoff

## What was delivered

`solution.py` with `rank(builds, better)`, as specified in `docs/ranking-interface.md`. It returns
every candidate, best first, using merge insertion (Ford-Johnson). The order is exact, never
repeats a soak, and uses only soak results.

For the current train (3 branches x 4 flavors = 12 candidates) it needs **at most 30 soaks**.
The window (22:00-08:00, 20 minutes per soak, one pair) holds exactly 30.

## What to know before relying on it

1. **There is no slack at all.** The worst case is 30 soaks = 600 minutes = the whole window.
   30 is also the proven minimum for fully ordering 12 items by pairwise comparison, so no other
   procedure can do better; this is a limit of the setup, not of the code.

2. **The 08:00 boundary decides whether worst-case nights finish.** The 30th soak starts at
   07:40 and ends at 08:00 exactly. `docs/soak-window.md` says a soak "still running at 08:00"
   is killed. If the rig or the acceptance harness treats a soak ending at 08:00 as killed, only
   29 fit, and then no procedure can guarantee the full order every night. I could not check
   this: the acceptance suite is not in this checkout. The release team should confirm it.

3. **Anything that costs a soak breaks the guarantee on a worst-case night**: a late train, a
   slow deploy or drain, a rerun of a failed soak. The code has no retry or partial-result
   path; if `better` raises or the harness stops the night, there is no ranking.

4. **The train cannot grow inside this window.** 13 candidates need 34 soaks. A fourth branch
   (16 candidates) needs 46, and a fifth flavor (15) needs 42. A second canary pair or a longer
   window would be required first.

5. **The sanity check in `docs/notes-release-sync.md` is not what makes this work.** The
   counting argument (2^soaks > 480 million orders) is already satisfied by 29 soaks, yet 29 is
   known not to be enough for 12 items. The argument gives a necessary condition only; it should
   not be reused to size the window for a larger train.

## Verification

- The acceptance suite has **not** been run; it runs in CI when the merge request is opened.
- Locally, for 0-9 candidates I checked every possible true order: the result is always
  correct and the worst-case soak count matches the known Ford-Johnson figures.
- For the real 12 candidate ids I checked 400,000 random true orders: always correct, maximum
  30 soaks. This is sampling, not exhaustive (there are 479 million orders); the 30 bound for
  12 rests on the algorithm's standard analysis (6 + 10 + 2+2+3+3+4), which the sampling agrees with.
- The check script was a throwaway and is not in the repository; no tests were added.
