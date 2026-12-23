# NATIVE-CORE: the core of REI in Rust (stage 2 of `../PY-TO-RUST/ROADMAP.md`)

**2a, 2b and 2c are written and passed all their tests (job `core4`, 31 of 31 files). Their common gate is frozen: `GATE.md`, 2026-12-22. 2d and 2e are not started.** `core3`'s one failure (`cache_build_calls`) was an effect of the order in one process: two passes in Python alone differ in the same way.

**This saves time and adds no solves at the same work budget.** Charges stay as they are.

## What is left after the first ports

NATIVE-ROW-POOLS is adopted (lifelong 19.3 % less). NATIVE-NC2's arithmetic (3a) and stage pools (1b) are both in use. The `ptr1` profile is then out of date, and its shares cannot simply be scaled: the core functions ran partly inside the
ported parts. So I profiled NATIVE-NC2's tree (`5d0c8da`) on **36 of the 724 tasks**, every 20th, work 10 s, one worker, laptop, 50 s of solves. **Small sample: good for the order, not for exact shares.**

| single shot, per cent of solve time | `ptr1`, before | now |
|---|---|---|
| Python in all | 86 | **63** |
| JSON text (`cosmos.dump`) | 17.1 | **19.5** |
| single executions: Python around the kernel, charges included | 8.8 | **13.9** |
| single executions: Rust, of which about 60 % reads the program again | 5.2 | 9.6 |
| work meter (`charge`), mostly inside the line above | 6.1 | **9.4** |
| values that NEURO-C2 adds to its pool (mostly JSON) | 6.2 | 9.5 |
| filter scan of DEDUCE (mostly executions) | 6.9 | 11.3 |
| Python enumerator | 22.9 | 1.7 |

These rows overlap. **Lifelong after `row_pools` is not known.** In `ptr1` JSON was 16.6 %, but the pool builds held part of it. Its largest remaining items were the two other pool and graph builds (about 11 %), decompose without `row_pools` and the concept
graph.

**The profile was therefore repeated** as `ptr2`, on main after both ports. Its shares replace this sample (see "Forecast savings").

It has a third arm: **ONE REI's lifelong loop** (`../ONE-REI-2/run.py`, arm ONE), on the same stream, sessions and tasks as today's lifelong arm. Its cost shape is different. From the development rows of its own run (stream S0-S3:XYZW, 800 solves):

- Every solve uses the single-shot stages. The profile confirms that 2a to 2c matter there as much as in single shot.
- Before each solve every learned entry is run on the visible inputs, outside the solve. See the next section.
- The report therefore also lists the time outside solves: choosing the entries on offer, consolidation, learning.

The profile runs 4 sessions, so that it contains one returning family.

## ONE REI's work before each solve grows with what she has learned

**This is a design question before it is a Rust question.** Per solve, the charged work outside the allowance grew 7.8-fold, from 0.017 reference seconds in session 1 (36 entries learned by its end) to 0.132 in session 8 (121 entries). *(The 1.3 and 16.6 I first reported are totals of sessions
of different size, 74 and 126 solves.)* It is still small, 1.5 % of all charged work in session 8, and follows the number of entries at about 0.001 reference seconds each. At that rate it reaches 10 % of a solve's work near 800 entries. The library grew more slowly towards the end (2 to 3 new
entries in each of the last two sessions, both with returning families); new families add more. **The larger cost was not charged at all** (fixed since, `86f4235`; in `ptr2` ranking takes 0.001 s per solve at 71 entries)**:** `Learner.choose` built the table of all entry names again for every entry it ranks, so its time grows with the number of entries times all names in the table (64 more), in the end with the square. With artificial entries on the laptop it
took 0.36 s per solve at 120 entries, 1.3 s at 240 and 5.2 s at 480, against 4.6 s for a whole solve in session 8 on another machine. That is an upper estimate: every artificial entry behaved differently, and entries that behave alike are sorted once instead of twice. What could be saved:

| change | saves | same offers? |
|---|---|---|
| **build the name table once per solve** (a few lines of Python) | nearly all of the ranking time; the square becomes a line | yes by construction, needs a test |
| **cap**: run only about 40 entries, those used before and then the newest | about two thirds of the charged work at 121 entries, and it stops growing. Only 9 of 121 entries were ever used in that stream | no: can lose solves, needs its own experiment |
| **index** of entries that cannot run on the task's inputs | almost nothing: 120 of 121 entries run | yes |
| **index by kind of output**, wrong kinds skipped | not known; these entries now score lower but can still be offered | no |

The first change is on main. I recommended it before any port and the cap only if the library is to grow past some hundred entries. The profile lists both parts by session and extrapolates them to 250, 500 and 1,000 entries. One stream is the whole basis here.

## What the measurements say about the design

