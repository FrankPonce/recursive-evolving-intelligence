# TEXTBOOK-COUNT: how many concepts does a blind textbook cover? (custodian count, no solver)

**Written and committed before the counting session (mbx) has seen the textbook, its hash or its author's notes.** The kill test of N1 in `docs/research/next-100.md` (7286a63), asked for by the main session.
Tool: `count_textbook.py`, same commit. It prints counts only: no name, id, program or value.

**Question.** A separate author writes 100 standard list functions without seeing any task. How many of dev592's 24 concepts (S0 to S3, 6 each) are one of them, or one step from one?

## Rule

**Inputs.** 40 fixed lists (seed in the tool) inside the domain of the dev592 tasks: 3 to 9 whole numbers from 0 to 99.
- 16 random lists over 0 to 99, 12 random lists over 0 to 9 (many repeats), 12 edge cases (all equal, all 0, all 99, rising, falling, two values in turn, 0 at an end, shortest and longest).
- Inputs on which a concept is undefined are dropped for that concept. The tool says how many concepts keep fewer than 30, and how many are constant or the identity on what is left. Those concepts stay in the counts.

**Equal.** The same output on every kept input, for some k in 0 to 9 where the function takes k. An error is never equal. Types count: 1, 1.0 and true differ; a tuple is read as a list.

**One step.** concept(x) = s(f(x)) or f(s(x)) on every kept input, for one step s. A step is **one first-order operator of her vocabulary** (`language()` and `ab_ctx()` of `rei/solver.py`), with the value in one slot and
a constant 0 to 9 in the other, if there is one. The exact list:
- list to list: `reverse` `sort` `unique` `flatten` `adjacent` `delta` `d_every2` `d_nsort` `d_scan` `d_tail` `d_init`
- list to number: `sum` `length` `d_head` `d_last` `d_max` `d_min` `d_product`
- list and constant: `d_take` `d_drop` `d_snoc` `d_nth` `d_cons`
- number: `abs` `d_single`; number and constant, either slot: `add` `subtract` `d_mul` `d_fdiv` `d_mod`
- value and constant, either slot: `pair`

Left out: operators that need a second list (`concat` `zip` `intersect`), yes/no operators and choices, text and record operators, the constants themselves, and the higher-order operators (a map with a body is two operators).

**Already hers.** The concept is equal to, or one step s from, a base function or one of the 64 taught entries of `rei/knowledge/teach_store_v1.json`. Base functions here are the steps above **and** the element steps: a map with one
number operator (`abs` `add` `subtract` `d_mul` `d_fdiv` `d_mod`, constant 0 to 9 in either slot) or a filter with one yes/no operator (`d_even`, `d_gt` in either order, `equal`). Including them calls more concepts hers, so fewer count
as gained.

**Counts,** for the first 50 functions and for all 100: equal; one step (and not equal); either; of these already hers; of these not already hers. All split by the 12 concepts whose alone task she solves and the 12 she does not
(ORACLE-2 arm A, `split_counts.py`'s rule; the tool refuses any other split).

**Chance control.** The same count without a textbook function: the concept equals one step, or two steps in a row. It shows what the extra step reaches by itself.

## Decision (frozen)

- **DEAD** if fewer than **6 of 24** concepts are equal to or one step from a function among the **first 50**. Otherwise NOT DEAD.
- Next to it: how many of those are among the 12 she cannot find alone **and** not already hers. **Below 3, the tool says that a pass is mostly about things she already has.**

## Descriptive only

- How many distinct behaviors the counted concepts have on the 40 inputs. The rule counts concepts, and some of the 24 behave alike (see Disclosures).
- The same count with the element steps allowed as steps, and its control (up to two such steps).
- Of the concepts counted, how many still match on 400 further random inputs, and on 6 lists of 0 to 2 numbers (outside the tasks' domain).

## Run, once

Only after the main session sends the textbook's SHA-256; the tool refuses another file. A single local process, no solver.

    py -3.12 -I experiments/TEXTBOOK-COUNT/count_textbook.py --families DIR --oracle2 DIR --textbook FILE --sha256 HEX --json OUT.json

- `FUNCTIONS` must be a list or dict of exactly 100 entries, taken in its order. An entry is a function, or a tuple or dict that holds exactly one. A function takes the list, or the list and k. If the registry has another form, only the
  loader may change; the change is committed and disclosed before any count is printed.
- `--check` needs no textbook and prints only the input, constant, identity and split counts.
- **No sealed family.** That count would be a separate decision by the owner.

## Disclosures

- mbx has read these 24 concepts and their tasks before, as custodian, and knows her operators. mbx also read N1's one-line examples of textbook functions, not the textbook.
- Before this commit `--check` was run on the 24 concepts: all keep all 40 inputs, none is constant or the identity, 12 are solved alone, all give lists of numbers, and **the 24 have 21 distinct behaviors**. The
  line on distinct behaviors was added after that; the threshold was not touched. The number already hers and the chance control were not computed before it.
- The families, the textbook and this tool come from the same model vendor, so overlap can be shared habit. This is development material: a pass says the textbook covers these concepts, not that she would solve more tasks.
