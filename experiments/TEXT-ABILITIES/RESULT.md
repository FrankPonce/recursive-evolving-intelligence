# TEXT-ABILITIES: result (2026-12-22)

**Verdict under the frozen rule: no group earns a build proposal.** The constants group is NOT MEASURED; bodies and conditions stay
under the six net gaps needed. Freeze `194d620`, plan `fe64a2f`; one run (job `ta1`), Verda, AMD EPYC 9655, 4 vCPUs, native3,
3 minutes, COMPLETE: 133 of 133 rows, no row error, no failed stage, no Python fallback.

| group | pairs | controls right | gaps | too slow | reversed | net gap | result |
|---|---:|---:|---:|---:|---:|---:|---|
| constants (T2, T3, T4) | 12 | 4 | 4 | 3 | 0 | 1 | **NOT MEASURED** (6 controls needed) |
| bodies (T5, T9) | 8 | 5 | 5 | 0 | 0 | 5 | **no build proposal** (6 needed) |
| conditions (T7, T8) | 8 | 4 | 4 | 0 | 0 | 4 | **no build proposal** (6 needed) |

The extra condition for constants held: arm C scored +8 (6 needed). It cannot rescue the group, because the rule needs measured controls
and six net gaps as well. With its net gap of 1 the group would also have failed on the number.

The plan also said in advance: "If T2 to T4 show few gaps, the diagnosis is wrong on its main point, and the build it suggests falls away."
They show 4 gaps of 12. **The constants build proposed in `DIAGNOSIS.md` therefore falls away on this evidence.** The gaps are few because 8 of 12
controls failed, so the set does not show that constants are no problem either.

Everything below is descriptive. It changes no verdict.

## By ability (arm A, 10 reference s; arm B gives gaps 30)

| | ability | tests right | controls right | wrong fits | gaps | of these too slow | reversed | gaps expected |
|---|---|---:|---:|---:|---:|---:|---:|---|
| T1 | add one fixed text | 4 of 4 | 4 of 4 | 0 | 0 | 0 | 0 | 0 or 1: yes |
| T2 | add two fixed texts | 0 of 4 | 4 of 4 | 0 | 4 | 3 | 0 | 3 or 4: yes |
| T3 | cut at a fixed delimiter | 0 of 4 | **0 of 4** | 0 | 0 | 0 | 0 | 3 or 4: no |
| T4 | replace a fixed text | 0 of 4 | **0 of 4** | 0 | 0 | 0 | 0 | 3 or 4: no |
| T5 | case per word | 0 of 4 | 2 of 4 | 1 | 2 | 0 | 0 | 3 or 4: no |
| T6 | cut where an argument occurs | 0 of 4 | 4 of 4 | 0 | 4 | 2 | 0 | open |
| T7 | yes/no about part of a text | 0 of 4 | 4 of 4 | 2 | 4 | 0 | 0 | open |
| T8 | choose by a condition | 0 of 4 | **0 of 4** | 1 | 0 | 0 | 0 | open |
| T9 | keep or remove a fixed set | 0 of 4 | 3 of 4 | 0 | 3 | 0 | 0 | 3 or 4: yes |
| T10 | pad or repeat | 1 of 4 | **0 of 4** | 0 | 0 | 0 | 1 | 3 or 4: no |
| T11 | read a number and use it | 0 of 4 | 4 of 4 | 0 | 4 | 0 | 0 | 0 or 1: no |
| | **all** | **5 of 44** | **25 of 44** | **4** | **21** | **5** | **1** | |

## What the +8 can and cannot say

Arm C handed each pair's fixed texts to the solver, for tests and controls of T2 to T4. Right answers rose from 4 to 12 of 24, with no wrong fit.

**It can say:**
- With the right constants in hand, REI solves more of these 24 tasks at the same budget. The operations work with a handed-in constant, natively.
- At least 4 of the 8 are in T3 and T4. In T2 only the 4 tests were left to gain.

**It cannot say:**
- **That missing constants are the cause of the misses.** The controls were there to show that, and 8 of 12 failed.
- **That a build would gain 8.** The constants were given, exactly the right ones and nothing else. A build would have to find them in the examples,
  offer wrong ones too, and pay for the search.
- **That the abilities are out of reach without them.** Arm B closed 3 of the 4 T2 gaps with more time and no help. T3 and T4 had no gaps, so they got no
  longer run.
- **Where the 8 are.** The aggregates give neither the ability nor the role. The +8 is a net count; tasks lost on the way would be hidden in it.

## Abilities that fail even on the control

**T3, T4, T8 and T10: 0 of 4 controls each.** T5 (2 of 4) and T9 (3 of 4) fail in part.

