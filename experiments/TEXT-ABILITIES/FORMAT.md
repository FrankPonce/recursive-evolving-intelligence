# TEXT-ABILITIES: file format for the writer

Goes to the writer together with section 2 of `PLAN.md`, and nothing else.

**`tasks.jsonl`**: UTF-8, one task per line, 88 lines. The order does not matter.

| field | content |
|---|---|
| `id` | unique, neutral (`x001` and so on) |
| `pair` | the same value for a test and its control |
| `ability` | `T1` to `T11` |
| `role` | `test` or `control` |
| `types` | `{"in": ..., "out": ...}` from `Str`, `Int`, `Bool`, `Seq[Str]`; several arguments: `Pack[Str,Int]`. No `Char`. |
| `constants` | the fixed texts of the rule, in the order of use (T4: old, new). For every test that has any; `[]` otherwise and for every control |
| `cases` | 5 visible cases, `{"input": ..., "output": ...}` with plain JSON values; several arguments as a list |
| `hidden` | 10 unseen cases, same form |

**`solutions.py`**: `FUNCTIONS = {id: function}`; each function takes the arguments and returns the output.

**Check** (repository root; it prints positions of faults and the SHA-256, never a task):

```powershell
py -3.12 -I experiments/TEXT-ABILITIES/check_tasks.py PATH/tasks.jsonl PATH/solutions.py
```

The check covers the form, not whether a pair differs only as the sheet says; please read each pair once more for that.
T1 to T4, T8, T10 and T11: the control has the test's arguments plus the extra ones, so a control may have more than 3 (T2, T4: 2 extra).
Keep both files outside the repository. Pass on only the check's last line; `tasks.jsonl` goes to the run machine,
`solutions.py` stays with you.
