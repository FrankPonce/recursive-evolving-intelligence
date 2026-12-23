# Request to the custodian: 160 fresh tasks with other kinds of data (draft, 2026-12-23)

This sheet can be passed on as it is. It names kinds and counts and nothing about how REI handles them.

**Please do not read before or while writing:** anything else in `experiments/TYPES-1/`, `rei/types1.py`, `tests/test_types1.py`, the branch
`claude/types-1`, or programs REI found for earlier tasks. Please do not take tasks from MBPP, HumanEval, the list-functions benchmark or earlier
REI task sets. If any of this was read earlier, please say so in the report.

## File A: 100 tasks

| group | tasks | what the task looks like |
|---|---:|---|
| `text` | 30 | text in, text out, or both; about 10 with a list of texts |
| `tuple` | 20 | a tuple as argument or result; about half with all elements of one kind, half with fixed places of different kinds |
| `truth` | 20 | a true/false argument or result; in 5 of them the same place holds a number in some cases and true/false in others |
| `truth_list` | 15 | a list of true/false as argument or result |
| `args` | 15 | two or three separate arguments, whole numbers and lists of whole numbers |

## File B: 60 tasks with decimals (kept apart, for a later check)

A decimal argument, a decimal result, or both. About 15 have whole numbers in and a decimal out. In about 10, some results are whole numbers and others
are not. At most 10 expect a result rounded to a stated number of digits, marked `"rounded": true` in the key. Values between 0.001 and 1,000,000
in size, or 0.

## Rules for both files

- Small, ordinary tasks that a person could state in one sentence and write in one to three lines of Python. Mix easy and hard; do not aim at a solve rate.
- 8 visible and 32 hidden cases per task. Outputs computed by a Python reference, never by hand. The same input always gives the same output.
- Every kind that occurs in hidden cases also occurs in visible ones. Hidden cases include edge cases where the reference is defined: empty list or text,
  one element, ties, all true, all false.
- Texts up to 40 characters, lists up to 12 elements, whole numbers between -1000 and 1000 as inputs. No dictionaries, sets, `None`, infinity or
  not-a-number.
- **Near rules:** in a quarter of each group, a second ordinary rule agrees with the right one on 5 to 7 of the 8 visible cases. The visible
  cases must still decide between the two.

## Format

One JSON file per set, a list of tasks. A tuple is written `{"tuple": [...]}` at every level. Decimals keep their point (`4.0`).

```json
{"id": "A001", "group": "args", "arity": 2,
 "visible": [{"input": [[3, 1, 2], 2], "output": [3, 2]}],
 "hidden":  [{"input": [[5], 9], "output": []}]}
```

`arity` is the number of arguments. With two or more, `input` is the list of arguments. With one, `input` is the argument itself.

## Custody

- Tasks, references and the near-rule list stay with the custodian. The task files go to the main session for the run only. The builder of TYPES-1 sees
  counts and SHA-256 values, and after the run the totals per group.
- Please report: counts per group, how many near-rule tasks, duplicates found and replaced (within the set and against earlier sets, by behavior), checks
  that failed or were relaxed, and what the author had read before.
