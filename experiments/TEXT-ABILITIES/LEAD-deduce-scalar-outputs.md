# Lead, not work: deduce stops at once when the output is a number or yes/no

Written 2026-12-22, on the main session's request. **Nothing was changed.** This is separate from TEXT-ABILITIES and is not
part of its plan or its rule.

**What happens.** `rei/deduce.py:231` reverses every example output (`o[::-1]`) before the search starts. A number or a
yes/no value cannot be reversed, so Python raises `TypeError` and the stage ends without trying anything. Checked by calling
`deduce` directly with one number output and one yes/no output: both raise at once. The same holds for number tasks,
not only for text.

**How many made-up tasks it could matter for** (`count_scalar_outputs.py`; output is a number, yes/no or a single character):

| set | such outputs | tasks |
|---|---:|---:|
| strings_dev | 10 | 30 |
| ARGCOMP-1 | 5 | 14 |
| CS-1 | 7 | 15 |
| SM-0 dev | 0 | 55 |
| **total** | **22** | **114** |

Of the 10 in strings_dev, 4 were not solved in the LANG-STR run (`strings_dev_on_10s.json`). For the other sets the solved
state was not looked up.

**How to read it.** 22 is an upper limit on the tasks touched, not an expected gain. Other stages also handle these outputs, and
the time deduce does not use passes to them. A repair would make deduce use its time on these tasks, so it could also cost
solves that later stages find now. No solve was run with a repair.

**Not counted:** dev592 and dev83, which are closed to this session.

**In TEXT-ABILITIES** it affects every task with a number or yes/no output, T7 (a yes/no rule) for certain. Test and control of a pair
can differ in output type, so if group "conditions" passes, look at this before proposing a build.

**If someone takes it up:** a behavior change needs its own written rule, and a measurement on tasks with such outputs plus a
no-harm check on the rest.
