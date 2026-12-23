# SELECTION-COUNT: definitions and rule (frozen with `count.py`, before the run)

Question (from `docs/research/past-four-blocks-2.md` at 4f0d7a8): many lesson parts REI missed select part of a list with
a number computed from that list. How often do her failures on dev592 look like that?

**Material.** The dev592 tasks today's default fails: the 406 tasks with no program in the rows BUILDERS-AT-STEPS used
(`rei-build/sw1`, ss_DEFAULT; `count.py` stops unless it counts tasks, right, wrong and no program as 592, 184, 2, 406).
**Visible cases only**: the loader keeps `cases` and drops `hidden`. Nothing from dev83, SM55 or hidden cases. Totals
only: no task text or program leaves the script. A count, not a build, and no REI change.

**Scope.** Only tasks whose input is a list of integers on every visible case can qualify; the rest count as neither.

## 1. Loose
The output is, on every visible case, one of:
- a **prefix** of a view of the input (number: its length);
- a **suffix** (number: its length, or its start position);
- **one element** (number: its index, or its index from the end).

The views are the input, its sorted form, its reversed form and its sorted-descending form. In addition, that number
**varies** across the visible cases and is **not the input's length plus a constant**. This also contains cuts by a
condition on elements, such as "until the first zero" (a prefix of varying length).

## 2. Strict
A loose task where the number equals, on every visible case, one number program from this fixed list, computed from
the input (the original list, for every view):
- bases: sum, largest, smallest, first, last, and the count of elements that are even, odd, positive, negative, zero,
  nonzero (on an empty list only the sum and the counts exist);
- each base alone **plus a constant in −2..2** (0 is the base alone), **halved** (b // 2 and (b + 1) // 2), or **as a
  remainder** (b mod the input's length).

## 3. Ambiguous
A form in which some visible case fits at **several positions** because of repeated values (one element that occurs
more than once). Such forms never count toward strict. A task on this line is loose only through such forms. Reported
on their own line, together with how many of them a number program fits under some choice of positions (at most 4,096
choices per form).

## 4. Chance control
For each loose form, the per-case numbers are shuffled across the task's visible cases (20 fixed seeds, Python
`random.Random('<seed>:<task id>')`). The strict test is then applied to the shuffled numbers. Reported: the mean,
minimum and maximum strict count over the 20 seeds.

## 5. RELATIVE-1's form
Of the strict tasks: does RELATIVE-1's form already express the output? That form is a filter `v (cmp) A` or a map of v
and A, with A in {sum, length, largest, smallest, first, last} of a view of the input. A must take at least two values
across the cases, the comparisons are > < == != >= <=, and the maps are v−A, A−v, v+A, v//A, v mod A. The check is made
on the visible cases, on the four views (an approximation of RELATIVE-1's chains of depth 0–2). For tasks whose outputs
are single numbers it **cannot be told**, and they are counted on their own line.

## 6. Rule (fixed before the run)
- **Strict under 15 of 406 closes the line.**
- **15 or more and clearly above the chance control** means the line may get a plan with its own rule. "Clearly above"
  is defined here as more than the largest of the 20 shuffled counts AND at least twice their mean.
- Anything else closes the line.
- No build follows from the count itself.

## Limits
- The views and number programs are one fixed list; a task selected by another number is missed, and a coincidental fit
  on few visible cases counts. The chance control estimates that second effect.
- Development material written by same-vendor model sessions.