- An extra argument alone is not the reason: the controls of T1, T2 and T11 have extra arguments too, and all 12 are solved.
- In these four the control keeps the hard operation (split, replace, choose, pad) and only hands over a value. So REI already fails the
  operation with everything given, at 10 s. The aggregates do not say which part of it fails.
- **Partly a design fault of mine.** `DIAGNOSIS.md` had found no route for padding and put the choice between arguments at about level 8, so the T8 and T10
  controls could be expected to fail. I should have seen that before the freeze.
- For T3 and T4 it is a wrong reading of the code: the diagnosis called splitting and replacing with given arguments usable in bidir and forward search.

## Too slow, or not found with more time

| | gaps | closed at 30 s | still open at 30 s |
|---|---:|---:|---:|
| T2 two fixed texts | 4 | 3 | 1 |
| T6 cut at an argument | 4 | 2 | 2 |
| T5 case per word | 2 | 0 | 2 |
| T7 yes/no | 4 | 0 | 4 |
| T9 fixed set | 3 | 0 | 3 |
| T11 number from a text | 4 | 0 | 4 |
| **all** | **21** | **5** | **16** |

"Still open" means not found with three times the work. It does not prove that no program exists or that more time would never help.

## Where the diagnosis was wrong

- **Two fixed texts:** it said no stage has a route. Three of four were solved at 30 s without help.
- **Splitting and replacing with given arguments:** it said usable; 0 of 8 controls at 10 s.
- **Number from a text (T11):** it expected 0 or 1 gap; all 4 are gaps and none closed. That an operation exists does not mean that REI finds the program around it.
- **T7 and the `deduce` lead:** the T7 controls also have yes/no outputs, and all 4 are solved. So `deduce` stopping at once on such outputs does not by itself explain the T7 gaps.

T7 and T11 are the clearest gaps: every control solved, every test missed, none closed. Both have only 4 pairs, and T11 is in no group, so by the plan
neither justifies a build. Two of the four T7 tests ended in a wrong fit: five yes/no examples rule out few rules.

## Limits

- Development evidence. The writer (mbx) is a session of the same vendor and may have seen public text tasks. It says nothing about CrossBeam's 127 tasks,
  which were not rerun.
- Four pairs per ability show large gaps only, and the set does not say how often real tasks need these abilities.
- Measured on `194d620`, which is older than RELATIVE-1. Today's default was not measured on these tasks.
- **Added after the freeze, before the run:** `convert_v1.py` (`3bec0ec`), because the writer's file had another layout, and a file with the fixed texts for arm C.
  No frozen file changed.
- **Not checked by me:** the tasks, the rows and whether each pair differs only as the sheet says. I read aggregates only. The rows and tasks are with the custodian;
  their hashes are in `results/rows_sha256.txt` and `results/env.txt`.
- The 88 tasks are spent.

Files: `results/summary.json`, `score.md`, `run.log`, `env.txt`, `rows_sha256.txt`.

## Addendum, 2026-12-22: the custodian's counts by ability and role

Added after the result, from the same rows (hashes checked by the custodian, mbx); no new run. **The verdict does not change.** The text above
stays as written; this section corrects it where they differ. Cells have 4 tasks.

| right, arm A -> arm C | test | control |
|---|---|---|
| T2 two fixed texts | 0 -> 4 | 4 -> 4 |
| T3 cut at a delimiter | 0 -> 0 | 0 -> 0 |
| T4 replace a text | 0 -> 4 | 0 -> 0 |

Nothing was lost and there was no wrong fit in either arm.

- **The gains are all on tests, half in T2 and half in T4.** For T2, three of the four tests also close with three times the work and no help (arm B). So the part
  that more time is not known to give is the four T4 tests and at most one of T2. T4 was not run at 30 s.
- **Correction for T4:** REI does find replacements at 10 s when the two texts are constants (4 of 4), but not when they are arguments (0 of 4). So she
  does not fail the operation as such, as I wrote above. One possible reason is that each argument pick makes the program larger; that was not tested.
- **T3 is not a question of the constant alone:** 0 of 4 even with the delimiter handed in, as a constant or as an argument.
- **Controls missed in arm A (T3, T4, T8, T10):** 16 of 16; 15 without any program, 1 (T8) with a wrong fit. REI mostly found nothing; she was not misled.
- **Work used:** of the 15 without a program, 3 reached the budget and 12 ended at 77 to 81 % of it, so about a fifth of the work stayed unused on those
  failures. The ordinary solve is known to stop at 80 to 87 % (`rei/neuro_c2.py:42`), and NEURO-C2 then gets the rest. It is limited to three rounds
  (`:47`), so it can end early. That is a likely reason read from the code, not one checked on these rows.