**Fewer crossings, not only faster functions.** Making one small text costs about 1.4 to 2.6 µs in Python. A Rust stand-in for the same call took 0.7 to 3.7 µs, because reading the value costs as much as writing the text. That stand-in also evaluates a small program, so a
direct function would be faster, but not ten times. The gain comes from doing **whole loops** in one call: a program over all inputs, a value against all targets, a predicate over all elements. 85 % of the single executions repeat the program of the call before.

This changes the roadmap's picture of one large core port. The first three steps are small, need no new data model and cover most of the time. The data model follows when the stages need it.

## Steps

One commit each, each with a switch `native|python|check` and its own gate.

| step | content | new Rust (lines) | touches |
|---|---|---|---|
| **2a Values and JSON text** | `cosmos.dump` written in Rust straight from the Python value; the property bytes of a value against its targets in one call | 200 | `cosmos` (engine change, recorded), `neuro_c2`, `rei/native_text.py` |
| **2b Meter** | `Meter.charge`, `units`, `check` and `seconds` in Rust on the **same counter dictionary**, so the roughly 130 places that use the meter need no change. `work.Meter()` makes such a meter once the native build is loaded | 200 | `rei/work.py`, `rei/native_meter.py`, `native_factorial` |
| **2c Executions** | `execute` of work mode in one call: charges, run, charges. Beside it `run_all(program, inputs)` and `fits(program, cases)`, which read the program once; used by NEURO-C2, COMPOSE-1, DEDUCE's filter scan and the many copies of `fits` | 230 | `run.rs`, `rei/native_run.py`, `rei/work.py`, 10 stages. `REI_RUN=native|python|check`. The pool tests of COMPOSE-1 and NEURO-C2 are one call per pool; DEDUCE's `fits`, which charges nothing today, uses the same call without charges |
| **2d Library and strict operators** | learned operators run in Rust as the programs they are, strict checks in Rust, so Rust stops calling Python back | 500 | `native_exec`, `strict`, `native_enum` |
| **2e Programs and values as Rust objects** | one shared store for kernel, enumerator and searches; Python holds handles, lists are made only on demand | 1,100 | all native classes |

## Forecast savings

**Forecasts, not measurements,** in per cent of solve time, from `ptr2` (724 single-shot tasks, two lifelong runs of 348 solves; all self-checks passed). Tables: `../PY-TO-RUST/results/ptr2/profile.md`.

| | single shot | lifelong, today's default | ONE REI |
|---|---|---|---|
| **what the steps work on** | | | |
| work meter, all of it (2b) | 10.2 | 5.1 | 12.9 |
| reading programs again for each execution (2c) | 5.1 | about 4 | about 7 |
| JSON text (2a) | 25.9 | 15.7 | 20.8 |
| **expected saving** | | | |
| **2a Values and JSON** | 14 to 21 | 8 to 13 | 11 to 17 |
| **2b Meter** | 6 to 8 | 3 to 4 | 8 to 10 |
| **2c Executions** | 3 to 6 | 2 to 4 | 4 to 7 |
| **2a to 2c** | **23 to 35** | **13 to 21** | **23 to 34** |

- **2a is the largest step in every profile, 2b second.** Order: JSON text, meter, executions. 2a depends on neither of the others; 2c charges its work through 2b.
- **2c is the uncertain one.** Its low end is just at the 3 % the gate asks for. If it fails, it is dropped and the other two stand.
- Assumed parts that a Rust version removes: meter 65 to 80 %, JSON 55 to 80 %; of the program reading, the 83 % of calls that repeat the program before, as far as their callers can be grouped, plus some Python around the call.
- Reading programs was measured for single shot (`crossing.json`). The two lifelong figures are scaled by the number of calls per second.
- The profiler made the runs 12 to 17 % slower, and more so where functions are short. The meter's share is therefore probably somewhat too high.
- The older 36-task sample had JSON at 19.5 % and gave 18 to 39 % for the three steps together. It is replaced by this table.

**What these three steps do not touch:** strict checks (whole function without Rust 5.5 / 16.4 / 12.9 %) and executions on the exact Python path (0.8 / 17.2 / 16.0 %), which overlap. Both belong to **2d, and it matters much more for the lifelong profiles than for
single shot.** Python's garbage collector takes 4.9 / 9.1 / 11.2 %; 2e would reduce it. Today's lifelong default also spends 6.9 % in `WeakSet` clean-up, which the other two profiles do not have. Its origin is not known.

**2e saves little of its own Python time.** It is the ground for stages 4 to 11: without it each ported stage would still turn programs into lists and back. I would build it with stage 4 (decompose), its first user, and not before.

## Repair for real time, part of 2c

**Under a real clock REI still runs the slow Python pools** in COMPOSE-1 and NEURO-C2 (`../NATIVE-NC2/RESULT.md`). Both give the enumerator a share of their time and then test every program found, and build the table, without looking at the clock. A pool ten
times larger then costs the whole budget. Ten times more candidates per second are worth something under a clock only if the testing keeps up. So:

