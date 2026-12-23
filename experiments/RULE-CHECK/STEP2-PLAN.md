# RULE-CHECK step 2: which questions expose a wrong rule? (plan, frozen before the run)

**Question.** A rule fits its worked cases but is wrong. The teacher may be asked 5 questions. How often does a question expose the error, and
does it matter how the inputs are chosen? No rival rule is needed: the teacher's answer is compared with the rule's own.

**Material (development).** TEACH's saved solve rows (`experiments/TEACH/results/2026-12-21/solve`): 736 programs that fit 8 visible cases of a
generated list task, of which 178 fail at least one of 12 generated hidden cases ("wrong") and 558 pass all ("right"). Tasks, cases and
references come from the repository's own `experiments/TEACH/families.py` and are rebuilt from the task id. No evaluation file and no sealed
file is opened.

**Arms.** 5 questions each; inputs that are worked cases, or were already asked, are skipped.

| arm | inputs |
|---|---|
| near | CURRICULUM-2's `fresh.py`: values close to the worked ones, inside every condition the worked cases share |
| broad | integer lists from `standing.py`: negatives, zero, empty, repeated, sorted, up to 20 items, values up to 1000 |
| attack | in this order: edit, constant, broken regularity, broad, edit |

- *Edit:* one-place changes of the program (an operator with the same signature, a literal plus or minus 1, swapped arguments, a dropped
  operator) that still fit all visible cases, at most 15. Ask the input, from a pool of 40, on which most edits not yet told apart differ from the program.
- *Constant:* a number in the program, or its neighbor, planted as an item or used as the list length.
- *Broken regularity:* one property shared by all worked inputs is broken (no negative, largest value, longest, shortest, no repeats, sorted).
- A generator with nothing to offer gives its question to broad.

**Counting.** A program is exposed when the reference answers and the program gives another answer or none. "Not defined" from the reference
uses up the question. Every rate is the mean over 10 fixed seeds. The attack may read the program and the visible cases, never the
reference, the hidden cases or the family name.

**Rule, fixed by the main session before the run.**
1. **Dead** if neither broad nor attack exposes at least 80 % of the 178 wrong programs.
2. **The attack part is dropped** if it gains less than 10 points over broad.

**Reported beside the rule, deciding nothing.**
- Right programs rejected. If the input lies outside the task's domain, the rejection is *needless*. If it lies inside, the program was wrong and
  the 12 hidden cases missed it. Domain: what the task's own generator can draw (0 to 10 items from 0 to 9 or 0 to 99; the digit and
  first-item limits of some families).
- The same split for the wrong programs, since an exposure outside the domain says little about the task.
- Exposure after 1 to 5 questions, "not defined" answers, and broad and near with 20 questions.

**Integrity.** The rebuilt cases must give 736 fits, 178 wrong and 558 right again; otherwise the run stops without a result.

**Limits known now.** These errors were found by ordinary hidden cases, so they are easier than floor-root's. Only integer lists. The
three wrong procedures of CURRICULUM-2b are not in this test. A pass earns a test on fresh lessons, nothing more.
