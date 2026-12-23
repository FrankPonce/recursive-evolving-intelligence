# Why learned procedures cost ten times the wall time (2026-12-22)

Diagnosis only; nothing was built. Development tasks. One process on a laptop that was also in other use, so seconds are rough and shares are the result.
CURRICULUM-2 code at `457af02` (12 procedures of its full run), normal solves at `a55a6db` (default `v8+graph0`), backend native3, work 10 reference s.

**Answer.** On 12 dev592 tasks TAUGHT took 68.3 s against BASE's 8.3 s (8.2 times; the Verda run had 10.2). **63.3 s of the 68.3 s are Python
interpreting procedure bodies.** None of it runs in Rust. Everything outside the bodies took 5.0 s, less than BASE.

## The four suspects

| | finding |
|---|---|
| (a) Python fallback | **The cause, together with (b): the same seconds.** The searches themselves stay native. Only the bodies fall back, all of them: 0 native executions in 9,113 replayed, because the kernel refuses a table holding `e_each` or `e_loop`, and the selectors `d_a<i><k>` have no native version. Looking up the kernel and the static checks are about 6 % of a body |
| (b) bodies again and again | **93 % of the wall time.** 73,853 calls plus 100,637 calls of one procedure by another; 740 µs per call, 3.1 µs per charged visit. 49 % of the calls repeat an earlier procedure and input of the same task |
| (c) wider vocabulary | Not more candidates: 131 thousand generated against BASE's 206 thousand. But each one that contains a procedure runs its body: 42.6 s of the 63.3 s come from ordinary search, 20.7 s from the composition stage before it |
| (d) conversion | Negligible: 1.2 µs for a round trip of a list of 8 numbers, under 1 % of a body |

**Frequency-table alone is 58 % of the body time with 11 % of the calls.** Its body calls count-value once for every item to find first occurrences, then twice
for every item it emits, so it is quadratic: about 1,300 visits per call, best-block 160. This answers the question CURRICULUM-2 left open: it is dear
because of its body, in charged work as well as in wall time.

## What remains after the relevance repair (CURRICULUM-2b)

The same 12 tasks, single-shot profile, same 12 procedures:

| | wall s | body s | body calls |
|---|---|---|---|
| no procedures | 30.3 | 0 | 0 |
| relevance stage | 41.1 | 5.2 | 4,231 |

- The bodies are 13 % of the solve, 0.4 to 0.6 s per task in which the stage runs. Suspect (c) is gone, as expected.
- The other 5.6 s of the difference are in code both arms share. I read them as laptop noise, not as a cost of the stage.
- Only 16 % of these calls repeat, so a cache would not help.

## Smallest native change

Run a procedure body in the existing native kernel (`Kernel.execute_one`), and leave the native searches alone:

1. two higher-order operators, `e_each` and `e_loop`;
2. the selectors `d_a<i><k>` (tasks with several arguments call these from native search today, as Python functions);
3. a call of another stored procedure inside a body: its own fuel, its own charged execution, the allowance checked where Python checks it;
4. `rei/taught.py::run` asks for that kernel, with today's Python path as reference and fallback.

I estimate 150 to 250 lines of Rust and 40 of Python. Crossing between Python and Rust once per call is cheap enough (d) that the searches need no change.

**Expected factor.** On one loop program with similar operators the kernel needs 161 ns per visit and Python 2,596 ns: 16 times. Not measured on real bodies, which
cannot run natively yet, so I plan with 10 to 16.

| | today | with native bodies | whole solve |
|---|---|---|---|
| CURRICULUM-2's TAUGHT | 68.3 s | 9 to 11 s | 6 to 7.6 times faster, 1.1 to 1.4 times BASE |
| relevance stage | 41.1 s | about 36 s | 1.13 times faster |

It changes wall time only: same values, errors and charged work, so no solve is gained under a work budget. Gate: every recorded body and random ones equal in value,
error, visits and executions, then dev592 rows identical.

**Requirements from lang-str** (who maintains `rei/taught.py`; no change to `run()`, the helpers' format or the two operators is planned):
- Equivalence tests must include bodies that raise: the numeric bound, `d_nth` out of range, and fuel shared across helpers.
- Do not assume few distinct programs per process. An idea in CURRICULUM-2b's next steps (not approved) would create many short-lived bodies, so any cache of parsed bodies must be bounded.

**Recommendation: build it only if CURRICULUM-2b passes.** If procedures stay off it saves nothing, and with the repair it saves 13 %. The next section has a larger saving.

## Python against Rust in a normal solve

Today's single-shot default, share of wall time:

| | tasks | reference s | wall s | Rust | Python |
|---|---|---|---|---|---|
| dev592 | 50 (every 12th) | 394.5 | 147 | **18 %** | **82 %** |
| text | 30 (`strings_dev`) | 122.2 | 48.5 | **13 %** | **87 %** |

- A second dev592 run, slowed by other work on the laptop (279 s), gave 18 % too. Per task the Rust share runs from 4 % to 64 %, median 17 % and 13 %.
- Rust includes conversion at the border and the Python functions it calls back, so its true share is slightly lower. The timers add little: without them the two sets took 155 s and 48.0 s.
- In the lifelong profile (BASE above, 12 tasks) Rust has 58 %. The single-shot stages added since are mostly Python.

Where the Python time goes, from a sampler (share of the solve; the parts do not overlap):

| innermost code | dev592 | text |
|---|---|---|
| NEURO-C2's scoring in plain Python (`neuro_c2.py`) | 25 % | 6 % |
| finding the cached native kernel before each execution (`native_exec.py`) | 12 % | 13 % |
| serializing values to compare them (`json` encoder) | 11 % | 10 % |

These shares include native calls made from the same line. The kernel lookup is the cheapest target: about 40,000 executions per dev592 task each rebuild a tuple of all operator
identities (8 to 11 µs) before a native execution of about 6 µs. A lookup keyed by a table version, in Python only, could save up to about a tenth of every solve.
By the same limit, no port of a single part gives a large factor: even free NEURO-C2 scoring is 1.3 times on dev592.

## Limits

The relevance stage was measured at `457af02`. Since `848fe78` it uses a task's declared types, so expect more body calls on typed tasks with several arguments. The 12 tasks here declare none.
12, 50 and 30 tasks, one laptop. A Verda run of the same scripts would settle the shares on the machine used for scoreboards. The sampler attributes time in Rust to the Python line that called it.
A variant that timed calls from Rust back into Python distorted the times and was discarded.

Files: `profile_solve.py` (exclusive timers), `replay_bodies.py`, `sample_solve.py`, `profile.json` (totals), `tasks.json` (task ids).

## Annotation (2026-12-23): the hidden-helper fault

This is annotation only. The verdict and every number above are unchanged.

- **The fault:** this experiment solved with learned procedures hidden from ordinary search (rei/relevant.py
  `installed()`, `taught.HIDDEN`). Under that setting, a kept library entry (a list piece) that calls a learned procedure
  stops running, because its helper is hidden. sm0 found this; LESSONS-3 measured it.
- **What it means here:** where the run kept such pieces, results that depend on them may be understated, and a
  negative result may be more negative than the mechanism deserves. How much is not known: whether any kept piece here
  called a procedure is not recorded.
- **Since 2026-12-23**, rei/taught.py keeps such helpers visible by default (`taught.HELPERS`; see
  experiments/LESSONS-3/RESULT.md). The behavior is identical whenever no library entry calls a procedure.
  `REI_TAUGHT_HELPERS=0` restores the behavior this run had, for exact replays.
