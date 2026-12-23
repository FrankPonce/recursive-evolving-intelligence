# A frequency order for REI's search, and a guide trained in rounds (on paper; no build, no training)

neuro-a, 2026-12-23, for the main session. Development evidence throughout. GUIDE-2b (`claude/guide-2b`) is VOID; its
val numbers are descriptive.

## 1. Is there a frequency order today? No.

- **Within a level:** every enumerator generates candidates in alphabetical operator order (`search.Enumerator._gen`:
  `sorted(OPS.items())`). The native forward enumerator that BIDIR uses (`rei/native_enum.py`, Rust `Enumerator`)
  reproduces that order exactly.
- **Across levels:** every operator costs one level. The engine has `Enumerator.op_cost` (whole levels, at least 1),
  but only conceptgraph and kgsearch set it (cheap operators 1, the rest 2), and by concept, not by frequency. The
  native configurable enumerator (`native_factorial._config`, Rust `search.rs configure`) already accepts integer
  `op_cost` and G2's context table `adj`. BIDIR's native forward enumerator accepts neither.
- **What GUIDE-2b's FREQ is:**
  - The key is `level − z`, where z is the standardized log(1 + count) of the operator (`guide2b.py keys_for`, form
    `level`, ×1). Since z is continuous, frequent operators move up to about a level earlier. It is a cross-level
    priority, not a reordering inside a level.
  - **Trained on:** the operators of the right candidates in up to 3,000 sampled decisions from the training targets of
    300 generated integer-list worlds, in two vocabularies. No task of the 724 was used.
  - The counts were made on the run machine and not committed.
- **What putting it in would take.** The integer form fits what the native code already does: frequent operators cost
  1, rare ones 2, looked up per operator, with no cost per candidate.
  - Native work: add `op_cost` to BIDIR's native forward enumerator, which runs Python's semantics, then the search
    differential suite (`native/harness/enum_equiv.py`) with costs set. The factorial and typed enumerators need only
    the table.
  - Solver work: a hook that sets the table on every enumerator it builds. It must leave conceptgraph's and kgsearch's
    own tables as they are.
  - The integer tiers are not GUIDE-2b's continuous key, so the 3.14 does not transfer to them as it stands. A replay
    of GUIDE-2b's val records with tiers (records stayed on the machine) would price the gap.

## 2. Would it move the score? Probably by a few tasks at most.

**No committed record says where an unanswered task's search stops inside a level.** The rows hold units and
`exhausted`, not levels. What the records do bound:
- **BUDGET-60:** six times the work on the 724 opened 23 tasks (deduce 9, compose1 9, bidir 4, conceptgraph 1). 443
  stay unanswered even at 60 s.
- **Forward search's share:** it gets 0.2 × 0.2 of a 10 s solve, about 0.4 s (COMPONENT.md). A 3× cheaper order gives
  it the reach of about 1.2 s. That is at most one more level, and less than 6× the whole budget bought.
- **TEXTBOOK-3 BASE:** 102 of the 450 unanswered tasks ran into the allowance; 348 ended with every stage inside its own
  cap.
- **My bound:** at most about 5 of the 23, mainly bidir and part of compose1's pool. Expected net 0 to +5 on the 724,
  and it could be negative.

**How far the factor carries over:**
- GUIDE-2b's worlds always have a target built from the vocabulary at depth 3 or more, and the factor is measured by
  replaying the whole enumeration record. On the 724, most unanswered tasks have no target inside the forward space at
  all.
- The live table (61 or more operators, plus taught and textbook ones) is not the generator's vocabulary. Operators
  outside it get no count.
- REI's answers come mostly from deduce, compose1 and const1, not from forward enumeration (bidir 8 of 246 at 10 s).
- Reordering also changes which program novelty pruning keeps for each behavior, so answers can change, not only time.

The factor is an upper bound for forward stages on target-shaped tasks.

## 3. Frozen test (written now, frozen only after review): FREQ-1

- **Arms:** BASE, today's single-shot default, against BASE+FREQ, the same plus integer tiers on every enumerator
  (frequent operators 1, others 2).
