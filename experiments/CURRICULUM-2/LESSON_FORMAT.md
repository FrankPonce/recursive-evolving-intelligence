# Lesson format (curriculum2-lesson-v1)

You write lessons for a learner that has never seen the procedure. A lesson shows **what the answers are** and **which
intermediate values lead to them**. It never contains a finished program in the learner's own language, and you do not
need to know anything about that language. Everything here is plain JSON and plain Python.

One file per lesson: `lessons/<id>.json`. Check your work with

    py -3.12 check_lessons.py lessons            # reports every problem
    py -3.12 check_lessons.py lessons --fill     # also writes the case outputs and the traces, from your Python

With `--fill` you never write outputs or traces by hand: write inputs, references and steps, fill, then read the filled
traces and make sure they show what you meant.

## What the learner sees

| shown to the learner | kept out (for the checker and the record) |
|---|---|
| types; case inputs and outputs; step names, patterns, what each step reads, state names; the traces; which earlier lessons are used | `title`, `notes`, `reference_python`, and every `python`, `start`, `update`, `while` and `at_most` expression |

So the learner must find each step's rule herself from the traced values. Make every rule small enough to be seen in the
values, and choose traced cases that tell the right rule apart from tempting wrong ones.

## Fields

| field | meaning |
|---|---|
| `format` | `"curriculum2-lesson-v1"` |
| `id` | lower-case words joined by hyphens, as given in the syllabus |
| `title`, `notes` | English, for people |
| `types` | `{"in": ..., "out": ...}`, exactly as in the syllabus. Several arguments are written `Pack[Seq[Int],Int]` and an input is then the list of arguments |
| `args` | one name per argument, for example `["xs", "k"]` |
| `requires` | ids of earlier lessons whose procedure a step may call (may be empty) |
| `reference_python` | the text of one function `solve(<args>)` that computes the answer in the plainest way |
| `cases` | 4 to 8 of `{"input", "output"}`. At least two carry `"edge": true`: smallest legal input, a tie, a value that is absent, and so on. Include negative numbers where they are legal |
| `steps` | 2 to 6 steps, in order. The value of the last step is the answer |
| `traces` | 1 or 2 case numbers in `trace_cases`; `--fill` writes `traces` |

Values are whole numbers, `true` / `false`, and lists of them. No text, no decimals. Lists of at most 12 items in cases.

## Steps

A step has a `name` (a plain word or two, `like_this`), a `pattern`, `reads` (names of arguments and earlier steps it
uses), a `type` for its value, and Python expressions. Expressions may use the names in `reads`, the names listed for
the pattern, whole numbers, and:

- `+ - * // %`, comparisons, `and or not`, `a if test else b`, indexing `xs[i]` and slices `xs[i:j]`, short lists `[a, b]`;
- `len sum min max abs sorted`;
- a required lesson, called by its id with underscores: `some_lesson(xs, k)`.

No loops, comprehensions, methods or definitions inside an expression: the pattern is the loop.

| pattern | fields | extra names | value of the step |
|---|---|---|---|
| `direct` | `python` | | the expression. At most 3 operations |
| `each` | `over`, `python` | `item`, `index` | list with one value per item of `over` |
| `keep` | `over`, `python` (a test) | `item`, `index` | the items of `over` that pass |
| `state` | `over`, `start`, `update`, `result` | `item`, `index`, state names; with two sequences in `over`: `item`, `item2` | walks `over` once; see below |
| `repeat` | `start`, `while`, `update`, `at_most`, `result` | `index`, state names | repeats while the test holds, at most `at_most` times |

- `over` is one name, or for `state` a list of two names walked side by side (it stops at the shorter one).
- `start` and `update` give 1 to 3 state variables: `{"best": "...", "place": "..."}`. All updates read the **old** values. A
  state variable is a number, or in `repeat` also a flat list of numbers.
- `start` may use the names in `reads`. If the sequence can be empty, `start` must still be legal.
- `result` is `{"var": "best", "take": "last"}` for the final value, or `"take": "history"` for the list of all values of that
  variable, starting value included.
- Each `python`, `update` or `while` expression: at most 8 operations. If you need more, add a step.

A nested loop over pairs is an `each` whose expression calls an earlier lesson. Halving, two pointers and filling a table are
`repeat`. A sliding window is a `state` over the arriving and the leaving items.

## What makes a good lesson

1. Each step is one idea, and its name says which.
2. Prerequisites are used, not repeated.
3. The traced cases have at least 3 rows in the loop and include a turn that changes the state and one that does not.
4. The cases rule out shortcuts: not all lists sorted, not all answers equal, the interesting place not always last.
5. The precondition is stated in `notes` and every case respects it.

## Example

`example/lessons/alternating-gap.json`, an invented procedure that is not in the syllabus. It shows two arguments and
three patterns. It is the model for form, not a hint about content.

## What you may not use

You work from this file, the syllabus and the checker only. Do not open other folders of the repository, its records or
its tests, and do not ask what the learner can or cannot do. If a lesson cannot be written in this format, say which
rule stands in the way instead of bending it.
