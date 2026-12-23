# Test problem format (curriculum2-test-v1)

You write problems that will test a learner after lessons you have not seen and must not ask about. You get a syllabus:
ids, titles and types. Work from it and this file only; do not open other folders.

One JSON object per line in one file. Check it with `py -3.12 check_tests.py <file> --syllabus SYLLABUS.json --fill`,
which writes the outputs and hidden cases from your Python and prints counts only. Keep the file outside the
repository, at the path you were given. Nobody who builds the learner reads it before the test is frozen.

| field | meaning |
|---|---|
| `format` | `"curriculum2-test-v1"` |
| `id` | unique, for example `t-017`; it must not describe the problem |
| `kind` | `direct`: a plain use of one title. `composition`: needs two titles, one feeding or modifying the other. `control`: whole-number list problems that none of the titles help with |
| `titles` | the syllabus ids it uses: 1, 2 or none |
| `types` | `{"in": ..., "out": ...}`, with `Int`, `Bool`, `Seq[Int]`, `Seq[Tup[Int,Int]]` and `Pack[...]` of 2 or 3 arguments |
| `args` | one name per argument |
| `statement` | one English sentence, for the record; the learner never sees it |
| `reference_python` | text of one function `solve(<args>)`, the plainest correct way |
| `inputs_python` | text of one function `make(rng, n)` that returns one legal input for a size `n` from 1 to 20 (`rng` is Python's `random.Random`). For several arguments return the list of arguments |
| `visible_inputs` | 6 inputs you choose by hand, small, clear, with at least one edge case. They must be enough for a careful person to infer the rule |

`--fill` adds `visible` (6 cases) and `hidden` (25 generated cases that differ from the visible ones).

**How many:** for every title 2 direct problems and 2 compositions in which it is the first title listed, and 16
controls. With 16 titles that is 80.

**Rules**
- A direct problem should not be the bare title restated with nothing changed for both of its two problems: vary what is
  asked (a different output, a fixed argument, a twist in the condition).
- Compositions: spread the second titles; no pair twice.
- Whole numbers only, absolute value at most 1,000,000 in outputs. Include negative numbers where legal.
- `solve` must never fail on what `make` returns.
- Python: no imports, no classes, no input or output.
