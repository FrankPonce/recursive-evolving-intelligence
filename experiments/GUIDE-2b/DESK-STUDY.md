# GUIDE-2b desk study (2026-12-22): what would a guide cost to reach 5x? POST HOC, on val

**What this is:** reading only. No new guide run and no test rows. Everything below is computed from the stored val
replay rows of rei-build/gd4 (228 targets, 57 worlds) and is **post hoc**: variants are picked on the same val rows,
which is optimistic.

**What it is not:** a val factor on generated targets is the work to rebuild a target in a recorded search. It is
**not a solve rate**.

Files: `desk/sweep.py`, `desk/sweep.json`, `desk/tree_bench.rs`.

## 1. Factor against scoring cost (flag_share applied correctly)

**How the work is computed:** work = picks + (scored × cost per choice + built values × cost per value + per-target
cost + in-task time) / t_native, with t_native = 2.24 µs per executed native candidate.
- Values the kernel cannot encode cost Python time, as the plan defined (column "flagged at Python").
- Or, if the feature kernel covered every value kind, native time (column "all native").

**Best variant per arm at each cost** (factor, 95 % interval over worlds):

| arm | cost per choice | per target as measured, flagged at Python | per target as measured, all native | per target 0, all native |
|---|---|---|---|---|
| TREE1 (measured 6.05 µs, 3.8 ms per target) | 0.3 µs | 1.37 (1.00–1.92) | 4.22 (3.26–5.49) | 5.94 (4.46–8.06) |
| | 0.1 µs | 1.62 | 6.70 (5.16–8.72) | 12.0 (8.8–16.5) |
| | 0.03 µs | 1.74 | 8.66 (6.63–11.4) | 20.2 (14.3–28.7) |
| | 0 | 1.80 | 10.0 (7.7–13.2) | 31.1 (21.2–45.7) |
| SOFT (2.49 µs, 0.1 ms) | 0 | 0.55 | 3.72 (2.78–5.05) | 3.78 (2.82–5.13) |
| PRE (0.03 µs, 23.5 ms per target) | 0.03 µs | 2.10 | 2.52 (2.07–3.07) | 11.1 (8.3–15.2) |
| | 0 | 2.24 | 2.69 | 16.0 (12.0–21.6) |

**Break-even cost per choice:**

