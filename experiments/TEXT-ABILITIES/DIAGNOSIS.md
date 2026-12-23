# TEXT-ABILITIES: which text abilities does REI lack? (diagnosis, 2026-12-22)

**Work after the ARENA-1 match.** It starts from that result (REI 61, CrossBeam 93 of 127), read as aggregates only.

**How it was made.** By reading REI's code at `943138c` (single-shot defaults). No solver was run and no program was
executed, so "not reachable" means that I found no route in the code, not that a run failed. None of CrossBeam's test
tasks or solutions was opened, and nothing here says which abilities those tasks need. The list of abilities is my own
list of common text operations.

## Answer

1. **The operations are mostly there; the constants are not.** REI has split, join, case, character classes, number from
   text and text from number. What she mostly cannot do is come up with the fixed piece of text an operation needs, such as
   the comma to split at.
2. **Text found in the examples is a building block in one stage only,** bidir's backward step, and there only as the last
   missing piece. So a program can hold one such constant, of at most 8 characters, and it must be visible in the outputs.
3. **A delimiter that occurs only in the inputs is never proposed,** in any stage. "Take the part before the comma" has
   no route, except where a comma happens to turn up some other way.

This fits ARENA-1's flat curve after 10 seconds, but it does not prove that constants are the cause there.

## 1. Abilities against stages

**Forward search** builds programs from small to large. It runs inside compose1, bidir, the three REI-best peers
(macfac, conceptgraph, decompose) and NEURO-C2, and all of them see the text operations and the arguments. "Level" is the number
of operations, constants and argument picks in the program; each level costs much more than the one before. How far
the search gets on text within 10 s was not measured.

| ability | can REI express it? | where it is really usable |
|---|---|---|
| reverse, first / last characters, cut by a fixed number | yes | everywhere; deduce and const1 only with one input |
| cut by a number given as an argument | yes | forward search (level 3), bidir |
| join two texts, nothing between | yes | compose1, bidir, NEURO-C2, forward search |
| add one fixed text at an end or between two parts | yes, up to 8 characters | bidir; const1 only for one character at an end |
| add two different fixed texts, as in "(x)" | yes | **none**: one constant per program |
| words: split at spaces, first, last, count, reverse order | yes | forward search (level 1 to 4), bidir |
| split at a delimiter given as an argument | yes | forward search (level 3), bidir |
| split at a fixed delimiter other than a space | yes | **none** |
| join a list with a fixed separator | yes | bidir |
| replace, both texts given as arguments | yes | bidir; forward search (level 5) |
| replace, fixed texts | yes | bidir if the old text is a space; otherwise **none** |
| remove one character | yes | bidir if the character is an argument; a fixed one only if its code happens to be in the table |
| find a position | no such operation; the length of the part before a split gives it | forward search (level 5) for an argument |
| whole text to upper or lower case | yes | forward search (level 2), bidir |
| case change per word, or only the first letter | yes | first letter: compose1, bidir. Per word: **none** |
| keep digits, letters, upper case, ... | yes | forward search (level 2), bidir, decompose |
| keep or drop characters from a set, such as vowels | fixed set: yes. Set given as an argument: no direct form found | **none** |
| number from text, text from number | yes | forward search (level 1), bidir |
| pad to a width, repeat a text | padding: yes, awkwardly. Repeating a variable number of times: no operation | **none** found |
| yes/no: is this character in the text | yes | forward search (level 3), bidir |
| yes/no: starts with, contains a longer text | yes | forward search only, level 6 |
| choose between arguments by a condition | yes | forward search at about level 8; NEURO-C2 can sample it in two steps |

### Why, stage by stage

| stage | what limits it on text |
|---|---|
| compose1 | Outputs must be lists or texts (`rei/compose1.py:158`). It looks up both halves of a join; a missing fixed half is not invented. |
| const1 | Its constants are single character codes: one added at an end, or arithmetic on codes. With several inputs its steps never pick an argument. |
| deduce | It works only when the output is a list or text: `rei/deduce.py:231` reverses every output, so a number or yes/no output raises an error and ends the stage at once. This is true of number tasks too. Its steps (`:64`) contain no argument pick, no split and no join, and its bodies and tests are arithmetic on codes. |
| bidir | The only stage with text constants. It tries the 40 smallest table entries as known parts (`rei/lang_str.py:340`), which is few once there are two or three arguments. For number and yes/no goals it adds only "count" and "is a member". |
| macfac, conceptgraph | Their memories hold number-list programs; programs that use text operations are not stored. On text they are mainly more forward search. |
| decompose | It searches bodies on the task's real characters, which is good for keep/drop rules. It needs flat lists, so words are out of reach, and a body sees one character, not the other arguments. |
| NEURO-C2 | 22 operators (`rei/neuro_c2.py:67`): join two lists, arithmetic, cuts, comparisons, choices. No split, no join with separator, no case. It was trained on number lists only. |

MH2 runs only once a program has been found, and its candidates come from these same stages. Two parts were not traced:
bidir's older backward search with REI's 15 stored rules, and the state-machine specialist. Neither calls the routine that
creates text constants.

### Two smaller causes worth knowing

- **Word rules are tested on the wrong values.** Ready-made bodies for list items are compared on sample rows of the
  numbers 0 to 9 (`engine/exnihilo/typed.py:63`). Read as character codes, these are control characters, on which "upper
  case" changes nothing. So "upper-case the first character" looks the same as "first character" and is dropped as a
  duplicate.
  Bodies for single characters are compared on codes 0 to 99 (`engine/exnihilo/search.py:223`), which cover digits,
  capitals and a, b, c, but not d to z.
- **Arithmetic on codes can fit by accident.** If all examples are lower case, "subtract 32" fits as well as "upper
  case". const1 and deduce run before bidir and can return such a rule. LANG-STR recorded one case: "letters only" missed
  because a threshold on codes overfitted. How often this happens was not measured.

## 2. Is text from the examples a cheap building block?

**In one stage only.** The constant operator is created in one place, `install_literal` (`rei/lang_str.py:227`), and only
the backward step calls it (`:401`).

| kind of text from the examples | compose1 | const1 | deduce | bidir | REI-best | NEURO-C2 |
|---|---|---|---|---|---|---|
| same piece in every output | no | one character, at an end | no | **yes**, 1 to 8 characters | no | no |
| separator in the outputs | no | no | no | **yes** | no | no |
| delimiter that occurs in the inputs only | no | no | no | no | no | no |
| longest common substring, frequent characters | no | no | no | no | no | no |
| the space | yes | no | no | yes | yes | in its pool |

**Why at most one constant per program.** Every rule of the backward step leaves exactly one open part. A constant closes
that part, and the program is finished. No rule leaves two parts open, so there is no place for a second constant. A
separator that repeats counts as one.

**Why later stages do not profit.** The constant stays installed until the task ends, but creating one means bidir has
just completed a program. Stages before bidir (compose1, const1, deduce) never see it.

**Where it exists it is cheap:** one comparison of the open part across the cases, no search. Offering constants
in the other stages is not free: each one adds an operator to every level of the forward search. The set would
have to stay small, a handful per task.

## What this suggests building, if the fresh tasks confirm it

A short list of constants per task, taken from inputs and outputs before the first stage and offered to every forward search and
as separators in the backward step. Whether that raises the solve rate is exactly what `PLAN.md` tests. **Nothing is
built and no default changes.**
