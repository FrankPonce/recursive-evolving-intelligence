# NATIVE-NC2 follow-up: result

**FOLLOW-UP GATE under the frozen rule (`FOLLOWUP.md`): PASS. 1b, the Rust stage pools, is now the default.**

The verdict of job `nc21` for 1b stays NO VERDICT; this gate settles the question it left open. The timings come from `nc21` and were not rerun: 20.9 % less wall time in single shot, under a work budget.

**No effect under a real clock.** If real time limits a call, alone or beside a work limit, COMPOSE-1 and NEURO-C2 still run the slow Python pools. The repair is planned (`../NATIVE-CORE/PLAN.md`, on `claude/py-to-rust`).

Verda job `nf1`, 2026-12-22, freeze `94d6140`, AMD EPYC 9655, Python 3.12.3, native3, work 10 s, 22 minutes.

- **Identity gates of 1b and 3a:** all pass. 724 tasks equal in P, A, B and the check run, 246 right and 9 wrong in each; one lifelong stream (3 sessions) equal in P, A and B.
- **Pools:** 2,816 enumerator runs compared, all equal (at least 2,000 needed).
- **Unit suites:** 173 modules and 1,091 tests per arm. No test fails in A or B that passes in P. `test_const_compose` and `test_stage_pools` pass completely in every arm.

## The nine modules that fail in all three arms

None has to do with this change. Causes from the job's logs:

| module | cause |
|---|---|
| `test_eden1`, `test_eden3d`, `test_guide2b`, `test_guide2b_kernel`, `test_liquid`, `test_small_guide_arms`, `test_split_overlap` | **numpy is not installed on the machine** (`ModuleNotFoundError: No module named 'numpy'`) |
| `test_paper_sources` | the archive has no git history, so sources cited at a commit are not found (25 of 284 citations) |
| `engine/tests/test_eh2a1` (`test_constructed_representation_solves_an_unseen_task`) | **neither numpy nor the machine: the test's own time limit.** It fails on the laptop too |

`test_eh2a1`, tried on the laptop: the test gives the solver 4 s of real time, but the first solve in a process also builds the pools of small functions, for which the engine allows 5 s, and that counts against the 4 s. In a new process the test's call finds nothing
at 4 s and solves the task at 8 s. Repeated at 4 s in the same process it solves it in 0.4 s. It failed the same way in jobs `nl1`, `nrp1` and `nc21`. The test is unchanged: it is imported engine material.

## In use

`REI_STAGE_POOLS=native` is the default, set in the commit that adds this file together with its test; `python` switches back, `check` compares every run. The arms of the gate set the switch themselves, so the tested code is the same.

Files: `results/followup/`.
