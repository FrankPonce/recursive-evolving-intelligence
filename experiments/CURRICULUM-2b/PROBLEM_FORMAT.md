# Problem format (CURRICULUM-2b)

You write 48 problems for a learner that knows the eleven procedures in `SYLLABUS.json` (title, types, exact Python). Work from the
files in this folder only. One JSON object per line in `problems.jsonl`. Check and complete it with

    py -3.12 check_problems.py problems.jsonl --syllabus SYLLABUS.json --fill

which computes the outputs and hidden cases from your Python and prints counts only. It must end without BAD lines or count messages
other than the two "fewer than 2 ..." lines and "title pairs", which do not apply here.

| field | meaning |
|---|---|
| `format` | `"curriculum2-test-v1"` |
| `id` | `p-001` to `p-048`; the order must not follow the kinds |
| `kind` | `direct` (11, one per title): the procedure itself, or it with a small step after it (its largest item, its length, one argument fixed to a digit). `twist` (11, one per title): the procedure with something changed INSIDE (another condition, start value, comparison, update, or what is kept), so that calling it unchanged is not enough. `composition` (14): needs two titles, one feeding or modifying the other; no pair twice. `control` (12): whole-number list problems that none of the titles help with |
| `titles` | ids used: 1, 1, 2 or none |
| `types` | `{"in": ..., "out": ...}`, with `Int`, `Bool`, `Seq[Int]`, `Seq[Tup[Int,Int]]` and `Pack[...]` of 2 or 3 arguments |
| `args` | one name per argument |
| `statement` | one English sentence; for a twist, say what was changed |
| `reference_python` | text of one function `solve(<args>)`, the plainest correct way |
| `inputs_python` | text of one function `make(rng, n)` returning one legal input for a size n from 1 to 20 (`rng` is `random.Random`); for several arguments the list of arguments |
| `visible_inputs` | 6 inputs you choose by hand, small, clear, at least one edge case, together enough for a careful person to infer the rule |

Rules: whole numbers only, absolute value of outputs at most 1,000,000; include negative numbers where legal; `solve` never fails on what
`make` returns; Python without imports, classes, input or output. Controls should range from easy to hard. Do not make problems easy or
hard on purpose for any learner: write what a teacher would set.
