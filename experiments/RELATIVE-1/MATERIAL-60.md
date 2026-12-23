# RELATIVE-1: the 60 fresh tasks, as reported by the custodian (2026-12-22). Counts and hashes only

Written by mbx from `SPEC-60.md` (`7297b7d` on `claude/past-four-blocks`). The auditor and the builder have not seen the
tasks or the key. This file adds a record after the freeze (`31ee713`); it changes nothing in `RULE.md` or the runner.

| file | SHA-256 |
|---|---|
| `R60-io.json` (to the main session only) | `5147b592b3bf60d9854c531682383debe4906eede07e76b3c6f82e3e3bfce6e4` |
| `R60-key.json` (stays with the custodian) | `6baa9fa6a340a09f9cc532c8afd6af56cef1a546979e1955c493f07ce7e84729` |

**Every check of the specification passed for all 60; no requirement was relaxed.** A second script sharing no code with
the generator confirmed it from the written files.

| | half 1, needs the form (30) | half 2, traps (30) |
|---|---|---|
| kind | 15 filters, 15 maps | 20 filters (v>c 8, v<c 8, even 2, odd 2), 10 maps (v+c 5, v-c 4, v*c 1) |
| with a step / without | 15 / 15 | 10 / 20 |
| aggregates | sum 4, length 7, largest 6, smallest 5, first 4, last 4 | |
| comparisons | > 3, < 3, >= 3, <= 2, == 2, != 2 | |
| map forms | 3 each of the five | |
| trap type | | V 13 (all filters), K 17 (7 filters, 10 maps) |

**Freshness.** 14 distinct candidate rules matched a development task and were replaced (dev592 7, dev83 7, SM55 0); 4
more repeated a rule already in the 60. dev592 was checked by its reference programs on 40 fixed inputs (run
automatically, counts only) and, like dev83 and SM55, by whether the new rule reproduces all of a development task's own
cases; dev83 and SM55 have only that second check.

**Two checks the custodian added beyond the specification:**
1. within the family (relative rules for half 1, constant rules for half 2; no step or the task's own step), every rule
   that fits the 8 visible cases gives the reference's answers on all 32 hidden cases, so the right answer is determined
   within that family;
2. half 2 filters also keep some and drop some elements in at least 4 visible cases.

**Limits of the material, to be read with the result:**
- Map traps can only be type K. For v*c the only trap found is c = -1 with an aggregate of 0 (1 task). Even and odd
  traps are all type V and all 4 have a step.
- **Visible inputs are selected, hidden inputs are plain draws.** To make the constant determinable, the visible inputs
  of threshold traps often hold values next to the constant; visible inputs in both halves were selected from the
  profile, some with one element set. So the visible cases are more informative than chance draws would be, in both
  halves. This favors any solver that fits the visible cases correctly; it does not favor the switch over the base.
- Same-vendor author who knew the form.

**Disclosure by the custodian:** before the request mbx had read the PAST-FOUR scripts, `GAP-COUNT.md` and REI code, and
knew the gap-count totals (v>first 6, v>last 1, v<last 1). mbx did not open any of them while writing the tasks and did
not look up the 8 tasks. The specification asked for tasks written "without reading REI's code"; that held during the
writing, not before it. Recorded as a deviation from the letter of the specification, not as a breach of custody.

**Empty inputs (confirmed by the custodian after the first report):** 0 of the 2,400 cases, visible and hidden, and no
list is empty after its task's own step, so the aggregate always has a value. Nothing was redrawn; `R60-io.json` is
unchanged. The key also exists in the summary script's format (`R60-key-summary.json`, SHA-256
`c4f05d7904b3adc67453d0fc0cda2c34df45f3cc3674946aa00e052b2ac8b451`, with the custodian); for the trap half its "aggregate"
is that of the first relative rule fitting the visible cases. The custodian ran `r60_summary.py` from `31ee713`: self-test
passes, and a dry run with made-up rows passes the three gates with the expected subgroup sizes (15 / 15, V 13, K 17).
