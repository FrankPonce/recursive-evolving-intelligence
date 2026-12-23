# SELECTION-COUNT: result (2026-12-22): the line closes

**Rule** (`DEFINITIONS.md`, frozen with `count.py` in 50f7abb before the run): strict under 15 of 406 closes the line.
**Run:** once, on the owner's laptop, one worker, under a second. Output: `results/counts.json`.
**Material:** the 406 dev592 tasks today's default fails, the BUILDERS-AT-STEPS list. The script's integrity check
counted (592, 184, 2, 406) in `rei-build/sw1` ss_DEFAULT rows against the eight S io files (SHA-256 prefixes 88e6da94,
83c2555f, bb806864, 946ac954, b26f4dd1, 8322d077, b997d32e, b36f3fb9). Visible cases only.

## Verdict under the frozen rule: the line closes (strict 1 of 406)

| count | tasks |
|---|---|
| failed tasks (integer-list input on every visible case) | 406 (406) |
| loose: prefix / suffix / one element of the input or its sorted or reversed forms, at a varying length or position that is not the length plus a constant | **6** |
| strict: that length or position is one fixed small number program on every visible case | **1** (a suffix of the sorted input) |
| ambiguous: loose only through repeated values | 0 |
| chance control: strict after shuffling the numbers across cases, 20 fixed seeds | mean 0.0, min 0, max 0 |
| strict tasks RELATIVE-1's form would express (visible cases) | 0 of 1 |

## Reading
- **The pattern is nearly absent from dev592's failures.** Only 6 of 406 failed tasks are even a selection of a
  prefix, suffix or element at a varying cut, and only 1 of those cuts is a small number computed from the list.
- So the parts written for the lesson material select by a computed number much more often than dev592's failures do.
  The gap that note saw belongs to that material (one author's habit, as the note warned). On this evidence it is not a
  main gap on dev592. That agrees with BUILDERS-AT-STEPS, which also found joins are not the main gap.
- RELATIVE-1's form expresses none of the strict tasks. Its filters and maps compare elements, and a cut length is not
  that.

## Limits
- One fixed list of views and number programs: a selection by another number, or through another view, is missed. A
  wider list would raise the loose count at most to tasks of this shape, and there are only 6 loose tasks to widen from.
- Development material written by same-vendor model sessions; visible cases only (2 to 6 per task).
