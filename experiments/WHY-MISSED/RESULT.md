# WHY-MISSED: result

**Run:** 2026-12-22, code `098dd6b` (the freeze), Verda AMD EPYC 9655, 8 workers, 109 minutes, once. Development diagnostic (dev592, custodian run, no witness file).
Aggregates are in `results/`. Counts marked † come from `post.py`, written after the run; it only reads saved flags.

## Verdict under the frozen rule

**Part 1: valid, but not informative on this material.** The plan fixed 40 % "cannot tell" as the limit.

| | single shot | learning run |
|---|---|---|
| failures of 592 | 408 | 402 |
| **cannot tell** | **278 (68.1 %)** | **311 (77.4 %)** |
| a form | 0 | 0 |
| b level or budget | 111 | 51 |
| c built, dropped | 0 | 0 |
| d owned, not offered | 15 | 29 |
| e never combined | 3 | 9 |
| f wrong program returned | 1 | 2 |
| tool errors (2 % allowed) | 1 | 2 |

So no cause count here should steer a build by itself. "Cannot tell" is mostly one reason: she could not build the step even when asked for it alone (260 and 250). Without a known
program per concept, the tool cannot say whether such a step is outside her forms or too deep. The zero for cause a is a consequence of that, not a finding.

**Part 2: step replay SURVIVES.** Claimed concepts opened 92 of 100 (80 needed), claims covered 145 of 218 concepts, 66.5 % (75 % allowed), and the lead over random was 25 (20 needed).

## Corrections to the frozen run

1. **The learning run's identity check compared nothing.** `identity.py` reads `rows-w*.jsonl`; ONE REI's runner writes other names, so `identity-learn.json` says 0 rows on each side
   and "identical". The made-up control had the same hole. † Compared afterwards from the saved rows: **592 of 592 compared, 0 differ**, so the condition holds. The 64-task check of the default was real.
2. **The reason "a stage builds it when given its whole budget" is misnamed.** The ask is a normal solve of that step at 10 s, with the normal time shares, and the step's value as the target.
3. **Asking sees every library entry, offered or not.** A step it builds with an entry the solve was not offered can end up as "within the completed levels, yet not kept". This probably explains part of that
   reason's rise from 17 to 59 in the learning run. It was not checked per row.

## 1. What 92 against 67 shows

† The two arms received the same concepts in 70 of the 100 tasks, so those cannot separate them:

| tasks | n | claim opened | random opened |
|---|---|---|---|
| every concept claimed: both arms equal arm ALL, which opened by selection | 42 | 42 | 42 |
| nothing claimed: both arms use only her own pieces | 5 | 5 | 5 |
| random drew exactly the claimed set | 23 | 19 | 19 |
| **the sets differ** | **30** | **26** | **1** |

- **Random help does not open 67.** 66 of its 67 come from tasks where it was the claim. Where it truly differed, it opened 1 of 30 against 26: 25 tasks only the claim opened, none only random.
- **Shows:** given the steps of a correct solution, what she cannot rebuild from a step's values in 10 s is nearly always what must be supplied. What she did rebuild was mostly usable. Of her 73 own pieces, 57
  were right on 40 probe inputs, and 6 of the 8 failures of the claim had a wrong one.
- **Does not show:** that she can find those steps herself (a teacher supplied them); that 92 % of failures can be opened (only the 295 of 371 that open with all concepts were eligible); or that the
  causes of part 1 are right. The claims come from her tries in part 2, not from the trace.

## 2. "Built when asked": 102 of 408

**It is not evidence that time shares hide steps she can build.** The shares were the same in both solves. What changed is the target: in the task she aims at the final answer, and nothing tells
her the intermediate value.

† Stages that built the step: deduce 59 (3 inside MULTIHYP), compose1 43 (29 inside MULTIHYP). No other stage did. In the learning run: deduce 26, compose1 5, neuro_c2 3 of 34.

† **Only missing step: 7 of 102** (every other step was produced; the step is the last one in all 7). All 7 also open with exact concepts. For the other 95, later steps are missing too:

- 15 lack only concepts from the group she solved a single-concept task for in the learning run, so 22 is an optimistic ceiling;
- 62 include a concept for which she never did;
- the rest lack joins, alone or with such concepts.

A direct check exists for the 27 of the 102 that the kill test drew: she rebuilt every piece in 5, and at least one piece stayed out of reach in 22. In those 5 the pieces, once supplied, opened the task.

## 3. The learning run

She solved 190 against 184: 9 gained, all level 2; 3 lost (1 level 1, 2 controls).

**"Never solved alone" is the earliest break for 270 of 299** failed level 2 and 3 tasks. Twelve of the 24 concepts were never solved alone.

**Read "right before" with care.** † Of the 96 single-concept tasks, 84 apply the concept and then one more step. 29 of her 34 right answers are of that kind: what she had was the concept
**plus** something. Only 5 concepts were ever the whole of a right answer. So "right, not kept as an entry" (197 concepts) is mostly not a storing fault. For 70 of the 197 no answer was refused at all: her
answers became entries, but none equals the concept on the later task's values. The unknown-operator fault (constants that exist only inside a stage) touches 127, and is the only record for 36.

**Demotion.** 130 of the 140 needed but unoffered entries were demoted.

- † No task that single shot solves was lost with a needed entry demoted: 0 of the 3 losses, and 0 of the 119 failures with a demoted entry.
- In 100 of those 119 another needed concept was never solved alone, so offering the entry would probably not have been enough by itself.
- **4 tasks** have demotion as earliest break, and 3 of them open with exact concepts. In 15 more, the other gap is a concept she had right before but not as an entry. So 4 is the count under the
  earliest-break rule and 19 a looser ceiling; these rows do not show that demotion cost any task.

**Gate for arms B and C.** As written, it is met: 28 failed tasks have every needed concept "found and right" before (10 needed). † Under the stricter reading, where the
concept itself was the whole answer, it is 12, or 14 when an equal entry also counts. Still met. But a met gate does not mean the arms can answer their question:

| arm | ceiling here (threshold: +8) |
|---|---|
| B, offer her matching entries | in 5 tasks every needed concept is an entry, and 4 of them open with exact concepts. Counting any task with an unoffered needed entry and no concept never solved alone: 17 |
| C, also the exact concept where found but not stored | 21 of the 28 gate tasks open with exact concepts. But in most cases C would hand her a concept she never had by itself, so a gain would not measure storing |

**Reading:** do not build B and C as written. The loss they would expose sits earlier: she solves "concept plus a step" and never separates the concept. That is a hypothesis from these counts, not a tested result.

## Also seen

- All 37 failed controls have a usable reference solution in the family files. Every one ended as "not built when asked", so this run says nothing more about them.
- "Right before, but not produced now" holds for 278 needed concepts, so *produced* and *found before* must stay separate, as dream1 asked.

## Limits

- One development set by same-vendor authors, one run; 12 solved concepts carry the learning-run counts, so tasks are not independent.
- Causes are relative to one solution per task and cover only its first missed step.
- "Open with exact concepts" is an upper bound: exact concepts were supplied, not hers.
- The run took 14.5 worker hours; the plan estimated 13.

**What would make part 1 informative:** the witness file (one program per concept for 24 concepts), from the custodian. Before any rerun, correction 1 and correction 3 need fixing under a new plan.
