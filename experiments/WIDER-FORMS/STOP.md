# WIDER-FORMS: stopped before any solver code (2026-12-22)

**The stop condition is met.** [PLAN.md](PLAN.md) and the go-ahead both say: build only if at least 6 of FORM-CHECK's 9 concepts have a body outside **every
route in MAP.md**, not outside the fixed pools alone. FORM-CHECK (`02833cd`, `claude/form-check`, Addendum 1) counts:

| reading | of 9 | needed |
|---|---|---|
| outside the enumerators' pools only | 8 | not the reading this plan uses |
| **also built by no component (induction, deduce, const, decompose, compose, NEURO-C2)** | **3** | **6: stop** |

FORM-CHECK calls 3 a lower bound, since each component was handed the body's step alone with 10 s. The condition was fixed before the count, so it stands.

## The ceiling on the 724, checked separately

`census.py` sorts today's default rows (`rei-build/sw1`, PEER-METER's check) by the shape of the visible cases. No search; counts only.

| shape of the visible cases | failed (464) | failed with more than 1 reference second left (347) |
|---|---|---|
| map or running value (same length, no reordering) | 70 | **19** |
| filter (items kept in order, not always a prefix or suffix) | 19 | **15** |
| filter after reversing or sorting | 20 | 18 |
| length changes by a constant | 64 | 48 |
| a reordering, one item out, or not an integer list | 22 | 4 |
| none of these | 269 | 243 |

- The planned stage applied to the input itself fits the shape of **34** tasks. One structural step first could add up to 66 more, on half of 1.2 seconds.
- Same-length failures rarely have work left: 51 of 70 end with less than 1 second. A last stage reaches the tasks with the wanted shape least.
- 243 of the 347 have none of these shapes. Their unspent work cannot be used by row bodies.
- A shape is necessary, not sufficient, so these are upper bounds on what the stage could solve. +5 with no wrong answers was possible but not likely.

## On the plan's choice

Row bodies over position questions was right: the probe found 4 of 12 rules as whole lists and 1 of 12 as tables. The weak point was the placement, not the body search.

## What the two counts point to instead (not a plan)

For 5 of the 9 concepts a component builds every body **when it is handed the step**, yet no search found the concept, and none of the 9 programs lies at a level
her search completes. The missing part there is reaching the step, or trying the builders at it, more than a new kind of body.
