# COMPONENT-1: result

**Job:** co2, at the refreeze 1286aa7 (the first launch, co1 at ec0bd37, was a harness fault with no result; `PLAN.md`).
Verda, 8 vCPUs (AMD EPYC 9655), native backend, work budgets v8, launched once by the main session. Aggregates:
`results/run1/` (ids, flags and counts only). The readings below come from `gap.py` over those rows.

**Evidence status: development.** The mechanism was designed on these 80 concepts, from LESSONS-3's diagnoses of them.
The concepts were written by same-vendor model subagents, and mbx is the custodian. Requiring that a step's program call
**every** one of its own kept pieces is **teacher help**: the teacher's cut makes those pieces the step's children.

## Verdict under the frozen rule

**Stage 1, kill condition 1: PASSED.**
- 13 of the 17 target steps are inside the space within the budget; 12 were needed.
- 14 were found and 12 were exact on the hidden cases.
- Sizes: 11 at size 3, 5 at size 4 (1 outside the grammar). The search finished level 3 on 15 steps and level 4 on 2.
  Work per step was 0.2 to 4.7 s, and 3 steps reached the 5 s cap.

**Stage 2, kill condition 2 on arm b: not met, so b stands.**
- 11 of the 17 target steps were kept and exact in b; 6 were needed.
- Wrong first fits: of 227 piece-first finds (in 278 attempts), 8 were then rejected by the gate; more than half would
  have killed it.
- Net per concept, b against a: **+12** (12 won, 0 lost, 0 extra concepts kept wrong), one-sided sign test p 0.00024.

| arm | acquired of 80 | concepts kept wrong | kept-wrong steps | work (s) |
|---|---|---|---|---|
| a. SEEDED+H | 33 (reproduces LESSONS-3's 33) | 0 | 3 | 2,731 |
| b. SEEDED+H+PIECES | **45** | 0 | 6 | 1,855 |
| c. SEEDED+H+PIECES+LEVEL3 | 46 | 0 | 5 | 1,922 |

- **b against a:** won M14, M17, M24, M36, M38, M50, M51, M61, M66, M77, M78, M79; none lost.
- **c against b:** net +1 (won M04, lost none), p 0.5. Not separable from chance. LEVEL3 stays an open arm.
- **c against a:** net +13, p 0.00012.
- 0 errors, 0 step errors, 0 store failures in any arm.

**Procedure going forward: SEEDED+H+PIECES** (`rei.lessons.learn_step(..., own=..., pieces=True)`). It is development
evidence. The fresh check is COMPOUND-1's batch A, taught by sm0 with both procedures.

## Why the gain was +12 and not the +2 to +4 I estimated

The question was whether the gain came from time freed, from better programs in the early steps, or from chains that now
get past their failures. The rows say: **chains getting past their first failure, at the failing step itself.** It was
not time freed, and not better early programs.

**1. Every win was decided at the baseline's first failing step.**
- In all 12 won concepts, b kept a program at a's first failing step, by the piece-first stage, exact on the hidden
  cases.
- At that step, a had found nothing in 9 of the 12. In the other 3 (M17, M50, M79), a found a program that the gate
  rejected.
- In b, those 12 chains then had no failing step at all.

**2. a's later failures were caused by the first one, not separate obstacles.**
- In the 12 won concepts, a had 21 more failing steps after the first.
- b kept all 21: 20 by the piece-first stage and 1 by the taught stage.
- These are the steps above the failed one. In a they lacked the missing piece; once it was kept, they were the kind of
  step piece-first search is built for.
- My estimate had discounted each fixed step by about 0.6 for its later steps (the trace's 85 % per step) and by about
  0.6 for the gate. Both discounts were wrong for these chains:
  - the later steps were not independent of the fixed one;
  - the gate rejected only 8 of 227 finds (3.5 %), where I had assumed 40 %.

**3. Five wins came from outside the 17 targets.**
- 7 of the 12 wins are at a target step (M14, M24, M36, M50, M51, M61, M77).
- The other 5 (M17, M38, M66, M78, M79) failed first at steps that are not in diagnosis 6's 33 rows. The trace that
  chose the 33 came from an earlier run, and these 5 chains' first failures fell at other steps in a.
- The estimate counted only the 17.

**4. Of the 17 targets:**
- 11 were kept and exact in b. 7 of them completed their concept. In 4 (M32, M52, M60, M70) the concept still failed at
  a later step.
- 1 was kept but wrong (M04).
- 5 were not kept (M30, M35, M48, M59, M75). Stage 1 had put 4 of these 5 outside the space.

**5. Time freed and early programs: not the cause.**
- Each step has its own 10 s, so work saved in one step does not carry to the next.
- b's kept piece-first programs replaced a's programs at 188 steps that a also kept (80 compose1, 65 bidir, 15 decompose,
  and the rest from other stages). At the steps before a's first failure in the won concepts, a's and b's programs never
  differed in hidden exactness.
- The 32 % less work (1,855 against 2,731 s) comes from finding those 188 steps sooner. It is a side effect, not the
  source of the wins.
- Steps where b kept a piece-first program and a kept nothing: 48. These steps carry the gain (12 first failures, 21
  steps above them, 15 in concepts not won).

**Not won:**
- 31 concepts had no failing step in a.
- In 30, b also failed at a's first failing step.
- In 7, b got past a's first failure and failed later.

## Descriptive readings and limits

- **Kept-wrong steps rose from 3 to 6** (M04 step 3 and M60 step 11 by piece-first; M60 step 10 by const1). None turned
  into a concept kept wrong.
- **By kind:** piece-first found and passed the gate on 70 of 90 element steps with one piece and 102 of 136 outer
  steps with one piece. With two pieces it was 16 of 20 and 31 of 32.
- **Stage c's level-3 search:** found programs on 102 of 228 steps without pieces, with 7 rejected by the gate. It added
  1 concept.
- **Limits:**
  - One run on 80 development concepts that shaped the mechanism.
  - The teacher's cut supplies which pieces a step must use. REI's default solver has no such cut (see `CARRY.md`).
  - The 11 steps with constants of 10 or more were left out on purpose.
