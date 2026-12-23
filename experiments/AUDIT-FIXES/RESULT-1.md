# AUDIT-FIXES, run 1 (a1f43ba): merge gate FAILED

Verda, AMD EPYC 9655, 2026-12-22, 28 minutes. Rule: [RULE.md](RULE.md), written before any result. Evidence:
[results/run1-a1f43ba/](results/run1-a1f43ba/) (`verdict.md` is the generated verdict).

## Verdict

**FAILED.** The rule requires that no row differs; 40 to 351 of 724 single-shot rows differed in six of the seven
comparisons (1,596 row differences in all). The lifelong profile had no differing row in any of its four comparisons.
The merge was blocked.

## The defect

Every one of the 1,596 differences is in a single recorded number, `nc2.proposals0`. The operand-selection specialist
(`rei/neuro_c2.py`, `stage`) wrote the process-wide count of its proposals at the start of the task into the task's row,
in order to subtract it at the end. That count depends on which tasks the same process ran before. No code reads it for
a decision. With that field removed from both sides, none of the 1,596 rows differs: programs, outcomes, work units and
all other fields were the same.

The repair keeps the start value in a local variable, so the row holds only the task's own count. The gate, its rule and
its comparison are not changed. The repaired commit is judged by a new full run of the same gate.

## Scoreboard of this run (information, not a gate)

| set | tasks | before (af68c25): valid / wrong | after (a1f43ba): valid / wrong |
|---|---|---|---|
| dev592 | 592 | 183 / 2 | 182 / 2 |
| dev83 | 77 | 25 / 6 | 25 / 6 |
| SM55 | 55 | 36 / 1 | 36 / 1 |
| all | 724 | 244 / 9 | 243 / 9 |

One task changed outcome: `S1A:S1-A-L1-12`, solved before with 0.133 s of work saved by earlier tasks, unsolved without
that bonus. Control: before the fixes, 717 of 724 rows differed between 8 workers and 1, 693 of them in units or outcome.

## Limits

Development material. Work budgets only; the Python backend, wall budgets and Windows are not covered. The job's launcher
reported exit code 0 although the gate script exited with 1; the verdict file, not the job's exit code, decides.
