# TEXT-ABILITIES: a fresh set of made-up text tasks (plan, 2026-12-22, not approved, not frozen)

**Work after the ARENA-1 match.** Question: which text abilities does REI lack, and is one gap large enough to justify a
build? `DIAGNOSIS.md` gives the expectations from reading the code; this set tests them.

**Development evidence, not independent.** The writer would be mbx, a model session of the same vendor, which may have seen
public text tasks. The result says nothing about CrossBeam's 127 tasks, and they are not rerun.

## 1. Tasks in pairs

11 abilities, 4 pairs each: **44 pairs, 88 tasks.** Each pair has a *test* task that needs the ability and a *control*
task with the same rule and similar texts, where the ability is not needed.

- Control solved and test missed: a **gap**, and it points at the ability.
- Both missed: the task is too hard for some other reason. It does not count.
- Test solved and control missed: a **reversed** pair. It counts against the gap.

## 2. Sheet for the writer

Only this section goes to mbx, not `DIAGNOSIS.md` and not section 4.

| | ability needed by the test | control |
|---|---|---|
| T1 | add one fixed text | the text is an extra argument |
| T2 | add two different fixed texts | both are extra arguments |
| T3 | cut at a fixed delimiter that is in the input but not in the output | the delimiter is an extra argument |
| T4 | replace one fixed text by another | both are extra arguments |
| T5 | change the case of each word separately | the same change on one-word texts |
| T6 | cut at the place where an argument occurs | the position is given as a number |
| T7 | yes/no question about part of a text (starts with, ends with, contains) | that part is already cut out; are the two equal? |
| T8 | choose between two arguments by a condition on them | the condition is given as yes or no |
| T9 | keep or remove the characters of a fixed set | the set is a standard class (digits, letters, capitals) |
| T10 | pad to a width or repeat | the filler is an extra argument |
| T11 | read a number out of a text and use it | the number is an extra argument |

Rules for every task:

1. One ability per test task, one or two steps in total. If a rule needs a second ability from the sheet, drop it.
2. 5 visible cases and 10 unseen ones, texts of 3 to 30 characters, 1 to 3 arguments. Fixed texts have 1 to 5 characters.
3. The visible cases must rule out simpler rules: mix upper and lower case, digits and punctuation, vary the lengths, and
   let no fixed position work by accident.
4. Vary the fixed texts and delimiters across tasks; no space as a delimiter in T3 and T4.
5. Invent the tasks. Copy nothing from a published benchmark, and do not open CrossBeam, SyGuS or BUSTLE material.
6. Per task: a Python function that computes the outputs, declared types, pair number and ability. A script checks that the
   function gives every output and that each pair differs only as the sheet says.

The files stay outside the repository. Only hashes and counts are committed before the run. The person who would
build the fix does not see the tasks before the result is recorded.

## 3. Runs

Single-shot defaults, one fresh REI per task, learning off, on Verda after a smoke test. Work budgets, so one run
is enough.

| arm | tasks | budget per task | purpose |
|---|---|---|---|
| A default | all 88 | 10 reference s | finds the gaps |
| B more time | tests that are gaps in A | 30 reference s | separates "too slow" from "no route" |
| C constants handed in | T2, T3 and T4, tests and controls (24) | 10 reference s | shows what a perfect proposer of constants would gain |

At most 880 + 1,320 + 240 = 2,440 reference seconds, about 41 minutes on one core.

Arm C needs no change to REI's files: the runner wraps `lang_str.task_context` and fills its existing `literals`
argument with the pair's fixed texts, for the test and the control alike. The native modules do not mention these
constants, so the smoke test must first show that such a solve runs, and on which backend.

"Right" means: all visible and all 10 unseen cases. "Wrong" means: fits the visible cases, fails an unseen one.

## 4. The number that would justify a build

**Six.** The three groups are fixed now, because one mechanism would serve each:

| group | abilities | pairs | mechanism |
|---|---|---|---|
| constants | T2, T3, T4 | 12 | constants from the examples in every stage |
| bodies | T5, T9 | 8 | ready-made bodies compared on real characters |
| conditions | T7, T8 | 8 | backward rules for yes/no goals and choices |

1. **A gap group:** gaps minus reversed pairs is at least 6, counted in arm A after rule 5 is applied. With 6 gaps and none reversed, chance alone gives
   p = 0.03 (exact sign test); a smaller number could be luck.
2. **Constants only:** in arm C, extra right minus 2 x extra wrong, over the 24 tasks and against arm A, is also at least 6. Handing in
   the constants is the best case, so if it falls short, a build would too.
3. If several groups pass, the one with the larger net gap goes first.
4. If fewer than half of a group's controls are solved, the group is **not measured**, whatever its gaps.
5. Gaps that close in arm B count as "too slow" and are taken out of the number: they call for speed or order,
   not for a new ability.

Passing justifies **writing a build proposal**, not a change of defaults. The 88 tasks are spent once opened, so a
build would be judged on a second fresh set and on the usual regression sets, by the adoption score.

T1, T6, T10 and T11 are in no group. They show whether the picture in `DIAGNOSIS.md` is right, and with 4 pairs each they
cannot justify a build alone.

## 5. Expectations, written before any task exists

| | expected gaps of 4 |
|---|---|
| T1, T11 | 0 or 1 |
| T2, T3, T4 | 3 or 4 each |
| T5, T9, T10 | 3 or 4 each |
| T6, T7, T8 | open: the programs exist but are large; more time may close them |

If T2 to T4 show few gaps, the diagnosis is wrong on its main point, and the build it suggests falls away.

## 6. Limits

- Four pairs per ability find large gaps, not small ones.
- The set says which abilities are missing, not how often real tasks need them.
- A fixed set in T9 is itself a constant, so a T9 gap can have two causes: the missing set or the missing body.
