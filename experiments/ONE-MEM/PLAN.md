# ONE-MEM: ONE REI plus LL's procedural memory (plan and rule, FROZEN before the run)

Development material only. Work 10 s, native3, one iteration, no variants. Branch `claude/one-rei-memory`, merged with
origin/main 09e181c (ONE REI the lifelong default since 77db0c3; RELATIVE-1, NATIVE-ROW-POOLS and NATIVE-NC2 included).
Approved by the main session with six changes; the fixed cutoffs were replaced by the owner's net-gain rule
(2026-12-23) before the freeze.

## Why
**Now (lifelong record on 77db0c3, lr1):**
- ONE REI 1807 right / 43 wrong, against the earlier default's 1518 / 113: net +429, 8 of 8 streams.
- Its weak spot is the predicted one: eval level 3 16 / 8 against 49 / 7 of 1,280; learn level 2 98 / 0 against
  118 / 2; cold level 3 2 / 8 against 8 / 6.

**Earlier:** ONE-REI-2 (`experiments/ONE-REI-2/RESULT.md`; its frozen verdict is NO VERDICT, a unit-gate failure) found that ONE
REI beats today's lifelong default by +435 overall but loses 34 tasks that only LL solves. L3 fell from 46 right to 11.
Of the 218 rows LL solves and ONE does not, **209 called a stored procedural memory** (`losses.py`). On those rows LL
found the answer through **bidir 117, decompose-v1 52, conceptgraph-v1 26, deduce 10, exact recall 4**: memories that
recall had activated as search operators.