| arm and setting | for 5x | for one full level (16.6x) |
|---|---|---|
| TREE1, all native, per target as measured | **0.21 µs** (0.11–0.36 by the interval's bounds) | not reachable |
| TREE1, all native, per target 0 | 0.38 µs (0.25–0.62) | **0.05 µs** (0.016–0.10) |
| TREE1, flagged values at Python cost | not reachable at any cost | not reachable |
| PRE, per target 0, flagged at Python | 0.13 µs (0.06–0.23) | not reachable |
| PRE, per target 0, all native | 0.20 µs (0.12–0.34) | not reachable; upper bound reaches it at 0.02 µs |
| PRE, per target as measured | not reachable | not reachable |
| SOFT | not reachable (upper bound only at about 0.001 µs) | not reachable |

**What blocks it:** two things, before the scoring cost:
- the values the kernel cannot encode (a third of all values on val, all of them on 48 of 228 targets);
- PRE's 23.5 ms per target.

With both removed, TREE1's ranking (34x on picks alone) survives the charge only if scoring a choice costs about a
tenth of one native candidate.

## 2. What TREE1 needs per choice

- **The model** (`arms.Trees`; the val choice kept all 200 trees): 200 boosted trees of depth 3 over about 560 binary
  features, so 600 bit tests and 200 leaf additions per choice.
- **The features** (`arms.features`):
  - per argument slot (3): the value's 14 property bits, its kind (4), present (1), and 41 card relations held;
  - the operator's descriptor (about 130 bits);
  - per slot and relation, "the card requires it and it holds" and "... and it is violated" (2 × 123 bits).
- **What is per value, computed once:** the property bits, the kind, and the held and defined relation counts against
  the target. The kernel already does this for encodable kinds (0.32 µs per value with relations, on the run machine).
- **What is per choice:** a gather from the argument values' words plus the operator's descriptor. The interaction bits
  are word-wide ANDs: the operator's requirement mask with the value's held or violated mask. Nothing needs the parent
  search state; it is incremental by value.
- **What is missing natively:** values the kernel cannot encode (kind 3: floats, bools or floats inside structures,
  integers beyond 2^62) are computed in Python at 182 µs each.
  - In Rust, their bits and relations cost the same order as the encoded kinds (about 0.3 µs), once the encoding covers
    them [guess, from the kernel's measured cost].
  - Their share decides everything above: without it, no cost per choice reaches 5x.
- **Per target:** today 3.8 ms for TREE1 (numpy set-up) and 23.5 ms for PRE (per-target table). Natively, only the
  target's own encoding is per target: microseconds [guess].

## 3. Microbenchmark (laptop, one thread; an order of magnitude only)

`desk/tree_bench.rs`, built with `rustc -C opt-level=3`, uses a stand-in: random trees and values of the same shape
(200 or 50 trees of depth 3, about 560 features, 50,000 values, 2 million choices). Results per scored choice:

| how the features are read | 200 trees | 50 trees |
|---|---|---|
| each feature read lazily from the value words (random branches, cache misses) | 5.7–5.9 µs | 1.0–1.3 µs |
| the choice's features gathered into a local bitset once (word shifts), then branchless walks | **0.41–0.53 µs** | **0.11–0.21 µs** |

- The laptop is not the run machine. The ratio to the Verda t_native (2.24 µs) is only indicative.
- Random trees and data are a worst case for branches.
- Whether 50 trees keep TREE1's ranking was **not** measured: the val run kept all 200, so the 50-tree ranking is
  unknown.

## 4. The train/test representation mismatch

**What I checked in split.py and the generator, on fresh generated records:**
- 110,000 programs at depth 2 or more (12 base worlds and 6 taught worlds, caps 20,000).
- The only case where one skeleton (constants replaced) has several families is a program whose **whole body is a
  constant expression**. Its skeleton is `K`, but `family()` hashes the constant's own sub-terms.
- Such programs cannot be targets: their outputs are constant, and constant targets are skipped.

**So the mechanism behind gd4's 4 matches is not reproduced** at these sizes. The run used level-4 base records of
300,000 candidates, and its records stayed on the run machine.

**What makes a future split fail before the run instead of after:**
- `tools/split_precheck.py OUT` runs the same `replay.overlap` on the ACTUAL records right after the records step,
  before training, and stops if any share is not 0. In gd4 that would have stopped at minute 22 instead of 265.
- `tests/test_split_overlap.py` checks the invariant on fresh small records (16 base worlds; passes) and asserts that no
  target is a whole-constant program. It would not by itself have caught gd4's case, which needs the run's own record
  sizes; the pre-check does.

## Answer

**Is a native guide worth a new pre-registered experiment? Not yet.**

**The number that decides it:** a native TREE1 scorer, with every value kind encoded natively, measured on the run
machine at **0.21 µs per scored choice or less** (the 5x break-even with today's per-target cost). On the laptop, 200
trees take 0.41–0.53 µs and 50 trees 0.11–0.21 µs, and the 50-tree ranking is unmeasured.

Even at 5x, the gain is about what ASK-RETRY measured for 6 times the work: 15 of 410 failures, opened on generated
targets' terms, not a solve rate.

**Reopening condition (main session, 2026-12-22):** first BUDGET-60 (0a78dc1) measures what 6x the work buys today's
default REI on real tasks; if that is small, the native guide is closed whatever the scorer costs. If it is large,
measure two cheap numbers before any plan: TREE1's 50-tree ranking on val, and the native scorer's cost per choice on the
run machine against 0.21 µs. The split pre-check on the actual records is mandatory in any future guide runner.

**Closed (2026-12-22):** BUDGET-60 (`experiments/BUDGET-60/RESULT.md` on main) found 6x the work opens 23 tasks, only 5 of them from the mainly forward-search stages a guide would speed up; the native guide is closed as designed.
