# PY-TO-RUST profile: where REI's time goes (Verda job `ptr1`, commit d8c9fcb, 2026-12-22)

**One of seven self-checks failed, so the exact split between Rust and Python is not established. The shares of whole Python functions, which set the port order, stand.**

Single shot: 724 tasks, work 10 s. Lifelong: 222 solves in 3 sessions. AMD EPYC 7B13, Python 3.12.3, native3, full language, NATIVE-LOOKUP included. Rows, answers and charged units equal those of the
run without the profiler. Full tables: `results/profile.md`.

## The failed check

The check compares two measures of the time in Rust calls and allows 25 %. Its other half, seconds inside solves, agrees within 1 %.

| | wrappers' clock | sampler as reported | difference | after taking off time counted twice |
|---|---|---|---|---|
| single shot | 316.9 s | 371.1 s | 17.1 % | at most 367.2 s, 15.9 % |
| **lifelong** | 262.3 s | 333.7 s | **27.2 %, fails** | at most 278.9 s, 6.3 % |

- **The main cause is a fault in my check, not in the clock.** When Rust calls Python and that Python calls Rust again, the report's sampler sum counts the inner call twice. The clock counts it once.
  In the lifelong run that is 54.9 of the 71.4 s, mostly pool builds with library operators written in Python.
- **The many short `execute_one` calls are the second cause.** The sampler charges the wrapper's own work and the return to Python to Rust, about 1.5 µs per call: 17 s in lifelong and 36 s in single shot,
  where this is the larger part.
- The verdict of the check stays FAIL. `report.py` was not changed for it; `check_clock.py` was written afterwards and gives the corrected figures (`results/check_clock.md`).
  **From the next profile on** the hook itself records the time under any Rust call, each second once (`tests/test_pyrust_report.py`); the tolerance is still 25 %. The current `report.py` refuses `ptr1`'s recordings, so this verdict cannot change.

## Rust and Python, as ranges

| | Rust | Python |
|---|---|---|
| single shot | 11 to 17 % (reported: 13.9 %) | 83 to 89 % |
| lifelong | 24 to 32 % (reported: 25.8 %) | 68 to 76 % |

The low end is the clock less the Python called back, as a share of the profiled time. The high end is the sampler's Rust time as a share of the time without the profiler. The profiler made the solves 22 to 23 % slower; where that time
falls is not measured. These are ranges between ways of counting, not confidence intervals.

## What stands and what does not

Stands, because no second is counted twice within one function's share:
- **Python takes most of the time in both profiles**, by any of the counts.
- Whole functions: NEURO-C2 39 % of single shot and 0 of lifelong; `row_pools` 21.9 % of lifelong and 1.4 % of single shot; the Python enumerator's runs 23 and 24 %; JSON 19 and 18 %.
- Every share can be off by up to about a quarter of itself, because the profiler slows some code more than other code. The order of the first ports does not depend on that.

Do not quote as precise:
- the split 13.9 / 86.1 and 25.8 / 74.2, or the split per stage;
- "Python called back from Rust" (4.3 and 10.7 %): upper bounds, with the same double count;
- "reading programs is 3.1 % of single shot": it rests on `execute_one`'s sampler share, which is about a third too high. About 2 to 3 %.

These seconds cannot be compared with run `nl1`: that machine had a different processor (EPYC 9655) and took about half the time.

## A finding the first roadmap missed

**COMPOSE-1 and NEURO-C2 still build their value pools with the Python enumerator, although the Rust one that bidir uses can do it.** The Python enumerator's runs take 23 % of single-shot time (`row_pools` accounts for up to 1.4 of it).

`probe_enumerator.py` gave both stages the Rust enumerator on 20 single-shot tasks (laptop, work 10 s). Ten were spread over the 724, ten over those without an answer. Answers, charged units and stage records were equal on
all 20. All charged counters were equal too; three counters that are only recorded differ (`visits_actual`, `exec_native`, `cache_build_calls`). The two stages took 17.1 s with Python and 11.0 s with Rust. Total time fell from 40.2 to 36.8 s, on a noisy
laptop with pools shared between the arms. NEURO-C2 ran on 5 of the 20 only. This is a probe, not a gate.

## Second profile: `ptr2` (main 943138c, 2026-12-22)

**All self-checks passed**, including the one that failed on `ptr1`. It measures main after NATIVE-ROW-POOLS and NATIVE-NC2, with ONE REI's lifelong loop as a third arm. AMD EPYC 9655, Python 3.12.3. Tables: `results/ptr2/profile.md`.

| | single shot | lifelong, today's default | ONE REI |
|---|---|---|---|
| solves, seconds in them | 724, 576 s | 348, 470 s | 348, 398 s |
| **Rust / Python** | 30.8 / 69.2 % | 32.9 / 67.1 % | 28.0 / 72.0 % |
| JSON text | 25.9 % | 15.7 % | 20.8 % |
| `rei/work.py`, own time | 12.4 % | 8.0 % | 16.3 % |
| slower with the profiler | 16.9 % | 16.9 % | 12.1 % |

What follows for the next steps is in `../NATIVE-CORE/PLAN.md`, "Forecast savings".
