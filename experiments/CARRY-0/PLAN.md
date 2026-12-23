# CARRY-0: piece-first search with the textbook's picked functions, alone (plan, frozen before the run)

**Status:** frozen by the commit that adds this file with `carry0.py`, `targets.json`, `verda_carry0.sh` and
`tests/test_carry0.py`, 2026-12-23. Builder: neuro-a. The main session launches it once on Verda, after `SMOKE=1`.

**Evidence status:** development. The 724 are development tasks, and the textbook and PICK6 were chosen on them
(TEXTBOOK-1 to 3). This is the first, cheap part of `../COMPONENT-1/CARRY.md`, approved by the main session under the
owner's direction. Nothing is built into the solver here.

## Question

On the tasks of the 724 that PICK6 leaves without a right answer, how many does the piece-first stage answer right, and
how many wrong, using PICK6's six functions as the entries with one or two of them required? Is that enough, on top of
PICK6 and LAST, to be worth building into the end of the solve?

## Material

`targets.json` was made from TEXTBOOK-3's rows (job tb3, frozen c4f5f29). It holds ids and flags only, with the
SHA-256 of the three row files.
- **no_answer, 404 tasks:** PICK6 found nothing. Only these can gain, because a held find is used only when the solve
  returns nothing. LAST answered 7 of them right and 397 not at all.
- **wrong, 13 tasks:** PICK6 answered wrongly (LAST: 10 wrong, 2 right, 1 none). Reported on a separate line; they
  cannot gain under the held-find rule.

The runner reads the tasks on the machine (`AUDIT-FIXES/gate.py tasks`, as TEXTBOOK-3 does). The builder never opens
them.

## What runs, per task, each setting in the same fresh process

1. **Picker:** TEXTBOOK-1's `offer.chosen('PICK6', task, 6)`, unedited (`experiments/TEXTBOOK-1/offer.py` and
   `textbook.py` taken over from c4f5f29; the textbook is checked by its SHA-256). Its work is recorded apart, as
   `picker_work`, and is **not** inside the budget, because a build at the end of the solve would share LAST's picker
   call.
2. **Install:** the chosen functions become operators exactly as TEXTBOOK-1 installs them, including the variant with a
   chosen k.
3. **Search:** `rei.lessons.piece_first` with `need=(1, 2)`. A program is returned once it calls one or two of the
   installed functions and gives every visible output.
   - Typed over the live first-order table; smallest first; no new choice rule.
   - A function may be the whole body of a higher-order operator.
   - Sizes up to 2 operator nodes run in full; size 3 runs only while the search's work is under the budget.
4. **Judge:** a find is checked on the task's hidden cases (`rei.solver._fits`, the kernel check).

**Settings:** budget 1 s and 2 s of work, each with `KEPT_NAME_FIX` off and on.
- Off is the name filter COMPONENT-1 measured at 1286aa7. It also leaves out d_last, d_tail and d_take (sm0's finding).
- On leaves out only names of REI's kept pieces. The fix sits behind its own setting (`rei.lessons.KEPT_NAME_FIX`, off
  by default), with tests. COMPONENT-1's version is unchanged.

## Rule, fixed now

**Kill:** fewer than **5** net new on the no-answer tasks, at the better of the two budgets, with the measured version
(fix off). Net = right − 2 × wrong. Then the stage is not worth building for single shot, and the next place to look is
lifelong, where she has entries of her own. The fixed version is reported beside it. If only the fixed version passes,
the main session decides.

## Reported

For each setting, the no-answer and wrong lines apart:
- tasks, tasks with an offer, finds, right, wrong, unjudged, net;
- new against PICK6 (every right find on a no-answer task);
- new against LAST: right finds on tasks LAST did not get right, and right, wrong and net on the 397 where neither
  PICK6 nor LAST answered;
- K1's counts: tasks where size 3 was finished within the budget (or a find came first), and the level reached;
- sizes and number of functions used by the finds;
- median work, and the picker's median work.

The rows hold ids, flags and counts. There are no programs and no names of functions.

## Disclosures

- **Overlap:** PICK6 already reaches COMPOSE-1 with the functions as operators, and LAST's stage calls them in small
  programs. The no-answer line is what both left. The "new against LAST" columns are the number that matters for a
  build.
- **Code:** `rei/` is this branch's (claude/taught-restore), not main 968a739 as in TEXTBOOK-3. The stage runs alone,
  outside the solver, so the solver's differences do not enter. The picker and textbook are TEXTBOOK-1's files.
- **Place in a build:** per the main session, at the end of the solve, in LAST's reserved time
  (`experiments/TEXTBOOK-3/last.py` on claude/textbook-1). Running it first would cost every solve a second, since a
  held find is used only when the solve returns nothing.

**My estimate, written before the run:**
- From the toy check on the laptop, the search reaches about 13,000 candidates per second of work and does not finish
  size 3 within 1 s on list tasks without a find. Most of what it can find lies at size 2 or within the part of size 3
  it reaches.
- I expect **2 to 8** net new on the no-answer tasks at 2 s, so near the line.
- I expect the fix to add 0 to 2.
