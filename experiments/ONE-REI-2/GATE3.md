# ONE-REI-2 third gate (GATE3): the switch after the GATE2 fix (FROZEN before it runs)

**Why.** GATE2 failed (`RESULT-GATE2.md`). Its diagnosis found:
- a scoring defect in the switch: the answer check ran outside the solve's mode;
- a minor warming effect: `warm_process` took the switched path;
- a checker that cleared a failing test by its module's whole rerun, which counted test_solver against C because of
  an unrelated test.

The fix is 1e8f19f (`claude/one-rei-2-switch`). GATE2's rule and files stay as frozen. The solver arms of ONE-REI-2
are not rerun, and ONE-REI-2's verdict stays NO VERDICT.

**What this gate is, and what it is not.** It checks **identity and safety only**:
- that the plain lifelong `Rei()` behaves exactly as the arm it stands for;
- that no test fails in the switched tree that passes on main;
- that determinism (Gate 0) and single shot are untouched.

**The evidence for making ONE REI the lifelong default is ONE-REI-2** (+435 against LL, 8 of 8 streams; recorded as NO
VERDICT because of its unit gate, with the limits stated in its RESULT). GATE3 adds no evidence of capability.

**Trees** (the script runs from C):
- **M** = origin/main **07eff90** (RELATIVE-1 on main; scoreboard 259/10), the commit C is merged with;
- **C** = `claude/one-rei-2-switch` at this freeze commit: 07eff90 merged in at 1dbbeea, plus the GATE2 fix 1e8f19f.

The base is now the main the switch would merge into, not 68c6715. Main has moved since (NATIVE-ROW-POOLS, NATIVE-NC2,
RELATIVE-1), and a regression of the switch is measured against what it would replace.

## Part 1: unit suites, each alone
After the native builds (one after the other), the full suite runs in M, **then** in C, with nothing else running.
- **numpy is installed first** (apt, with pip as a fallback).
- **The known environment set is decided by the runner, from what the machine actually lacks:**
  test_eden1, test_eden3d and test_liquid only if numpy is still missing, and test_paper_sources only if a tree has
  no git history. It is written to `known_env.txt` and read by the checker. With numpy installed, the three numpy
  modules are ordinary tests.
GATE2 ran three suites at once, and wall-clock tests failed under that load in every tree. Each module outside the
known environment set (test_eden1, test_eden3d, test_liquid: no numpy; test_paper_sources: no git history) that failed
in a tree is rerun alone in that tree, verbosely.
- **A suite failure is cleared only if that same test passed in its module's rerun.** A test that failed only when run
  alone counts as failing in that tree.
- **Pass (mechanical):** no test fails in C that does not fail in M, outside the known set.
- **Pass (reading):** every failure outside the known set, in either tree, is explained in the record by reading the
  test and its output.

## Part 2: the switch on C, after part 1
1. **Switch identity:** a plain `Rei()` through the public API (`identity.py`, rows dumped) and `run.py` ONE, both on
   C, native3, work 10 s, stream S0-S3:XYZW, 8 sessions, give identical rows on the determinism fields. **The reference
   is generated on the same merged tree:** RELATIVE-1 changes ONE's rows, so the frozen ONE-REI-2 rows are no longer a
   reference. With OR1 given, the comparison with them is reported only.
2. **Python identity** (smoke tasks, 3 sessions): `run.py` ONE against a plain `Rei()`.
3. **Gate 0** on C: `GATE 0: PASSED`.
4. **Single shot unchanged:** the 724 tasks, work 10 s, native3, every row of C identical to M (PEER-METER's fields).

## Decision
If parts 1 and 2 hold, **ONE REI becomes the lifelong default**: the switch merges. The record says that the
original unit gate failed, that GATE2 failed and why, and how GATE3 settled it. If anything fails, nothing merges and
the failure goes to the main session.

**Script:** `verda_gate3.sh` (SMOKE=1 first; LF), checked by `gate3_check.py` (7 tests: `tests/test_gate3_check.py`).
- **Staged:** C = an archive of the freeze commit, with data/dev (or dev9io), data/ext3/dev_native_all.jsonl and
  experiments/SM-0/dev as for PEER-METER; `M_TREE` = an unpacked archive of 07eff90; `OR1` optional (ONE-REI-2's
  results folder, for the reported comparison).
- **Smoke:** `SMOKE=1 M_TREE=... bash experiments/ONE-REI-2/verda_gate3.sh`, then the same without SMOKE.
- **Expected time on CPU-TURIN.16V.64G:**
  - native builds: about 2 minutes;
  - the two suites one after the other: about 30–40 minutes each (og23: 38 minutes on 32 vCPUs with three suites at
    once);
  - part 2: about 45–60 minutes. The native 8-session stream dominates, with Gate 0 and the two single-shot runs on the
    same 16 vCPUs; charged work decides, so sharing changes no result.
  - About 2–2.5 hours in all; the smoke takes a few minutes.
