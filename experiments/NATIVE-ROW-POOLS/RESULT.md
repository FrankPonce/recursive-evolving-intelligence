# NATIVE-ROW-POOLS: result

**VERDICT under the frozen rule: ADOPT.** Building `typed.row_pools` in Rust takes 19.3 % off the lifelong wall time (3 % needed) and 1.4 % off single shot (at most 1 % slower allowed). All five gates pass.

Verda job `nrp1`, 2026-12-22, freeze `157ef21`, AMD EPYC 9655, Python 3.12.3, native3, work 10 s, 43 minutes.

| profile | builder | wall s in solves, runs 1 / 2 / 3 | median |
|---|---|---|---|
| lifelong, 8 sessions | Python | 1204.5 / 1204.2 / 1197.8 | 1204.2 |
| lifelong, 8 sessions | Rust | 947.6 / 972.2 / 974.6 | 972.2 |
| single shot, 724 tasks | Python | 867.4 / 868.6 / 867.6 | 867.6 |
| single shot, 724 tasks | Rust | 857.7 / 855.4 / 854.4 | 855.4 |

In both profiles every Rust run is faster than every Python run. The forecast in PLAN.md was about 20 % and about 1 %.

**No solve is added.** The builds were never charged to the work budget. Rows, charged units and answers are the same in all seven runs of each profile.

## Gates

- **Pools:** 966 builds compared in the check runs (57 in single shot, 909 in lifelong), all equal in programs, levels and order. Lifelong met 909 different operator sets, one per build. That is why it gains and single shot, with 21 sets, does not.
- **Rows:** 724 tasks in each single-shot run and the whole lifelong stream equal, no error rows. Single-shot score in all seven runs: 246 right, 9 wrong.
- **Unit suites:** 1,028 tests in each mode. The same five modules fail in both: `test_eden1`, `test_eden3d`, `test_liquid`, `test_paper_sources` and the engine's `test_eh2a1`.

In the check runs the lifelong builds took 290 s in Python and 70 s in Rust.

## In use

- Default: `REI_ROW_POOLS=native`, already set in the code. Back to the engine's builder: `REI_ROW_POOLS=python`. Comparison of every build: `check`.
- `meter.excluded['typed.row_pools']`, the units a build would have cost, falls to about 0. It is only recorded.

## Limits

One lifelong stream and one processor type; the seven lifelong runs shared the machine, one core each. The saving depends on how often REI meets a new operator set.

Files: `results/verdict.md`, `results/verdict.json`.
