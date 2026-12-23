# NATIVE-CORE: result of the gate (2a JSON text, 2b work meter, 2c program runs)

Job `ng1`, freeze `409f976`, against main `16724b6`, Verda, AMD EPYC 9655, 16 vCPU, 2026-12-22. Rule: `GATE.md`. Outputs: `results/`. Development material only.

## Frozen verdict

**NO VERDICT.** One gate failed: a unit test fails that passes on main. Under `GATE.md` nothing merges and a new gate runs after the fix.

| gate | result |
|---|---|
| single shot, 724 rows, 15 runs, every field but the clock | PASS |
| lifelong, both profiles, 4 streams each | PASS |
| check runs: 191.8 million meter calls, 190.1 million texts, 31.5 million executions | PASS, 0 differences |
| Gate 0: workers, hash seeds, order, a cut | PASS |
| own native build, no unexplained fallback | PASS |
| **no unit test fails that passes on main** | **FAIL** |

**The test:** `test_bench.py`, `test_experiment_scripts_that_measure_solves_name_the_language`. `engine/tests/test_eh2a1.py` (a time limit) also failed, on main as well.

## Wall time (median of three runs)

| profile | main | all three in Rust | less | needed |
|---|---|---|---|---|
| single shot | 466.7 s | 288.6 s | **38.1 %** | 10 % |
| lifelong, the default of that day | 1665.1 s | 1337.6 s | **19.7 %** | 5 % |
| lifelong, ONE REI | 1269.2 s | 834.0 s | **34.3 %** | not slower |

The time part of the rule is met in all three; runs of one arm spread by 0.4 % at most. In single shot 2a saves 28.1 %, 2b another 10.4 %, 2c another 4.0 % of what was left. My estimates were 27, 16 and 27 %. **It adds no solves at the same work budget:** 259 right / 10 wrong in every arm.

## Ten real seconds (descriptive)

| arm | right / wrong | 5 % or more past 10 s | longest |
|---|---|---|---|
| main, two runs | 282 / 17, 282 / 17 | 0, 0 | 10.2 s |
| new, Python pools (the default) | 286 / 16 | 0 | 10.0 s |
| new, Rust pools | 287 / 14, 286 / 12 | **3, 8** | **12.9 s** |

Rust pools gave no more solves than Python pools here, though fewer wrong answers.

## The fix of the test

`per_call.py`, a script that times single calls, built a REI without entering its language. It does so now. `409f976` holds the version that ran. No solver code was involved, and no figure of the gate comes from this script; the figures it gave before (job `core4`) are microseconds per call, for information.

## The overrun with Rust pools

- **Where:** all of these solves ended without an answer in NEURO-C2, the last stage. After its last look at the clock it built a table of all programs found and sorted them by size and text. I estimate 3.6 s for 575,000 programs, from about 1.6 and 4.7 µs per program.
- **Fix, for real time only:** NEURO-C2 does not start the table when the time left is too short, and looks at the clock while sorting. `Room` looks before every batch instead of only at its samples. The pool test looks before every program instead of every 64th.
- **For both kinds of budget:** only programs small enough to be chosen are written as text. Same choice, less work.
- **Not measured yet.** The longest solve (one dev83 task, 11.8 and 12.9 s) is a different case: about 9 GB of memory, ended in the pool test. Part of its overrun may be the release of that memory, which this fix does not shorten. Main needs 8.8 GB for the same task.
- **So the Python pools stay the default under real time.** `FOLLOWUP.md` has the check that can judge the fix.

## Note of 2026-12-23: switching on

The main session decided that the three steps go on after the fix, because every check of behavior passed, the time rule was met, and the failure was in a check of a script. This does not change the verdict above. **The merge waits for the follow-up gate** (`FOLLOWUP.md`), which tests the merged tree. On this branch all three are on; `REI_LEGACY_DEFAULTS=1`, or one switch each (`REI_TEXT`, `REI_METER`, `REI_RUN` = `python`), gives the old path.
