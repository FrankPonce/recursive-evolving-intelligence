# ONE-REI-2 follow-up gate (GATE2): settling the failed unit gate and checking the switch (frozen before it runs)

**Why.** ONE-REI-2's frozen run (code 971d78d; rows `rei-build/onr2/out/results/one-rei2`) passed its rule (+435 over 8
streams, 8 of 8 positive, controls guard, determinism and charged work), but its full-suite unit gate failed. So the
frozen verdict is **NO VERDICT** and stays that. The suite shared 32 vCPUs with 27 solver processes. Failing outside
the known environment set: test_context, test_pool_startup, test_repro_pilot1, test_seqops_native, test_solver (two).
Load is a suspect, not a finding. **The solver arms are NOT rerun.** This gate decides whether the failures belong to
the change, and checks the switch that would make ONE REI the lifelong default.

**Trees** (unpacked `git archive`s; the script runs from C):
- **A** = 68c6715, the main commit 971d78d was cut from;
- **B** = 971d78d, the frozen run's code;
- **C** = `claude/one-rei-2-switch` updated to current main (this script's tree);
- **M** = current main at the time C was updated (19f7952), the reference for single-shot identity.

## Part 1: the unit suites, on one machine with nothing else running
After the native build in every tree, the full suite (`python3 -m unittest discover -s tests`) runs in A, B and C at
the same time (3 processes on 32 vCPUs; no solver runs during this part).
- **One rerun of a failing module alone is allowed and reported:** every module outside the known environment set that
  has a failure in a tree is rerun alone in that tree. A test counts as failing in a tree only if it failed in the suite
  AND in that rerun.
- **Pass (mechanical):** no test fails in B or C that does not fail in A. A test absent from A that fails in B or C
  counts as a regression.
- **Pass (reading):** every failure outside the known environment set (test_eden1, test_eden3d, test_liquid: no numpy;
  test_paper_sources: no git history), in any tree, is explained in the record by reading the test and its output, not
  by assumption. A failure that only load explains must have passed in its rerun.

## Part 2: what the switch needs (tree C), after part 1
1. **Native identity:** `identity.py`, with a plain `Rei()` through the public API, native3, work 10 s, stream
   S0-S3:XYZW, 8 sessions, against the frozen run's ONE rows. Must print identical.
2. **One lifelong stream identical to the ONE arm:** `run.py` ONE on C, same stream and settings, against the frozen
   run's ONE rows on verdict.py's determinism fields. Must be identical. (Main changed one solver file pair since 68c6715,
   NATIVE-LOOKUP e169bbf, a cached native kernel that should leave rows unchanged. If this differs while 1 differs the
   same way, main's change is the cause and the record says so; the merge then needs the main session's decision.)
3. **Python identity:** `run.py` ONE and `identity.py` on C with the Python backend, smoke tasks, work 1 s, 3 sessions,
   against each other. Must be identical.
4. **Gate 0** on C (`experiments/GATE-0-determinism/gate0.py`, full, native3, 8 workers). Must print `GATE 0: PASSED`.
   It is needed after the accounting change in `rei/work.py`. CTX arms are not switched, so this checks that nothing
   else moved.
5. **Single shot unchanged:** the 724 tasks (dev592 + dev83 + SM55), work 10 s, native3, profile `NEW+ALL+M2r+W2`, on C
   and on M, through `experiments/AUDIT-FIXES/unpinned.py`. Every row must be identical on PEER-METER's fields (units,
   exhausted, found, via, fit, hidden_kernel, program, error).

## Decision
If parts 1 and 2 all hold, **ONE REI becomes the lifelong default** (the switch branch is merged). The record then says:
the original unit gate failed; how it was settled (this gate's results and the readings); and that the solver arms were
not rerun. If any check fails, the switch is not merged and the failure goes to the main session. Nothing here changes
the frozen NO VERDICT of the original rule.

**Script:** `verda_gate2.sh` (SMOKE=1 first; LF), checked by `gate2_check.py`. Expected time: part 1 about 20–30
minutes, part 2 about 40 minutes (the native stream dominates; the rest runs alongside), under about 75 minutes on one
CPU-TURIN.32V.128G.

## Runner fix (2026-12-22, before anything was measured; rule unchanged)
og21's smoke stopped in step 0, before any build, test or solve. The line that records the environment ran
`python3 -c 'import numpy' 2>&1 | tail -1`. The machine has no numpy, so under `set -e` with `pipefail` the script
exited 1. That line and `lscpu | grep 'Model name'` on the same line, which would fail the same way if grep found no
match, now end in `|| true`. The other pipelines were read for the same trap: two already end in `|| true`, and the
tree listing runs inside a command substitution whose status is not checked. Nothing else changed: the rule, the checks
and the trees are as frozen at b4041a0.

## Second runner fix (2026-12-22, before anything was measured; rule unchanged)
og22's smoke stopped in step 1a. The four native builds ran at once and collided on a machine with no Rust yet: they
share apt, rustup and the `/opt/v` venv. Nothing was built, tested or solved. Changes, all in the runner:
- **Builds one after the other** (about 45 s each; the first installs the toolchain). Each must leave its module in
  its own tree (`native/rei_native/target/pyimport`), or the script stops.
- **Smoke unit modules:** `tests.test_onerei`, a module present in A, B and C. The earlier smoke modules did not
  exist in A. The full run is unchanged: the whole suite.
- **Rerun clearing made strict in `gate2_check.py`:** a test failing in the suite counts as cleared only if its
  module's rerun alone ends in OK. Before, the rerun's failures were matched by test id, and an import failure in a
  rerun could carry a different id.

Read again for a bare machine (no numpy, no Rust, no git history), with shell stubs, no machine started:
- **1b:** the three suites write only inside their own trees and to fresh temporary folders. The one test naming
  `/tmp` (`test_replay`) only checks a path string. Native modules are per tree.
- **1c:** module names are extracted correctly from discover-style ids (`test_x (test_mod.Class.test)`), from import
  failures and from `tests.`-prefixed ids, and reruns use `tests.<module>` from the tree's root.
- **2:**
  - the tasks folder is written under the gate's output;
  - `unpinned.py` puts the named tree (C or M) and its EXT-3 first on the path, and each tree has its own native
    module;
  - in smoke, the identity reference is C's own smoke rows; OR1 is read only for `one/ONE__S0-S3_XYZW.jsonl`, the one
    file it must hold.
- **Regressions leave out the known environment modules** (test_eden1, test_eden3d, test_liquid, test_paper_sources).
  They fail for the machine, and their failing ids can differ between trees: an import failure in one, a single test
  error in another. Before, such a difference counted as a regression. This is the known set the rule already names.
- **3:** `gate2_check.py` tested on fabricated smoke-style logs, including discover-style ids and a failed rerun
  (`tests/test_gate2_check.py`, 5 tests).