- **Material:** the 724 at 10 reference s, native3.
- **Counts, from outside the 724 only:**
  - **Primary, FREQ-F:** operators in BASE's own right programs on F0-F7, 1,184 spent tasks. The runner counts them on
    the machine and commits counts only.
  - **Descriptive, FREQ-G:** operators in GUIDE-2b's generated training targets, regenerated from its salt.
  - The tier cut is fixed before the run: the operators that cover 80 % of the counted uses cost 1.
- **Stage 0, counts only (answers question 2 before any score):**
  - On the 724 with a level trace, for each unanswered task and each enumerating stage: the last level reached and the
    share of it generated.
  - **K0:** if fewer than 10 unanswered tasks would finish their cut level with 3× the work in that stage, stop. The
    score cannot move enough to be seen.
- **Rule:** net = gained − lost − 2 × extra wrong, with a paired one-sided sign test over tasks.
  - **Kill:** net ≤ 0.
  - **Candidate:** net > 0 and p < 0.05.
  - Otherwise: positive but not separable from chance, and no default.
- **Integrity:**
  - native and Python rows equal with tiers on a sample;
  - Gate 0 after the backend change;
  - a recorded row in `docs/engine-changes.md` if engine files change.
- **Cost:** two 724 runs, about 0.1 h each on one 8-vCPU machine, plus stage 0 and the counting, about 0.5 h.

## 4. A guide trained on REI's own outcomes, in rounds

**What I read:**
- **AlphaZero:** I opened the arXiv preprint of the Science paper (1712.01815); I did not open the Science version
  itself.
  - It trains (p, v) by gradient descent on (z − v)² − π·log p. The policy learns the search's own visit counts π, and
    the value learns the outcome z.
  - It uses 800 simulations per move and 700,000 minibatches of 4,096 positions.
  - Self-play ran on 5,000 first-generation TPUs and training on 64 second-generation TPUs, for 9 h in chess.
  - It keeps one network updated continually, without AlphaGo Zero's 55 % gate.
- **Relative, DreamCoder** (Ellis et al., arXiv 2006.08381, main text):
  - Waking enumerates programs "in decreasing order of their probability under the recognition model Q(ρ|x)". The
    model predicts per task, from the examples, before search.
  - Q is trained on a 50/50 mix of replays (its own solutions) and fantasies.
  - About a day on 20 to 100 CPUs per domain.
  - Search difficulty is about breadth^depth, and the recognition model lowers breadth.