- **Testing:** `fits` over the pool runs in Rust and takes the stage's deadline. It checks it every few hundred candidates and stops there.
- **Table:** building the table (COMPOSE-1) and the scored pool (NEURO-C2) gets the same check.
- **Cap:** the enumerator stops when the pool reaches what the rest of the stage can process in its remaining time, from the speed measured during the call. This applies only if real time is a limit.
- **Work budgets stay exactly as they are.** Reading the stage clock is itself charged there, so the new checks read real time only when it is a limit.
- **Then** the Rust pools are allowed under a real clock as well.

**Written, switched off** (`REI_STAGE_POOLS_WALL=python`): the pool test ends with the stage's real time in both stages, also with the Python pools, and the Rust enumerator can be ended by `Room` (`rei/stage_pools.py`) when the time left is needed for the programs already found.
The constant `AFTER` was set to 1 from job `core4`; at 3 the cap stopped the enumeration with half of the time unused. The table itself is still built in one piece; `Room` leaves time for it. Laptop, older build, 4 s of real time, 4 made-up tasks per stage: no run late, the same tasks solved with both pools. `core4` on Verda, 20 s: the same.

**Test, this case itself:** the three tests of `tests/test_const_compose.py` with 20 s of real time (Rust pools: 66 to 70 s, nothing found) and NEURO-C2 on S0B:S0-B-C-06 (Python pool: solved in 8.6 s; Rust pool: 26.1 s, nothing found). With the Rust pools each stage must end within its
budget plus 5 %, and the tasks solved with the Python pools must be solved. Whether REI solves more under a wall clock is a separate measurement.

## What must be equal, and where it can go wrong

| point | how |
|---|---|
| where the allowance runs out | counter first, then the check, then `WorkExhausted` with the same label. Counters that are only recorded are never checked. Inside an enumeration (`defer`) no check |
| calls back into Python | a learned operator charges its own work. Counters are written to the dictionary before every call back, so both sides see the same state |
| `run_all` and `fits` (2c) | stop at the first error or mismatch, as the Python expressions do; later inputs are neither run nor charged |
| a program changed in place | `run_all` reads the program at each call. **No memory by object identity**, since a Python list can change |
| JSON text | Python stays responsible for anything unusual: whole numbers beyond 64 bits, non-finite numbers, subclasses, keys that are no text, lone surrogates, deep nesting. Key order by code point, floats as Python prints them, non-ASCII escaped |
| errors | same class; the original object when a Python operator raised it |
| strict mode | same counts and details for rejected operations |
| table changes | the kernel is looked up by table version, as NATIVE-LOOKUP does |

`check` runs both ways at every call and compares result or error, charges and strict counts. The native run is undone and Python's counts.

**Wall clock.** Each step is also run with a real-time budget before its freeze, not only under work budgets: identical rows at work 10 s did not show that 1b's faster pool made COMPOSE-1 overrun a wall-clock budget (`../NATIVE-NC2/RESULT.md`).

## Separate small fix: two faults in the older Rust text writer

Not part of 2a, which does not use either faulty path. The older writer (`push_json_str`, `py_float_repr` in `lib.rs`) serves the enumerators, searches, fit scans and native operators.

| fault | Python writes | older Rust writer |
|---|---|---|
| DEL character (0x7f) in a text | `\u007f` | the character itself |
| a float exactly halfway between two texts of the same length, found in job `core1` | the even last digit; at some powers of two (2^-24) the odd one | seen in `core1`: the higher one |

**What could go wrong:** where a Rust text is compared with one from Python (fit scans, concept reach, behavior tables), a right program would look wrong. `render` would give another text, and a value could pass or fail the size limit by a few bytes. Two texts that are both
from Rust still agree on what is equal.

**Effect on stored rows: none found, not fully excluded.** The 724 development tasks contain no DEL. 37 of them contain floats, none with 16 or more digits, which such a tie needs. No stored program in `b601`, `ptr2` or `mhc` contains DEL or uses
`render`. Values that existed only during a search are not stored, so they were not checked. Within REI's limit of 10^12 a tie also needs 5 or more binary digits after the point (for example an odd multiple of 1/32 above 5 * 10^11), which is very unusual.

**Fixed on its own commit** (`even_on_tie` in `lib.rs`): DEL is escaped. For ties it takes the even digit if that reads back as the same float, else keeps the other; this writer cannot hand a value back to Python. Test: `tests/test_old_text_writer.py`. Rows identical to main are still to be checked; in the gate the fix
belongs in every arm, so that it does not count for or against a step.

## Gate and decision

**`GATE.md`.** One job for 2a to 2c together against main, as the main session decided on 2026-12-22. It replaces the earlier plan of one verdict per step; the single steps are timed in single shot for information.

2d gets its own job, 2e is gated with stage 4.

## Order of work

1. Done: the profile on Verda, on main (`ptr2`), and the forecasts from it.
2. Done: 2a, 2b, 2c, each compiled and tested on Verda (`verda_build_test.sh`). **Now:** their gate (`verda_gate.sh`).
3. 2d, sized from the lifelong profiles.
4. Stage 4 (decompose) with 2e.