## The smallest part, and what is left out (`rei/onerei_memory.py`; switch `rei.onerei.MEMORY`, default off)
- **Store:** every visible fit the Learner keeps in the learn phase, whole, with the bodies of the library entries
  and memories it calls (dependency-complete, as CTX's store). It covers any level and all sessions in scope; ONE keeps
  whole programs only for L0 and L1. **Storing uses only what she can see:** the program and the task's visible cases.
  The learn phase reveals nothing about hidden cases, and storing changes nothing about that.
- **Recall:** every stored memory runs on the visible inputs. An exact fit on every visible case is returned as the
  answer (via 'recall'). Otherwise memories are ranked by output resemblance (CTX's mean semantic similarity).
- **Activation:** at most **R = 4** memories, each one list → list operator with its dependencies private. A memory
  qualifies only if it runs on every visible input, its output kind equals the task's on every case, its outputs are
  not all equal, and no higher-ranked memory has identical outputs.
- **Only in four stages:** deduce, bidir, decompose-v1 and conceptgraph-v1, the stages through which LL's memory rows
  were found, and in the checks of the programs those stages return. They are kept out of macfac-v1, the forward step,
  CONST-1's and COMPOSE's own stages, induction and the specialists: the rows give no reason to include those.
  Mechanism: wrappers around `rei.deduce.deduce`, the REI's `_bidir` and `reasoning.PEERS['decompose-v1' /
  'conceptgraph-v1']`, installed only for the solve. Known limit: a stage that calls deduce internally sees them inside
  that call.
- **Left out of CTX:** context vocabularies, LIB-BOUND and its phases, consolidating memories into the library, and the
  engine's semantic memory.

## What it takes work from, and the guards
- **Recall is charged inside the task's allowance.** The search gets the allowance minus recall's work. Recall stops at
  **1 of the 10 reference s** (RECALL_CAP 0.1). ONE's gain comes from the search, so recall can never take more than a
  tenth of it. With an empty store the solve is exactly ONE's.
- **Crowding** (STEPPING-STONES lost 8 tasks while opening 7):
  - activation only with evidence (the eligibility above), at most 4, duplicates by behavior removed;
  - only in the four stages;
  - wrong and lost answers count fully in the score.
- **ONE REI's evidence check stays outside the allowance, as in ONE-REI-2.** Before each solve the Learner runs every
  learned entry on the visible inputs to choose its offer. That work is metered (`units_outside_solves`) but not charged
  against the task's allowance. In ONE-REI-2 it grew from 0.018 to 0.152 reference s per solve (1.3 to 19.1 s per stream
  and session) between sessions 1 and 8. It is unchanged here, because the identity gate requires ONE as built. It is
  the same mechanism in both arms, but ONE-MEM skips it when exact recall answers first. The memory store's own work, recall, IS charged inside the allowance. Reported per session for
  both arms: the evidence check (outside the allowance) and recall (inside). A limit of the comparison with LL, whose
  recall runs inside its allowance.
- **The acceptance guard is kept:** nothing found beyond the allowance is returned. Exact recall must fit every
  visible case.
- **Wrong answers:** LL's 28 wrong rows that used a memory cover 9 tasks; ONE answered 7 of those rows right and gave
  no answer on 21. Wrong answers count twice in the score.

## Arms and material
- **ONE:** ONE REI as built, switch off: lr1's rows on 77db0c3 (the same runner, `experiments/ONE-REI-2/run.py`'s
  ONE arm, and this branch's solver code with the switch off). Main has no solver change after 77db0c3. **Identity
  gate:** this job reruns ONE on S0-S3:XYZW, which must equal lr1's rows for that stream.
- **ONE-MEM:** the switch on.
- The 8 lifelong streams of PEER-METER / ONE-REI-2: S0–S3, 8 orders, 8 sessions, CTX-1b's protocol, and the same
  runner as ONE-REI-2 (`run.py`, adapted, schema unchanged).

## Rule (fixed before the run): the owner's net-gain rule (docs/methodology.md, "Net gain instead of a fixed minimum")
**Score** = extra right − 2 × extra wrong, ONE-MEM against ONE, over all rows of the 8 streams. The baseline ONE is the
lifelong default's record on 77db0c3 (lr1, work 10 s, native3: 1807 right / 43 wrong), produced by the same runner
and code path. This job reruns one ONE stream to check that (the identity gate).

**The paired test, its unit, and why:**
- **The unit is the distinct task.** Each task's net (its right/wrong changes, wrong counted twice) is summed over all
  its rows in all 8 streams and all phases. A task met in 8 orders and several phases is one item, so repeats do not
  inflate the count.
- **The test:** a one-sided paired sign test over the tasks whose net is not 0, p < 0.05. There is one candidate, so
  no division.
- **Why not streams:** they are the cleaner replication unit, but there are only 8. A sign test there needs at least 7
  of 8 positive for p < 0.05, and memory's effect may sit on a few tasks. The stream sign test is reported as a reading.
- **Limit:** tasks within a stream are not fully independent, because one memory can help several tasks of a family.

**Verdict:**
- **goes forward** (to stage 2) if the net score is above 0 and the sign test gives p < 0.05;
- **promising** if the net is above 0 but p ≥ 0.05: collect more items or improve once;
- **dropped** if the net is not above 0.

Stated next to the verdict: the **score without exact recall** (every row answered by exact recall takes ONE's outcome
on that row) and **every set (phase × level) whose net is negative**, which must be explained before any default.

**Target readings, with their own net, no cutoff:**
- eval level 3: ONE 16 right / 8 wrong of 1,280; the earlier default 49 / 7;
- learn level 2: ONE 98 / 0; the earlier default 118 / 2;
- cold level 3: ONE 2 / 8; the earlier default 8 / 6.

**Gates (no verdict if one fails):**
- the full unit suite, run alone before the arms, with numpy installed (known environment failures only,
  `unit_gate.py`);
- all streams and sessions present, with the same solves as ONE, and no errors;
- **identity:** this job's ONE stream S0-S3:XYZW equals lr1's ONE rows for that stream row for row, so lr1 is a valid
  baseline;
- **determinism:** a rerun of ONE-MEM on S0-S3:XYZW in its own process, identical;
- **charged work:** no solve above its allowance + 0.05 s, counting recall in ONE-MEM.

**If it goes forward:** stage 2 on the **spent** F0–F7 streams (2 streams × 8 sessions; used before in CTX-1b and
LANG-2b, never in ONE-REI-2), run by the custodian, with the same net-gain rule and test (distinct tasks). No default
changes before stage 2.

**What the rows say about cold level 3, before the run** (lr1 rows, looked at for this plan):
- All 8 of ONE's wrong cold level-3 answers are **one task, S0-B-L3-04**, wrong in every stream. The answer uses one
  offered learned entry, found by bidir 7 times and compose1 once.
- The step that lets it through is **stage acceptance**: the first program that fits the visible cases is returned,
  and nothing after that check can reject a wrong answer. The same task is PEER-METER's documented
  visible-cases-only bidir program.
- The earlier default was wrong on it in 5 streams (bidir) and right in 3, through conceptgraph-v1 calling one stored
  memory.
- **Prediction:** memories could make it better.
  - If the right program is a stored memory plus at most one step, it is smaller than the wrong 4-step fit, and bidir
    reaches it first.
  - If the right program is exactly a memory, exact recall answers before any search.
  - It could also stay the same, because the wrong program uses an entry the Learner offers either way.
  - It is one task, so ±8 rows.

## Job and cost
`verda_one_mem.sh`, SMOKE=1 first:
- the native build;
- the unit suite alone;
- then in parallel: ONE-MEM on 8 streams, ONE on S0-S3:XYZW (identity) and the ONE-MEM rerun of S0-S3:XYZW: 10
  processes;
- then the verdict.

**Staged:** the frozen commit's archive with data/dev, and `LR1` = the lifelong record's results folder on 77db0c3
(`one/ONE__<stream>.jsonl`).

**Expected time:**
- on 8 vCPU: the unit suite alone about 40–50 minutes, then the runs about 40–50 minutes (lr1 ran 16 streams there in
  55 minutes; memory adds recall and up to 4 operators), so about 1.5–1.75 hours;
- on 16 vCPU: about 1–1.25 hours.

## Reported regardless
- **Gains in three groups**, rows and distinct tasks: the same task seen before (exact recall of a memory with the
  same visible cases), a memory of a related task (exact recall of another task, or an activated memory in the answer),
  neither. Losses are grouped the same way: memories activated, recall work only, neither.
- Transitions ONE → ONE-MEM, rows and distinct tasks, including right → none.
- **Wrong rows that used a memory, and how many of those memories were themselves wrong** on hidden cases. The runner
  keeps each memory's source outcome in its own table; REI never sees it.
- **Recall:** solves where the cap was hit, and recall work and store size in the last session, when the store is
  largest.
- **Work per stage** (deduce, bidir, decompose-v1, conceptgraph-v1, macfac-v1), mean reference s per solve, on solves
  with and without activated memories.
- L3 right and end-of-session controls by session, in both arms.
- **Work outside the allowance by session** (the evidence check, both arms) and **recall work inside it** (ONE-MEM),
  mean reference s per solve.

## Prior evidence (records)
- **CTX-1** (dev, 2026-12-19): LOCAL+MEM+ACT passed its rule, +5 over size-matched random activation; the activation
  sets differed on 669 of 673 tasks.
- **CTX-1b** (then-sealed F, 2026-12-19): not adopted; 4 of 8 families positive, 5 needed; integrity issues fixed in
  accounting v6.
- **LIB-1:** bounding the active vocabulary helped LL (exams 379 → 409, wrong 86 → 65).
- **LANG-2b and CONST-1 Stage B:** losses in trajectories consistent with interference from acquired knowledge.
- **PEER-METER:** the memory peers' shares.
- Not tested before: activation on top of the single-shot search.

## Disclosures
- **These 8 streams are where the gap was found and where they suggested the mechanism** (ONE-REI-2's losses, and
  again lr1's level-3 readings), so a result here is development evidence on that material. The stronger test is material it has not seen: the spent F0–F7 streams in
  stage 2. They are spent, not held out; they were used in CTX-1b and LANG-2b.
- The single-shot profile was tuned on dev592, the material of these streams.
- Development material written by same-vendor model sessions.

## Freeze
Frozen after the switch was settled (GATE3; ONE REI the lifelong default on main since 77db0c3), on a main with
NATIVE-ROW-POOLS, so the identity stream compares the code that ships.

**Files:** `rei/onerei_memory.py`, the hooks in `rei/onerei.py`, `experiments/ONE-MEM/run.py`, `verdict.py` and
`verda_one_mem.sh`, `tests/test_onerei_memory.py` (7) and `tests/test_one_mem.py` (3, on the net-gain rule).