**GUIDE-2b's lesson:** the ranking was strong (34× on picks alone), but scoring each choice cost 6.05 µs against 2.24
µs per native candidate. So all scoring must happen **once per task, or once per operator, and be looked up**.
- **Per task (as DreamCoder's Q):**
  - a small model maps cheap features of the visible cases to one integer `op_cost` tier per operator;
  - budget at most 1 ms per task, about 450 native candidates (PRE's table cost 23.5 ms);
  - native search then reads a table it already accepts.
- **Per context (as G2):** an integer `adj[(operator, slot, child root)]`, learned and looked up natively at no
  measurable cost per candidate.

**Rounds (expert iteration, the AlphaZero idea without the network on every move):**
- Round k solves a pool of training tasks with guide k at a fixed work budget.
- The programs it finds are the targets: the analogue of π.
- Unsolved tasks and the stages that failed give negatives: the analogue of z.
- Guide k+1 is fit on everything found up to round k. A better guide finds harder programs, which teach the next round.
- With rewards this sparse, I would keep AlphaGo Zero's gate (a held-out check per round) rather than AlphaZero's
  continual update.

**Smallest test that round 2 beats round 1:**
- **Material:** generated list tasks from a new salt. Train 2,000; eval 500, disjoint by family and checked for
  overlap before use (GUIDE-2b's VOID).
- **Rounds:** round 0 is today's order. Round 1 is fit on round 0's solutions, round 2 on rounds 0 and 1.
- **Measure:** solves on eval at 2 reference s each, paired sign test of round 2 against round 1.
- **Kill:** round 2 ≤ round 1. A positive result also needs round 1 > round 0.
- **Cost:** about 1 h on one 8-vCPU CPU machine. Per round, 2,000 × 2 ref s is about 10 minutes at the measured 0.23
  real s per ref s on 8 workers; fitting takes minutes.

**Full version, costed (machine time on Verda 8-vCPU CPU machines; no GPU needed for tables and small models):**

| part | what it is for | hours |
|---|---|---|
| native `op_cost` in BIDIR's enumerator + equivalence suite | the guide's lookups reach the stage that needs them | developer work; 0.3 machine |
| task generator with family split and overlap check | training pool outside the 724, clean held-out eval | 0.2 |
| 5 rounds × 10,000 generated tasks at 10 ref s | the guide's training data from her own searches | 5 × 0.8 = 4 |
| fitting per round (per-task tier model, adj table) | guide k+1 | 5 × 0.2 = 1 |
| per-round gate on 1,000 held-out tasks | keep a round only if it beats the last | 5 × 0.1 = 0.5 |
| frozen test on the 724 at 10 s, both arms | score by the net-gain rule | 0.2 |
| frozen test on the 8 lifelong streams (ONE REI) | the lifelong number | 2 × 0.5 = 1 |
| fresh check on unused material | before any default | 0.5 |
| **total** | | **about 8 h on one machine** |

**Limit:** the gain is capped by section 2's bound for single shot. Lifelong, with her own entries in the table, is
where an order learned from her own outcomes has more to reorder.

## 5. BUDGET-60 as a bound on any reordering or re-split (added 2026-12-23, on paper)

**Decisions so far:** FREQ-1 and the rounds are parked by the main session. The rounds are kept for lifelong, to be
reopened after COMPOUND-1 and the ONE-MEM rerun.

**The bound.** The 23 tasks that six times the work opened roughly bound any scheme that only reorders the search or
re-splits its time, including automatically evolved orders and splits. Such a scheme does not add reach; it can only
reach sooner what the stages reach with more time.

**Did BUDGET-60 scale every stage's cap? The time caps yes, the structural limits no.**
- **Scaled:** every stage's time cap is a share of the solve's allowance:
  - the planner's caps (`share * seconds`, `rei/solver.py:702`, `engine/exnihilo/reasoning.py:336`);
  - compose1 and const1 (`SHARE * seconds`);
  - BIDIR's forward phase (`FORWARD * seconds`).
  At 60 reference seconds each stage had six times its time.
- **Not scaled:** limits that do not depend on time stayed as at 10 s. Among those I know of:
  - BIDIR's body pools (number inputs only, at most 3 operators);
  - the evaluator's fuel per execution;
  - the enumerators' level limits;
  - each stage's own candidate and constant ranges.
  A stage that ends on one of these gains nothing from more time.

**What the 450 unanswered tasks at 10 s show (TEXTBOOK-3 BASE rows; units and `exhausted` only):**
- 102 ran into the allowance (10.00 s).
- The other 348 ended inside the stages' own caps, having used 8.6 to 9.9 s (median 8.7). Most of their time went into
  time caps, which scaled.
- The roughly 1.3 s they left unused means at least one stage ended early: it found its space empty or hit a
  structural limit.
- The rows do not say which stage ended how.

**How that weakens the bound:**
1. **It holds only up to about 6× per stage.** A re-split that gives one stage more than six times its share escapes
   it. compose1's 0.1 share, given the whole 10 s, is 10×. So does a reorder that is more than 6× cheaper inside a
   stage: GUIDE-2b's rankings reached 16× to 34× on picks alone, before their cost.
2. **It does not cover moving time to where a structural limit was binding.** For a stage that stopped structurally,
   more time is worth nothing in both arms. If most of the 348 stopped that way, the 23 overstate what reordering can
   win. If they stopped on time, the 23 is about right up to 6×.
3. **It says nothing about schemes that change the structural limits themselves:** bigger pools, a further level, new
   operator kinds. Those add reach, not speed, and need their own test.

**How to tighten it if needed:** one diagnostic run with each stage's stopping reason (time cap, allowance, or
structural limit) in the rows, counts only. That is cheap, but not needed while the reordering ideas are parked.
