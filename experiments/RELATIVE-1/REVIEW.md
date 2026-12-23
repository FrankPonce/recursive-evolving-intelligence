# RELATIVE-1: review of the build (auditor, 2026-12-22). Before any run on judged material

**Reviewed:** `67d430c` on `claude/relative-1-build` (lang-str), merged here with `82a2cbe` (the amendment's correction and
`routes.py`; no code). Base the branch was cut from: main `19f7952`. Against the freeze `31ee713` the build changes two
files: `rei/deduce.py` (+131, -4) and `tests/test_relative1.py` (new, 255 lines). The five frozen files (`RULE.md`,
`verda_relative.sh`, `verdict.py`, `r60_summary.py`, `crowding.py`) are byte-identical to the freeze.

**Verdict: the build matches the contract of RULE.md as amended. It may be run.** Nothing below asks for a change.

## Checked against the contract

| contract | found in the code | |
|---|---|---|
| only deduce and the switch | two files changed; no operator, kernel, native or profile change | ok |
| switch off: results and charges unchanged | every new branch is behind `RELATIVE and ...`, which reads no clock when off; the three exits that returned `None` now return `_answer(None)`, which does nothing; no other line of the search moved | ok, by reading; and `test_1_off_is_main` compares programs and units with values taken from main's deduce on 14 cases |
| environment variable, both profiles | `RELATIVE = os.environ.get('REI_RELATIVE') == '1'` at import; the code is in `deduce()` itself, which both profiles call; WITNESS-2 swaps `candidates_for` only, so it does not bypass it | ok |
| on the input: after the other cores, returned at once | the depth-0 block sits after the ordinary and the induction candidates | ok |
| behind steps: one pass per depth, first fit kept, returned only where deduce returns nothing | pass at the top of depths 1 and 2 while nothing is kept; every exit without an answer returns the kept fit; all 8 return statements of `deduce` read | ok |
| guard | an aggregate with fewer than two distinct values across the cases is skipped before any try | ok |
| orders: 6 aggregates, 6 comparisons, 5 map bodies | as in RULE.md, `A - v` included | ok |
| the aggregate is of the list the core reads; reverse inside the rows | `[agg, X]` substituted with the chain; only the first argument of `zip` is reversed | ok |
| filters with duplicates | the fit test walks the kept elements against the output in order; it does not use leftmost labels | ok, better than deduce's own |
| counter | `tries` per candidate tested, `units` by the meter around each pass, `answers` when a relative program is returned | ok |
| charging | candidate tests go through deduce's own `execute` and `run`, which work mode meters | ok |

## Tests

`tests/test_relative1.py`: 10 tests, run here on the Python backend (no native build in this worktree): **10 pass,
38 s.** The builder reports 51 on native3 and 21 on the Python backend for the runner's two unit commands. They cover
the six items of RULE.md plus the amendment's one, and the amendment's test claims only the narrow guarantee, as the
correction requires. Two spot checks of my own on tasks I made up: a filter "less than the last element" on the input,
and a map "minus the smallest" behind two steps: not found with the switch off, found and fitting with it on.

The builder's reach note under the amended order (33 made-up one-step tasks, deduce alone, 2 s): switch off 4 right, 3
wrong, 26 without an answer; amended build **29 right, 3 wrong, 1 without**; the rejected prototype 28. The 3 wrong
are wrong with the switch off as well.

## Risks the run will have to show (none is a fault in the build)

1. **The three routes of the amendment's correction** stay open by design. `routes.py` reports them after the run.
2. **A fallback uses up deduce's whole share** (deduce first goes on looking for its own answer), and it pre-empts the
   stages after deduce. Where a later stage is right today and the fallback is wrong, a task is lost. Lines 1, 2, 3 and
   6 count this.
3. **The two-step pass can be long.** With some hundred two-step states and up to 36 tests each, it can take what is
   left of deduce's share before those states' own cores run. It is bounded by the deadline, and deduce rarely reaches
   depth 2 with time to spare; `crowding.py` shows the work.
4. **Wrong fits among relative rules.** Several comparisons can fit the same 8 cases; line 5 allows 2 new wrong of 30.

## Not checked

The native backend (not built here), the lifelong path beyond the learn-keep-run test, and anything on judged
material: none has been run by anyone.

## For the run

Stage this commit; `BASE` is main `19f7952`; `R60` is the custodian's file with SHA-256 `5147b592...fce6e4`; set
`REPO_COMMIT`. `SMOKE=1` first. After the run: `verdict.py` (in the runner), then `routes.py OUT`, then the custodian's
`r60_summary.py`.

## Addendum: the builder's replacement commit `52507c4` (2026-12-22, same day, before any run)

The builder replaced `67d430c` by `52507c4`, which merges `82a2cbe` and changes only the unit test and `REACH.md`.
Checked: `rei/deduce.py` is identical to the reviewed `67d430c` (0 diff lines); the five frozen files are identical to the
freeze; the amendment, `routes.py` and the material record are identical to `82a2cbe`. The one changed test now claims
exactly the narrow guarantee of the amendment's correction: an ordinary answer behind a step, reached within a
2-second share, is returned although a relative candidate behind a step fits and is met first; it asserts nothing about
fits on the input or later stages. The 10 tests pass here on the Python backend. **The verdict of this review stands for
this commit; the commit to run is the one that carries this addendum.**
