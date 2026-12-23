# TYPES-1 step 3: the rule for decimals (proposal, 2026-12-23; nothing built)

**In short:** a decimal result is right if it is within `1e-6 + 1e-7 * |expected|` of the expected value. The visible check and the
hidden check call the same function. Everything that is not a decimal position keeps today's exact comparison.

## What happens today

- The kernel already computes with decimals. Comparison is by exact text, in the visible check (`_fits`), in the hidden check (`ok`) and in
  the search's lookup tables.
- Measured with `_fits`: result `1` against expected `1.0` fails, `1.0` against `1` fails, `sum([0.1, 0.2])` against `0.3` fails, and
  `sum([1.5, 2.5])` against `4` fails. A correct program is thus rejected before anyone sees it.
- Some direct comparisons in `rei/deduce.py` and `rei/lang_str.py` use Python's `==`, where `1 == 1.0` is true. The two ways already disagree.

## The rule

1. **When it applies.** `REI_TYPES=1`, and at least one visible case holds a decimal (a Python `float`). Any other task goes today's way as
   the same object. That includes an integer task whose unseen cases turn out to hold decimals: it is still compared exactly.
2. **Per position.** An output position is *decimal* if any visible output has a `float` there. Integers at that position are allowed. All other
   positions (integers, true/false, text, lengths of lists) stay exact, also inside a decimal task. A position that mixes decimals with
   true/false is not taken.
3. **Equal, for the final check.** At a decimal position the result `a` equals the expected `b` if both are finite numbers, neither is
   true/false, and `|a - b| <= 1e-6 + 1e-7 * |b|`. Integer or decimal type does not matter. Lists need the same length and every position equal.
4. **One function.** `same(result, expected, type)` is the only comparison that accepts a program. The visible check, the hidden `ok` and the
   runner's score all call it with the same constants. No argument or environment variable changes them. A test fails if one of the three stops
   using it.
5. **Lookup during search.** Tables need an exact key, so there the value is rounded: to 9 decimals, or to 10 significant digits where that is
   coarser (from 10 up). `-0.0` becomes `0.0`, and `4` and `4.0` get the same key. **Only the key is rounded. The value is not**, so programs compute as
   Python does. The key never accepts a program, rule 3 does. Its possible harm is a miss, when two nearly equal values round to different sides.
6. **Failures.** Infinity, not-a-number and anything beyond 1e12 in size: as a result, that case fails. As a visible value, the task is not
   taken. As an unseen expected value, the case counts as failed and is never dropped.
7. **Too small to tell apart.** If two different visible expected values are equal under rule 3, the task is not taken. Otherwise a program
   that always returns 0 could pass a task whose outputs are all near 1e-7.
8. **What comes back.** The program's own value, not rounded, as a `float` at a decimal position (`4` comes back as `4.0`).

## Why these numbers

They are EvalPlus's own (`evalplus/eval/__init__.py`): absolute 1e-6, relative 1e-7. Differences that remain:

- EvalPlus tries `==` first and uses the tolerance only if the expected value is a decimal or a non-empty list or tuple of decimals only. In
  `(3, 0.5)` it compares exactly; this rule compares the `0.5` with tolerance. So REI can accept what EvalPlus rejects.
- EvalPlus requires the same type when it uses the tolerance. Rule 8 covers that for the result.
- Some MBPP tasks have their own comparison there. **On MBPP+ and HumanEval+ the score is always EvalPlus's own judge**, never `same`.

## What it can break

| risk | guard |
|---|---|
| integer tasks change | rule 1, and the row-for-row half of the check |
| a wrong program is accepted because it is close | same tolerance on hidden cases, wrong answers cost double; each solve records whether it needed the tolerance or was exact |
| visible and hidden check drift apart | rule 4 and its test |
| Python and native disagree | equivalence tests with decimals: halves, `0.1 + 0.2`, `-0.0`, values at a rounding edge, at the tolerance edge, at 1e12 |
| work units change | a comparison is charged as today; keys are not charged separately |

Not solved by this rule: a task that expects a *rounded* value (`3.14` for pi) needs a rounding operator, because `3.14159` is outside the
tolerance. That is a building block, to be proposed with the step 3 build.

## Build order, if accepted

1. `same` and the key in Python, reached only from the front door; decimal tasks use the Python comparison. Tests.
2. The native comparison and key, only for decimal tasks, with the equivalence tests. This is the engine change: a row in
   `docs/engine-changes.md`, updated hashes, and the Gate 0 determinism run on Verda.
