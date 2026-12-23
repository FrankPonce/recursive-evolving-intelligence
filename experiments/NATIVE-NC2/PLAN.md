# NATIVE-NC2: the Rust enumerator for two stages (1b) and NEURO-C2's arithmetic in Rust (3a)

**FROZEN 2026-12-22** by the commit that adds this line, before any timed run. Approved by the main session as two commits, each with its own switch and gate, judged separately. Order and shares: `../PY-TO-RUST/ROADMAP.md`, `../PY-TO-RUST/PROFILE.md`.

**This saves time and adds no solves at the same work budget.** It concerns single shot only: NEURO-C2 and COMPOSE-1 do not run in the lifelong profile.

## Where the time is (Python, per cent of single-shot time, profile `ptr1`)

| part | share | step |
|---|---|---|
| Python enumerator in COMPOSE-1 and NEURO-C2 | up to 21 | **1b** |
| scores of pool values (`position_logits`, with `pair_features` 8.5) | 20.0 | **3a** |
| softmax and the sampler | about 2.6 | **3a** |
| new pool values: dumps, property bytes, features | about 7 | 3b, after the core |
| running the proposed programs, building the pool from the enumerator | the rest of its 39 | 3b, after the core |

## Step 1b: use the enumerator that exists

COMPOSE-1 and NEURO-C2 create `NativeEnumerator` where bidir does, under the same condition (`eligible()`: every higher-order operator known to Rust), otherwise the Python class.

- `rei/stage_pools.py`, no Rust. Switch `REI_STAGE_POOLS=native|python|check`.
- `check` runs both enumerators at every run of every build and compares: kept programs with their order, the size of each level, values, visits, trials, the behaviour table, charges, strict-mode counts and where the allowance stops.
  The native run is undone and Python's result counts.
- `pool_from_enumerator` now builds its table directly for this enumerator. Before, it reached the same table through a failing call.
- Three counters that are only recorded change (`visits_actual`, `exec_native`, `cache_build_calls`), as they already do for bidir.

## Step 3a: scores, softmax and sampler in Rust

**One Rust object per search**, `rei_native.Nc2`:
- filled by Python with each value's kind, property bytes and its 20 features; a new value is added when the search finds it;
- `propose(kinds, weights per position, k, tries)` does today's whole `propose` loop and returns the argument tuples and the number of score calls;
- it holds the random generator, started from the state of Python's `random.Random(seed)`, because one generator runs through all operators of a search. The state goes back to Python at the end.

**What stays in Python:** the enumerator's pool, features, running and checking programs, the search loop, training mode and `mode='beam'`. Hence it does not need the core.

**Charges.** One score call costs `max(1, n // 10)` units, and `propose` reads no clock. Python charges the calls one by one after `propose` returns. If the allowance runs out, it does so at the same call with the same meter, and the solve ends there
as today. The process-wide statistic `STATS['scores']` is counted the same way.

**Exact floating point.** The result must be equal bit for bit, since one different last digit can change a draw.

| point | how it is made equal |
|---|---|
| `sum()` in Python 3.12 | it corrects rounding errors as it goes. A plain loop is wrong: it differed in 55,792 of 200,000 random sums. The rule written out from its description matched all 200,000 (Python 3.12.1). Rust follows it, term by term in the same order |
| the two sums of a score | kept separate and then added, as today; the second only from the second argument on |
| first term | Python starts from the whole number 0, so a first `-0.0` becomes `0.0` |
| `exp` | the C library's `exp`, the function Python calls; no Rust replacement, no approximation, no fused multiply-add |
| random draws | Mersenne Twister, 53-bit `random()`. The rule was checked against Python on 5,000 draws after a state transfer |
| choosing | first index whose running sum exceeds the draw, plain addition as today; fallback to the last index with mass |
| the sampler's tree | same update order from leaf to root, same guards (`max(1e-300, ...)`, total of exactly 0) |
| equal values in the pair features | the pool keeps each behaviour once, so "equal on every input" means "same entry" |

At the first use in a process, 46 sums, 3,000 exponentials and 700 draws are compared with Python's. Any difference, for example under a later Python version, switches this step to Python with a warning.

**Kept sums.** Inside one `propose` call each value's 20-feature sum is computed once per position. That is the idea of NC2-REUSE (branch `claude/nc2-score-count`, frozen, not run). That experiment is closed unrun.

**Switch** `REI_NC2=native|python|check`. `check` runs both for every `propose` call, compares tuples and the generator's state, uses Python's result and logs any difference.

**Size:** 150 lines of Rust (`native/rei_native/src/nc2.rs`), 85 of Python, plus tests.

## Checked on the laptop before the freeze

- `tests/test_native_nc2.py`: 30,000 sums, 200,000 exponentials and 3,000 draws equal bit for bit. Proposals equal on random pools of 1 to 150 values that grow, with all operators, without a model (all ties), with extreme weights and with too few
  values. Whole searches equal in all three modes, also when the allowance runs out inside a score call. A planted difference is reported.
- `tests/test_stage_pools.py`: both stages equal in all three modes, also when the allowance runs out inside the enumeration. A planted difference is reported.
- `tests/test_neuro_c2.py` passes in both modes.
- A dry run of the script's steps on 10 tasks (work 10 s) and one lifelong session at a very small budget; repeat runs were copies: all gates pass, 480 `propose` calls and
  36 enumerator runs equal, NEURO-C2 reached by 8 of the 10, which were picked for that. The wall time of 31.0, 22.6 and 15.9 s for P, A and B is one noisy laptop run on tasks that favor the change, not an estimate.
- The Verda script itself has had a syntax check only.

## Run on Verda (`verda_native_nc2.sh`): one job, identity first

Arms, one tree, by switches: **P** (both Python), **A** (1b), **B** (1b and 3a). Default language, native3, work 10 s, 724 tasks, pinned workers.

1. **Identity**, before the other timing runs: 724 tasks in P, A, B and once with both switches on `check`; one lifelong stream (3 sessions) in P, A and B. The job stops here if neither step is identical.
2. **Timing:** two more runs of each arm in changed order, so three per arm with those of step 1; one single-shot run at a time.
3. **Unit suites** in P, A and B.

Expected length: 60 to 75 minutes. One 724 run took about 3.5 minutes on the machine of `ptr1`; the check run and the three suites take longer.

**Gates.** 1b is judged on A against P, 3a on B against A. Each step needs all of its own:
- every task has a row in every run, without errors; rows, charged units, accounting label and NEURO-C2's own record equal in both arms, all runs and the check run;
- lifelong rows equal;
- 1b: every enumerator run of the check run equal, for both stages. 3a: every `propose` call of the check run equal, at least 10,000 of them, and **at least 300 tasks that reached NEURO-C2** (357 of 724 did in `ptr1`). The report states the number;
- no unit test fails that passes in the arm before.

**Decision.** Wall time = seconds inside solves, median of three. **1b is adopted if its gates pass and A is at least 3 % faster than P. 3a is adopted if its gates pass and B is at least 3 % faster than A.**
Either can be adopted without the other. If only 3a is adopted, its default is switched on and the stage pools go back to Python; that combination is then not timed, only its identity is implied by the two checks. Run once.

**Expected:** 1b 12 to 18 %, 3a about 20 % of today's time; together about a third off single shot. The first rests on the probe and the profile, the second on the profile alone.
