# NATIVE-NC2: result

**VERDICT under the frozen rule:**
- **3a, NEURO-C2's arithmetic in Rust: ADOPT.** 28.6 % less wall time than the arm before it (3 % needed), all gates pass.
- **1b, Rust pools for COMPOSE-1 and NEURO-C2: NO VERDICT.** 20.9 % less wall time, but the unit gate failed: three tests that pass with the Python pools fail with the Rust ones.

Verda job `nc21`, 2026-12-22, freeze `5d0c8da`, AMD EPYC 7C13, Python 3.12.3, native3, work 10 s, 72 minutes. 724 single-shot tasks.

| arm | wall s in solves, runs 1 / 2 / 3 | median |
|---|---|---|
| P: both in Python | 1683.2 / 1672.8 / 1687.4 | 1683.2 |
| A: 1b | 1325.6 / 1338.5 / 1331.9 | 1331.9 |
| B: 1b and 3a | 947.1 / 954.1 / 951.5 | 951.5 |

Both together: 43.5 % less. PLAN.md expected 12 to 18 % for 1b, about 20 % for 3a and about a third for both.

**No solve is added.** Every run has the same rows, charged units and score: 246 right, 9 wrong.

## Gates

- **Rows:** 724 tasks equal in all ten single-shot runs, one lifelong stream (3 sessions) equal in all arms.
- **Pools (1b):** 2,816 enumerator runs compared, all equal.
- **NEURO-C2 (3a):** 361 tasks reached it and it proposed programs on 357. All 23,695 `propose` calls equal (236,950 tuples).
- **Unit suites:** 1,034 tests per arm. Six modules fail in all three: `test_eden1`, `test_eden3d`, `test_liquid`, `test_paper_sources`, `test_portfolio_pool_bank` and the engine's `test_eh2a1`. In A and B also three tests of
  `test_const_compose`: `test_compose_complement`, `test_partial_route`, `test_ranker_orders_remainder_only`. Arm A has them before 3a is added, so they count against 1b only.

## Why the three tests fail: a real fault of 1b under a wall clock

They call COMPOSE-1 with 20 seconds of real time and no work meter. The stage gives half of its time to the enumerator, then tests every program found and builds a table, without looking at the clock. Laptop, each task alone:

| pools | programs in 10 s | stage ends after | the two tasks with an answer |
|---|---|---|---|
| Python | 54,000 to 58,000 | 15 s | solved |
| Rust | 556,000 to 560,000 | 66 to 70 s, budget 20 s | **nothing found** |

**NEURO-C2 has the same fault.** Tried on the two development tasks where it found a program in `nc21`, 20 s of real time each, one run per pool:

| task | pools | programs in 6 s | stage ends after | result |
|---|---|---|---|---|
| S0B:S0-B-C-06 | Python | 19,856 | 8.6 s | solved by its search |
| | Rust | 182,465 | 26.1 s | **nothing found**, the search never started |
| list_functions/c174 | Python | 19,612 | 6.2 s | solved by the enumerator |
| | Rust | 180,797 | 6.9 s | solved by the enumerator |

So under a wall-clock budget the Rust pools can lose solves and overrun the budget, in both stages. Under a work budget the pool is limited by what it is charged, which is why this job's 724 tasks show no difference.

**Fix, made after this run:** the Rust pools are used only if charged work is the only limit of the call, read at each call. If real time limits it, alone or beside a work limit, both stages use the Python enumerator. The three tests are unchanged. Follow-up gate: `FOLLOWUP.md`, passed: `FOLLOWUP-RESULT.md`.

## In use

- **3a is on:** `REI_NC2=native`. Back: `python`. Comparison of every call: `check`.
- **1b is on since the follow-up gate passed** (`FOLLOWUP-RESULT.md`, job `nf1`): `REI_STAGE_POOLS=native`. Back: `python`. This run's verdict for 1b stays NO VERDICT.
- **Under a real clock REI still runs the slow Python pools in both stages,** also with 1b switched on. None of 1b's 20.9 % applies there. The repair is a later step: `../NATIVE-CORE/PLAN.md`, on `claude/py-to-rust`.
- 3a without 1b, the default between the two jobs, was not timed.

## Limits

One processor type. The saving of 1b holds for work budgets only. COMPOSE-1's missing deadline check itself is older than this experiment and remains; a much faster machine would meet it with the Python pools too.

Files: `results/`.
