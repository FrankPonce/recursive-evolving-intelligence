# Amendment 1 (2026-12-23): the picker gets a limit

**Status: prepared, not launched.** `PLAN.md`, `gate.py` and `verda_gate.sh` stay as frozen at `e85f5f4`, and so does the rule. This changes the code under test. It becomes the freeze for every part launched from the commit that adds this file.

**Known when this was written:** the result of `unit-last` from `e85f5f4` (job tdv) and tb3's rows. The results of `single` and `unit-first` were not known.

## What happened

`unit-last` failed on two modules that pass in main:

- **`test_work`, a real defect.** A solve with an allowance of 0.5 s used 0.673 s. The ordinary stages stop at 80 %, then the picker ran in full and its whole cost was charged at once, without a check that it fits.
- **`test_scheduler`, two outdated expectations.** They ask for a reserve of 0 and 0.2 s. With the textbook placed last its own 0.2 s comes on top, as intended.

## It is not limited to small allowances, or to `last`

The picker's cost grows with the length of the lists, and nothing bounded it. Measured on made-up tasks, five cases each:

| list length | allowance | picker's cost | `first`, whole solve | without the textbook |
|---|---|---|---|---|
| 6 | 0.5 s | 0.57 s | 0.62 s, no answer | right after 0.21 s |
| 60 | 10 s | 7.2 s | 8.5 s, right | right after 2.7 s |
| 250 | 10 s | 31 s | **32.4 s, no answer** | right after 4.1 s |
| 3000 | 10 s | 316 s | not run | not run |

`first` pays the picker before anything else, so it can lose tasks REI solves today. `last` meets it only on tasks the ordinary stages did not solve. In real time the picker alone took 14 s on lists of 250 on a laptop. **`first` can pass
the unit suites and still have this defect.**

The development tasks have short lists. On the 724 and F0-F7 the picker never cost more than 1.81 s and no solve went over its allowance.

## The change

The picker may use at most a fifth of the allowance, and never more than is left. When the next step would exceed that, it stops, the solve goes on without functions, and the row says `picker_stopped`. The same limit holds in real
time, counted in the same units. A task with long lists can still lose up to a fifth of its allowance.

Below the limit nothing changes: same work, same charge, same functions. `limit_check.py` finds no row at the limit among tb3's 724 and 1,184 tasks, in either arm; the least room left was 0.19 s.

Tests: the scheduler's two tests about the reserve and the allowance test now run with the textbook off, first and last. New tests cover small allowances and lists of 60, 250 and 3000 numbers.

## What has to run again

| part | from this commit |
|---|---|
| unit-first, unit-last | **again**, both |
| single | **again.** Every row of `today`, `first` and `last` must equal the row from `e85f5f4`, on the 724. If not, the cause has to be found before any verdict |
| life-*, wall-* | not run yet: launched from this commit |

Comparison of `single`: `python3 experiments/TEXTBOOK-3/check.py same OLD/single/raw first NEW/single/raw/first` (absolute path for NEW), and the same for `last` and `today`.

The verdict uses only parts from this commit. The results from `e85f5f4` stay on record: `unit-last` **failed**.
