# WIDER-FORMS: bodies over named row entries (DRAFT, not frozen; no code until FORM-CHECK's count)

**Stop condition:** if FORM-CHECK finds fewer than 6 of the 9 concepts outside today's pools, nothing is built. The count should cover every route in `MAP.md`, not the fixed pools alone: I1 and CONST-1 joined
the single-shot profile after those concepts were last tried.

## Method chosen: row bodies, not position questions

| | row bodies (chosen) | position questions |
|---|---|---|
| window, index and filter forms | yes, with operators REI has | yes, and also relations to the whole list (x - min, above the mean) |
| search cost | "x > left" has 3 nodes over named entries | the entry must first be fetched from the list: even x + i needs 5 levels. **1 of 12 made-up rules solved as tables, against 4 as whole lists** |
| ordinary solves displaced | none (runs on unspent work) | the table needs a solve of its own; three stages do nothing on it |
| new code | one body search (Python and native), one stage | table builder, a new recorded operator, typed inputs in every stage |

**The paper** (arXiv 2408.12212, method and totals only, read through a filter that left out tasks; code and tasks not opened). Confirmed: one fact per position, same solver (Popper), 52 % against 14 % on lists at
60 minutes. The authors say the background relations differ. On strings, the undivided form was better (79 % against 71 %). Its solver looks up any position directly; REI's does not, so the gain need not carry over.
Kept from the idea: one small question per position, and keep/drop labels.

## What is missing, from the operators' own grammar

Every row operator REI has, times the results it accepts, minus what `MAP.md` shows as covered:
1. **Index map:** number from {i, x}.
2. **Index filter** that reads x as well: yes/no from {i, x}.
3. **Window filter:** yes/no from {left, x, right}.
4. **Two-way number bodies** for maps over x, {i, x} and {left, x, right}: "if test then A else B".
5. **Running value with a condition:** the same body over {previous output, x}.

Tests are comparisons, equality, remainders, and two of them joined by "and" or "or". **Left out, because they need a new operator:** windows of other widths, and entries computed from the whole list. That is a second step.

## How bodies are found cheaply

- **Rows and labels** come from the visible cases. For filters, `rei/witness.py` gives the kept and dropped rows; positions it cannot decide stay open. Contradictory rows end a family at once.
- **One bank per set of rows:** number bodies over the named entries and small constants, smallest first, one per behavior on the real rows.
- **Join instead of enumeration:** for a target y and a bank body A, the needed B (y - A, y / A, ...) is looked up. Constants in comparisons come from the gap between kept and dropped values, in one pass. So a bank of size
  3 reaches bodies of size 7.
- **Typed:** numbers and yes/no values are separate; charged by the existing counters. Python is the reference, the native version must match program, order and charges exactly.
- **Acceptance:** at least 8 distinct rows, for filters 3 kept and 3 dropped, every visible case correct, smallest body first. A two-way or joined body needs 4 rows on each side.

## Where it runs, and how it avoids LANG-2b's loss

LANG-2b's induction ran inside deduce and took work from stages that paid better: 256 exams against 286. Here the stage runs **last, after NEURO-C2, only when no program was found, only on the base allowance's unspent
work**. A solve that succeeds today cannot change; a gate checks it row by row. Half the work goes to the input itself, the rest to one structural step before the body. The price: it cannot help the 114 tasks that end with nothing left.
The first iteration is **single shot only**. In the lifelong profile a new solve is stored and changes later solves, which needs its own measurement.

## Measurement (one iteration; the main session launches on Verda)

1. **The 724, work 10 s.** Score = extra right - 2 x extra wrong. **Needed: at least +5 in total, and none of the sets dev592, dev83 and SM below -2.** Gate: every task solved today has an identical row.
2. **Acquisition on made-up concepts, frozen before the native code.** 48 concepts drawn at random by a script from the grammar above: 24 with a body inside today's pools, 24 outside, half after one structural step.
   8 visible and 32 hidden cases, 3 case sets, correct = exact on 2 of 3. **Needed: at least 8 more of the 24 outside, none lost inside, at most 2 extra wrong.** The script draws from the grammar the stage searches, so this shows
   that the mechanism works, not how common such concepts are.
3. **Wall time:** median of 3 runs per arm over the 724, at most 10 % higher.

Adopt only if all three hold. Otherwise stop, without a second iteration.

**Order after the go-ahead:** concept script and freeze; Python reference and tests; smoke on 12 of the concepts (stop if fewer than 4 of the outside ones are found); native version with exact comparison; Verda.

**Main risks:** 1.2 reference seconds pay for only about 5,000 tried bodies; more forms mean more wrong programs on tasks that today stay unanswered; and dev592 may need few such forms, so +5 may fail even if part 2 passes.
