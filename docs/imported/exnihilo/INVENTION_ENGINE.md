# Invention Engine v0 (branch `explore/invention-engine`; development only)

Astra's challenge (2026-12-04, `research/chatgpt_outbox.md`): build a system in which discoveries change how the
organism discovers its next capabilities. This document records the audit, the architectural hypothesis, the
experiments and their limits. Nothing here is a confirmation. No pinned file, historical result, EH2 seed-2/3
material or sealed task is touched.

## 1. Audit: where the organism stands
- **Genesis** searches programs of a bounded JSON DSL by typed bottom-up enumeration with observational equivalence,
  a scheduled portfolio and backward witnesses. About 25,000 program executions per second.
- **Cosmos to Genesis** works in one direction: acquired witnesses raise solves (PROP-1A, confirmed twice).
- **Feedback is not shown.** OURO-DEV2 found no feedback-specific effect. OB1 (guidance learned from search traces)
  was negative: every rule cost about twice what it saved.
- **EH2-0** showed that the largest known gain is a change of representation outside the DSL (raw 9, oracle 82 of 88).
- **EH2-A1** can construct 1,700 to 3,400 candidate representations per environment but can afford 1 to 7 probes at
  A0-matched cost. With 40 times the budget it finds the depth-3 bits encoding and nothing at depth 4.

**The recurring pattern:** each new capability widens a search space, and the organism has no cheap way to decide
which part of it deserves an expensive test.

**Why OB1 failed and this case differs.** In OB1 a candidate cost 1.4 ms to execute, so any rule had to cost less than
that. A representation candidate costs 1.5 to 6 CPU seconds to probe. A test that costs 15 ms per candidate is 100
times cheaper than the thing it avoids. Guidance pays where evaluation is expensive.

## 2. Architectural hypothesis
1. **Valuation before search.** The organism already owns a vocabulary of short programs. Used as *signatures*, they
   describe what an encoding does to a task without running any downstream search:
   - `inv(q)`: q(E(x)) = q(E(y)) on all visible cases of a task, and q(E(x)) is not constant
   - `sol(q)`: q(E(x)) = E(y) on all visible cases
   - A candidate's **gain** is its count over tasks and signatures minus the count of the raw form.
2. **The search policy is a mechanism.** How candidates are ordered before probing is plain data, executed by fixed
   code, with a contract, provenance and a validation record. The organism holds a grammar of such policies and
   learns from its own invention experiments which one to use.
3. **Every invention experiment is remembered,** including failures, with its motivation, mechanism, evidence, costs,
   verdict and what it suggests next.
4. **A fixed trust boundary.** A mechanism can change only which candidates are examined and in what order.
   Validation, probes, the adoption rule (margin 2) and scoring on held-back cases are code no mechanism can edit.

## 3. What is implemented
| file | contents |
|---|---|
| `examples/ie_envs.py` | procedural environments: a seeded latent family and a seeded random primitive composition as the hidden coding |
| `examples/ie0_signal.py` | IE-0, the oracle-labelled signal diagnostic; `signatures`, `features` |
| `examples/ie_engine.py` | mechanism records and kinds, the policy grammar (26 bodies), `plan`, the budgeted `session`, `fit_logit`, `conclude` |
| `examples/ie_run.py` | IE-1, the three-phase developmental experiment |

**Mechanism kinds** (extensible through `ie_engine.KINDS`): `search-policy`, `construction-prior`, `ranker-weights`,
`representation`.

**Session** (one invention experiment, one CPU budget, one process):
1. construct candidates (EH2-A1 engine, unchanged)
2. raw probes
3. order candidates by the policy; scoring may not consume the last 30 % of the budget
4. validate and probe in that order (0.3 s per task); every 5th probe follows enumeration order (kept exploration)
5. second probe (1.0 s) of the top 3; the committed adoption rule decides

## 4. Degrees of autonomy (not to be conflated)
| element | who made it |
|---|---|
| the idea of signatures, the two tests `inv` and `sol`, the count, the policy grammar, the logistic learner | the engineer (LLM-assisted, Fable). Scaffolding, not invention by the organism |
| the signature vocabulary | the organism's own enumerator (levels 1 and 2) |
| which policy of the grammar is used (M1) | acquired: selected by the organism's own budgeted experiments |
| the linear ranker's weights (LR) | acquired parameters of a human-written learner |
| adopted representations (M2), construction prior | acquired: constructed and selected, respectively derived from adoptions |

No part of this is an autonomously constructed learning algorithm. The organism does not yet write its own policies.

## 5. IE-0: is there a signal? (oracle-labelled diagnostic; `results/ie0-signal-2026-12-04/`)
- **Setup:** 12 procedural environments (seed 7) and the DEV part of bits, runs, perm, grid. 8 acquisition tasks. The
  candidate equal to the true encoding plus 200 seeded random candidates. 252 signatures (27 at level 1).
- **Rank of the true encoding among about 201 candidates** (0 = first):

  | ordering | first | in the first 3 | worst |
  |---|---|---|---|
  | count of all gains | 13 of 16 | 14 | 120 (grid), 98 (runs) |
  | `inv` only | 11 | 14 | 189 (runs) |
  | `sol` only | 12 | 13 | 12 |
  | `inv` and `sol` interleaved | 10 | 14 | 4 |
  | level 1 only, interleaved | 9 | 13 | 37 (perm) |
- The depth-4 perm encoding ranks first under the full count. Enumeration reaches it after about 400 others.
- **Cost:** 1.3 CPU s per candidate for all 252 signatures on 8 tasks. That is as expensive as a probe, so the full
  count cannot be applied to 3,000 candidates. Level 1 on 2 tasks costs about 15 ms.
- **Negative finding:** small *selected* subsets of signatures do not transfer as well as the unweighted count
  (leave-one-environment-out: first in 9 of 16 with 8 selected features). An earlier attempt on three environments
  with probe labels did not transfer at all (held-out AUC 0.5).
- **Headroom on the procedural environments** (8 tasks, 3 s): raw 0 to 5 solved, true encoding 7 to 8.
- These environments informed the design. IE-1 uses a new seed.

## 6. IE-1: three-phase developmental experiment (design fixed before the run)
`examples/ie_run.py`, seed 11, session budget 150 CPU s, 6 acquisition and 6 unseen tasks per environment.

- **Phase 1 (generation 0 to 1), 4 environments.** All 26 policies run a session on the first environment. Half are
  eliminated after each environment (adoptions, then best first-probe utility, then CPU to adoption). The survivor is
  **M1**. A linear ranker **LR** is fitted to the same probe memory.
- **Phase 2 (generation 1 to 2), 8 new environments,** equal budget per session:
  - **M1:** the acquired policy
  - **RANDPOL:** the counterfactual. Same grammar, no acquired preference (a seeded random policy per environment)
  - **ENUM:** enumeration order (the organism before this engine)
  - **LR:** the fitted ranker
  - **ORACLE-FIRST:** labelled ceiling; the true encoding is probed first
  - Adopted representations are **M2**. A construction prior (step bigrams of adopted specs) is derived per lineage:
    PRIOR_A from M1's adoptions, PRIOR_B from RANDPOL's.
- **Phase 3 (generation 2 to 3), 8 new procedural environments and the six EH2 DEV environments,** at the budget and
  at half of it:
  - **A** = M1 + PRIOR_A
  - **B** = M1 + PRIOR_B (the lineage that had no M1 during phase 2)
  - **A0** = M1 alone
  - **ENUM**
- **Evaluation** after phases 2 and 3: unseen tasks, 3 s, RAW, ORACLE and each arm's adopted representation under the
  committed 30/70 deployment policy, one shuffled pool per phase. An arm that adopted nothing is raw search. Arms
  with the same adopted spec share one row.

**Readings, fixed now:**
| question | comparison | reading |
|---|---|---|
| invention efficiency | phase 2: M1 against ENUM, adoptions and unseen valid solves at equal CPU | supported if M1 is higher on both |
| is the gain acquired, or just the grammar? | phase 2: M1 against RANDPOL | if they are about equal, the gain belongs to the engineer's grammar, not to acquisition |
| symbolic against statistical | phase 2: M1 against LR, training CPU reported | reported, no threshold |
| third generation | phase 3: A against B | a feedback-specific effect needs A > B. **Expected: little or none at the full budget,** because M1 already scores every candidate there. The half budget is where a prior can matter |
| does the second-generation mechanism help at all? | phase 3: A against A0 | reported |
| transfer to human-authored environments | phase 3, EH2 DEV: A0 against ENUM | reported; these environments also informed the design (IE-0) |

Each endpoint is reported separately. **No outcome of this run establishes OUROBOROS.**

**Known limits, stated before the run:**
- Procedural environments and candidates share one primitive grammar. Success there may be the benchmark
  rediscovering its own design. Only independently authored environments address this.
- Six tasks per environment and wall-clock probes make single-environment outcomes noisy.
- The `sol` test at level 1 or 2 is a tiny search. Part of the signal is "the task is trivial under this encoding".
- The acquired object in phase 1 is a choice among 26 human-written policies. That is selection, not invention.

## 7. IE-1 results (2026-12-04; `results/ie1-2026-12-04/`; development; design committed at 5dc45ba before the run)
202 sessions, 24,265 CPU s in total (phase 1: 7,076). Seed 11. All counts are from one run.

**Phase 1.** In the first environment 16 of 26 policies adopted a representation. The survivor **M1** is a single
stage: count of `inv` and `sol` gains, level-1 signatures, first 2 tasks. LR was fitted on 1,499 probes (388
positive) in 2.8 CPU s.

**Phase 2** (8 new environments, 48 unseen tasks, 150 CPU s per session):

| arm | adopted (of 8) | adopted the true encoding | unseen valid (of 48) | mean CPU s to the adopted candidate |
|---|---|---|---|---|
| RAW | | | 17 | |
| ENUM | 5 | 3 | 32 | 91 |
| RANDPOL | 7 | 6 | 44 | 103 |
| LR | 7 | 6 | 44 | 94 |
| **M1** | 8 | 6 | 45 | 97 |
| ORACLE-FIRST | 8 | 8 | 46 | 23 |
| ORACLE | | | 46 | |

**Phase 3** (unseen valid solves; adoptions in brackets):

| arm | procedural, 150 s (of 48) | procedural, 75 s | EH2 DEV, 150 s (of 36) | EH2 DEV, 75 s |
|---|---|---|---|---|
| RAW | 18 | 18 | 7 | 7 |
| ENUM | 33 (6) | 19 (2) | 11 (2) | 12 (2) |
| A0 = M1 | 35 (6) | 25 (4) | 16 (3) | 13 (2) |
| A = M1 + PRIOR_A | 37 (7) | 25 (4) | 13 (2) | 7 (0) |
| B = M1 + PRIOR_B | 34 (6) | 25 (4) | 13 (2) | 7 (0) |
| ORACLE | 44 | 44 | 26 | 26 |

**Readings, as fixed before the run:**
1. **Invention efficiency: supported on development data, with a clear boundary.**
   - Phase 2: M1 45 against ENUM 32 at equal CPU, with 8 against 5 adoptions. The difference comes from the
     environments whose true encoding has depth 3, which enumeration does not reach in the budget.
   - Phase 3, procedural, full budget: 35 against 33. Six of the eight true encodings there have depth 2, and
     enumeration covers depth 2 inside 150 CPU s. **The screen pays only where the useful candidate lies beyond what
     enumeration can afford.** At half the budget it is 25 against 19.
   - bits (EH2 DEV): the true depth-3 encoding is ranked first and adopted after 54 CPU s with 3 probes, and unseen
     solves go from 1 to 6 of 6. Enumeration did not reach it in 150 CPU s. The 40× EH2-A1 diagnostic needed 663.
   - Not reached: the depth-4 encodings of perm and grid (ranked 53rd and 753rd). poly stays unconstructible.
2. **Acquired metareasoning: not shown.** M1 45 against RANDPOL 44. A random policy from the grammar does as well
   as the selected one. The gain belongs to the engineer's signature screen, not to anything the organism acquired.
   Phase 1 cost 7,076 CPU s and bought no measurable advantage.
3. **Statistical alternative: no advantage.** LR 44 against M1 45.
4. **Third generation: no feedback-specific effect.** A against B: 37 against 34 at the full budget (one environment
   differs), identical at half. This is what the design predicted. The construction prior adds nothing on procedural
   environments (A 37, A0 35).
5. **The second-generation mechanism harms transfer.** On the EH2 DEV environments the prior derived from procedural
   adoptions lowers the result: 13 against 16 at the full budget and 7 against 13 at half, where it adopts nothing.
   It encodes the generator's habits, as warned in the limits.
6. **Retention.** No arm adopted anything in the null environment (6 of 6 preserved in every arm).

**What else the memory shows:**
- **Kept exploration mattered.** In runs the policy ranks the true encoding (`group`, depth 1) around 900th, the known
  weakness of these counts on pair-valued encodings. It was still adopted at the full budget because every 5th probe
  follows enumeration order.
- **Cost.** Scoring all candidates at level 1 on 2 tasks costs 50 to 60 CPU s, a third of the session. At half budget
  only about half of the candidates are scored and 3 probes remain.
- **Adopted is not always the true encoding.** Several adopted candidates are useful relatives of it (for example
  `diff` alone where the truth is three steps). Adoption is by utility, as designed.

## 8. Where this leaves the three milestones
| milestone | status |
|---|---|
| invention efficiency | first evidence on development data: about 10 times less CPU than enumeration on bits and on depth-3 procedural environments; no gain at depth 2; depth 4 not reached |
| acquired metareasoning | **not shown**; selecting among 26 near-equivalent policies taught the organism nothing a random draw did not give |
| causal self-improvement | **not shown**; A = B, and the derived prior is harmful out of distribution |

**Why the acquisition part failed, and what to test next (development only):**
1. **The grammar left nothing to learn.** 24 of 26 policies are variants of one idea that already works. A space in
   which choices differ in value is needed: for example policies over *which signatures exist*, not how they are
   summed.
2. **The second-generation mechanism was a statistic of past answers.** A prior over step patterns transfers only
   inside one generator. A mechanism that transfers has to be about tasks, not about past specs.
3. **A candidate for real feedback:** let adopted representations extend the signature vocabulary itself (signatures
   computed through an adopted encoding), so that what was discovered changes what can be *recognised* later. This
   is untested.
4. **The known blind spot** (pair-valued encodings, depth 4) is a property of the engineer's two tests. The organism
   proposing its own tests is the open step from selection to invention.

## 9. Connections
- **EVENT HORIZON:** the screen is a candidate answer to the open EH2-A1 budget problem (option 4). It was designed
  by the author of the environments, so it needs independently authored environments before any registered use.
  It does not change the frozen EH2-A design; adopting it there needs a prospective amendment and Astra's review.
- **OUROBOROS:** unchanged. No feedback-specific effect has been shown here either.
- **WORMHOLE:** the negative transfer of the prior is a small instance of its question (what carries across domains).
- **EDEN:** nothing yet.

## 10. Audit notes from the recorded sessions (2026-12-04, after Astra's review; nothing re-run)
Astra reviewed the IE-1 report and asked four questions before any IE-2. These answers come only from the 202
recorded sessions: `python examples/ie1_audit.py` writes `results/ie1-audit-2026-12-04/audit.json`. No new session,
probe or evaluation was run. Three statements in sections 7 and 8 are corrected here; the original text is kept.

**1. Why did a random policy do as well as the selected one? Both reasons apply.**
- **The grammar is two clusters, not a gradient.** In the first elimination round (one environment, all 26
  policies) 16 adopt and 10 do not. The 10 are `enum`, `random` and all 8 single-stage level-2 screens. A level-2
  screen costs 0.7 to 0.9 CPU s per candidate, so it scores about 100 of 3,000 candidates before the probe floor and
  then falls back to enumeration order.
  **Correction:** section 8 says 24 of 26 policies are variants of one working idea. The recorded split is 16 and 10.
- **Selection had no power inside the working cluster.** The four finalists tie on adoptions (2) and summed utility
  (11). M1 won on summed CPU: 462.92 against 463.02 CPU s. Two of the four phase-1 environments produced no adoption
  under any policy, so they carried no information.
- **RANDPOL was not unlucky enough to show the difference.** It drew a fresh policy per environment: 6 from the
  working cluster and 2 from the failing one. One failing draw lost an adoption (s11_11). The other still adopted,
  because the answer had depth 2 and lay inside the 102 candidates it could score.
- Eight sessions per arm cannot separate 45 from 44 in any case.

**2. Why did the prior harm transfer?**
- **What it holds:** 19 step bigrams (A) and 17 (B), 17 of them shared. Its vocabulary is `divmod`, `diff`, `fst`,
  `group`, `swap` and `enum^-1`.
- **What it memorised:** the generator's taste. In the 20 generated codings `divmod` is 30 of 50 primitive uses;
  `nz` and `sortp` never occur; 19 of 20 latent kinds are ints, low or incr. The true bits encoding
  (`fst^-1 then nz^-1 then enum^-1`) shares 1 of its 4 bigrams with the prior.
- **How it harms:** `plan` sorts by the prior first, so the prior decides which candidates are scored when the
  budget does not cover all of them, and it breaks every tie in the score. The level-1, 2-task score is a small
  integer, so ties are large.
  - Half budget (about 55 % of candidates scored): on bits the true encoding goes from rank 0 without the prior
    (adopted after 3 probes) to rank 2,926 (A) and 2,568 (B), never scored.
  - Full budget (all scored): bits 0 to 3, perm 53 to 289, runs 982 to 1,829 (A).

**3. Why were depth-4 representations not reached?**
- **The generator never produced one.** The 20 codings have depth 2 (10) and depth 3 (10). The depth-4 evidence is
  two EH2 DEV environments, perm and grid. No claim about depth 4 in general follows from this run.
- **Generated and scored: yes.** perm has 1,248 depth-4 candidates of 1,577, grid 1,757 of 2,122. All were scored
  at the full budget. Enumeration and the acquisition budget are not the bottleneck.
- **perm: screening fidelity.** The level-1, 2-task screen ranks the true encoding 53rd. About 46 ranked probes were
  affordable (57 probes, every fifth one exploratory), so it was missed by about 7 places. IE-0's full count
  (level 2, 8 tasks) ranks it first but costs about 1.3 CPU s per candidate. A level-2 second stage on a few per
  cent of candidates might fit the budget; phase 3 ran only M1, so this is untested.
- **grid: missing signatures.** Rank 753 in the session and 120 under IE-0's full count. The two tests see little
  in pair-valued encodings.
- **runs: the screen is worse than enumeration.** The true encoding has depth 1. Enumeration probes it 10th; the
  screen ranks it 982nd.
- Even the supplied true encoding solves only 2 of 6 unseen perm tasks.

**4. What does screening really cost?**
| arm (phase 2 means, CPU s) | construction | scoring | probes | session | probes run | CPU at adoption |
|---|---|---|---|---|---|---|
| ENUM | 15.8 | 0 | 119.1 | 141.7 | 69 | 91.0 (5 adoptions) |
| M1 | 16.6 | 59.4 | 54.7 | 137.4 | 38 | 96.5 (8) |
| LR | 16.4 | 57.3 | 57.4 | 137.8 | 40 | 94.0 (7) |
| RANDPOL | 16.5 | 79.1 | 37.0 | 138.9 | 22 | 103.2 (7) |
| ORACLE-FIRST | 16.2 | 0 | 116.6 | 139.7 | 69 | 22.7 (8) |
- **18 ms per candidate, not 15,** for M1's screen; 28 to 34 ms averaged over the grammar's policies.
- **Scoring is 43 % of the session** (59 of 137 CPU s), and construction another 12 %.
  **Correction:** section 7 says a third.
- **The screen buys reach, not speed.** The first ranked probe cannot start before about 82 CPU s. Where enumeration
  adopts at all, it adopts as early (91 against 96 CPU s in phase 2) or earlier (77 against 100 in phase 3). The
  oracle order adopts after 23.
  **Correction:** section 8's "about 10 times less CPU than enumeration" holds for bits against the 40× diagnostic
  (54 against 663 CPU s). It does not hold where enumeration also succeeds.
- **Nothing is reused.** Every environment pays the same 60 CPU s again. As built, the screen is a fixed cost per
  environment, so a longer history does not make it cheaper.
- At 75 CPU s scoring is capped at 30 s, about 55 % of candidates are scored and 3 probes remain.

**5. The 37 against 34 in phase 3 is probe noise, not an ordering effect.**
- The two priors differ by 2 of 19 bigrams. In s11_18 lineages A and B probe the same first five candidates and
  both probe the true one with first-stage utility 1. The second-stage probe returns utility 2 for A (adopt) and 1
  for B (keep raw): 6 against 3 unseen solves, which is the whole difference.
- The same flip, on one candidate at the adoption margin of 2, separates A (37) from A0 (35) in s11_15.
- The probes are timed and 12 workers ran together. Repeat-probe variance at the margin has to be measured before
  a difference of one environment is read as anything.

**6. Two structural limits the audit should weigh.**
- **Shared grammar.** Codings are composed from the same 9 primitives that candidates are built from, so the true
  encoding is constructible in 16 of 16 phase-2 and phase-3 procedural environments by design. The benchmark is
  favourable to the engine.
- **The mechanism interface is not extensible by the organism.** There are four kinds in a fixed table,
  `mechanism()` rejects any other, and `plan` interprets a fixed body. A new kind needs a person to register it and
  to write its interpreter.

**What this fixes for an IE-2 design (not started; it waits for Astra's audit):**
- A mechanism is charged its full per-environment cost. A mechanism that lowers the 60 CPU s is itself a candidate.
- Arms are compared on paired environments with repeated probes, and on more than 8 environments.
- The environments include depth 4, primitives the acquisition phase never saw, and independently authored cases.
- Astra's comparison arms: fixed signatures; added random signatures; hand-designed signatures at matched budget;
  signatures from shuffled or unrelated acquisitions; signatures derived from the actual acquired representations;
  a statistical ranker at matched training cost.

## 11. Three architectural questions before IE-2 (2026-12-04; recorded data and code only)
After the section-10 notes Astra asked for three questions to be audited before any IE-2. Nothing was run or timed:
`python examples/ie_arch_audit.py` reads the IE-0 feature file and the IE-1 sessions and writes
`results/ie-arch-audit-2026-12-04/audit.json`.
**Limits:** ranks are among the true encoding and 200 sampled candidates per environment (not the ~3,000 of a
session), over 8 tasks, on 16 development environments that informed the design. These are indications, not results.

**1. Can screening be reused, cached or evaluated selectively without losing recall? Partly.**
- **Where the cost is.** 18.1 ms per candidate at 2 tasks (108 sessions) and 47.9 ms at 6 tasks (11 sessions). The
  cost is signature execution on the encoded cases and grows with the number of tasks. The raw side is computed once;
  nothing is shared between candidates.
- **A lossless saving exists.** 13 of the 27 level-1 signatures never differ from raw on any recorded candidate:
  the ten constants `d_k0` to `d_k9` (a constant cannot pass either test), `adjacent`, `columns` and `render`.
  Without them the count is unchanged (true encoding first in 7 of 16 either way). Their share of the CPU needs a
  profile; constants are probably cheap.
- **Blind subsampling loses recall in proportion.** Random subsets of 14, 7 and 3 signatures put the true encoding
  first in 5.1, 3.5 and 1.8 of 16 environments, against 7 for all 27.
- **97 % of sampled candidates have no net gain over raw,** and the session pays the full price for each. Stopping a
  test at its first failing case and scoring one task before the second are the obvious savings. Their recall
  cannot be computed from the records, which hold counts per task set.
- **One execution table can serve many tests.** The code already runs every signature on E(x) and on E(y) for every
  case. Any test of the form p(E(x)) = q(E(y)) can be read from that table without further executions: 729 pairs
  at level 1 against the 54 in use (`inv` is the pair (q, q), `sol` is (q, identity)).

**2. Can Cosmos tell when acquired knowledge applies? Not with either cheap check tried here.**
- **The prior fails inside its own generator too.** With the prior deciding the scoring order and 55 % of candidates
  scored, the true encoding is never scored in 6 of 16 environments: all four human-authored ones and 2 of the 12
  generated ones (s7_1 and s7_5, whose truth uses `snd`, which the prior lacks).
- **Where it helps it is nearly redundant.** In the other 10 the screen alone ranks the truth at 6.5 or better; the
  prior moves three of them to first place by breaking ties.
- **Check A, agreement:** score 40 random candidates and compare the gains of prior-favoured ones with the rest. It
  says "use the prior" in 15 of 16 environments, including all 6 where it harms. Prior-favoured candidates score
  higher everywhere, whether or not the truth is among them.
- **Check B, similarity:** distance from an environment's raw signature profile to the nearest generated one. Harmful
  cases span 4.6 to 18.6 and harmless ones 1.1 to 9.1. The ranges overlap.
- **Consequence.** The prior is unconditional: nothing in it refers to the environment. Applicability needs knowledge
  of the form "if the tasks show property P, favour pattern Q". Until that exists a guard is needed: acquired
  knowledge may reorder candidates but never decides which ones are examined.

**3. Can the fixed kinds be complemented by a small, safe executable language? The language exists; the hooks do not.**
- **The base language is already bounded and typed:** type inference before execution, at most 48 nodes, fuel 256,
  depth 24, bounded values, a meter, and the trusted `execute`. Signatures are programs in it. What is missing is a
  typed place where such a program acts as a mechanism.
- **One hook was tried on the records: a ranker,** a program from the count vector to an integer. All 252 of the
  organism's enumerated programs were executed on the recorded vectors. 18 are integer-valued and not constant, and
  they give 11 distinct rankings. The engineer's `both` policy is one of them (`sum(input)`), and no other does
  better on the 12 generated environments. In hindsight one program that reads a single count ranks the perm truth
  first, but it is first in 0 of 12 generated environments, so selection would not have found it.
- **Reading.** How counts are combined is exhausted. The leverage is in what is counted, and there the organism has
  no freedom: `inv` and `sol` are two Python templates. The pair form in question 1 turns tests into data built
  from the organism's own programs at no extra execution cost. It cannot be evaluated from the records.
- **Still human-closed one level up.** The hook types (test, ranker, guard) would be human-defined. Composing
  programs inside them is not open-ended self-modification.

**Path proposed for IE-2 (for the audit to accept or change; not started):**
1. Engineering first, credited to nobody's acquisition: a profile, removal of the dead signatures, early exit.
2. The test hook: tests as pairs of the organism's programs read from one execution table. The acquired mechanism
   is a set of tests derived from adopted representations, against Astra's arms (fixed, random, hand-designed,
   shuffled-source, statistical ranker) at matched CPU including the cost of deriving them.
3. The guard: acquired knowledge never controls which candidates are scored.
4. Readouts on primitives absent during acquisition and on independently authored environments, with repeated
   probes at the adoption margin.

## 12. IE-2a: engineering and the signal in relations between programs (2026-12-04, diagnostic)
Astra approved the IE-2 direction with five additions: outputs of invention must be usable as inputs to further
invention; protected search channels instead of a reorder-only guard; marginal utility for acquired tests;
inactive signatures are not to be treated as useless without a rule; repeated or deterministic probes.

**Engineering (the engineer's, credited to no acquisition).** `examples/ie2_table.py`:
- **A relation** (p, q) holds on a task when p(E(x)) = q(E(y)) on every visible case, p is defined everywhere and
  p(E(x)) is not the same value in every case. IE-1's `inv` is (q, q) and `sol` is (q, identity).
- **One memo per (program, side, case), case-major evaluation with early exit:** a pair that fails on a case is
  dropped, and a program no surviving pair needs is not executed again.
- **Constants removed by rule.** A program that returns the same defined value on every generic input cannot make a
  non-constant left side. This removes the ten `d_k*` literals. `columns`, `adjacent` and `render` are kept: they
  were inactive on the recorded data, which does not show they are useless.
- **Work is counted in deterministic units:** program executions plus encoder and decoder applications.
- **Paired timing** (same 60 candidates per environment, 2 tasks, same process, 16 environments, unprofiled):
  IE-1's feature code 21.1 ms per candidate, the table with the two IE-1 tests 4.2 ms, the table with all 324 pairs
  4.35 ms. About 130 work units against up to 864 executions. All pairs cost almost nothing more than the two tests.

**Signal** (`examples/ie2a_signal.py`, `results/ie2a-signal-2026-12-04/`). Same environments, tasks and sampled
candidates as IE-0. Rank of the true encoding among itself and 200 sampled candidates, by the plain count of gains:
| relations counted | true first (of 16) | true in top 10 | notable |
|---|---|---|---|
| the two IE-1 tests (diagonal) | 7 | 11 | |
| all pairs of base programs | 9 | 11 | perm 16.5 to 0; s7_6 6.5 to 37 (worse) |
| + programs enumerated on lists of pairs | 10 | 12 | |
| + three hand-written views | 1 | 1 | runs 146.5 to 0, grid 87.5 to 19; generated truths fall to rank 60-160 |
| + views of the other generated environments' true encodings | 11 | 14 | s7_1 45.5 to 0, s7_5 31 to 1 |
| + views of codings of unrelated generated environments | 7 | 14 | s7_1 to 1, s7_5 to 6 |
| everything | 10 | 14 | |
- **There is signal beyond the two tests,** in off-diagonal pairs and in views.
- **No single set is right everywhere.** Hand views solve runs and wreck the generated environments when summed in.
  Which relations to count has to depend on experience: this is what selection is for.
- **Views are expensive:** 6,000 to 11,000 work units per candidate with 49 views on 8 tasks, against about 540 for
  the base table. An acquired set has to be compact.
- **Limits:** oracle-labelled; 201 sampled candidates; the "other environments' encodings" are true encodings, a
  stand-in for what an organism might adopt; unrelated codings come from the same generator.

## 13. IE-2: design and readings (fixed before the run; development only)
**Question.** Does a set of relations the organism selects from its own probe experience, and do views taken from
representations it adopted itself, improve later invention at matched work, beyond the generator its experience came
from?

**The mechanism** (`examples/ie2_engine.py`). A relation set is plain data: `{'relations': [[family, left, right]],
'views': [{'id', 'spec', 'dir'}]}`. A view is the encoder or decoder of a primitive composition, applied before a
program on both sides, on the left or on the right. The trusted primitive code executes it.
- **Engineer's scaffolding:** the relation form, the three view placements, the count as score, the selection
  procedure, the channels and their sizes.
- **The organism's:** the programs (its own enumerator), the probe outcomes, the adopted representations that become
  views, and which relations end up in the set.

**Selection by marginal utility.** Rows are the candidates the organism probed (utility = tasks solved with the
encoding minus tasks solved raw, at 0.3 s) plus 300 seeded unprobed candidates per environment with utility 0. That
is the one label-free assumption: an unprobed candidate is presumed not useful. V(H) = mean over environments of the
soft concordance between the count over H and the utilities, minus 0.05 × cost(H). The soft concordance is the mean
over (useful, not useful) pairs of the logistic of their score difference. Cost is the number of distinct
(program, side) and (view, side) executions relative to the full base table. Greedy: add the relation with the
largest U(h | H) = V(H + h) − V(H); stop at U ≤ 0.0001 or 40 relations. A relation that repeats what H already
tells adds less than a complementary one.
- **Changed after the smoke test (throwaway seed 5, before this design was committed):** the hard concordance
  saturated after one or two relations, because a handful of positives is separated at once. The soft form keeps
  rewarding margin, with diminishing returns against the cost.

**Protected channels** (identical budgets in every arm; shares are illustrative, not tuned):
| channel | what orders it | slots |
|---|---|---|
| B baseline | the two IE-1 tests on 2 tasks, all candidates | 8 |
| A mechanism | the arm's relation set on all 6 tasks; candidates taken alternately from the B order and the enumeration order, until the work spent equals the work of B | 8 |
| E explore | enumeration order | 4 |
B and E are the same in every arm, so a wrong mechanism can cost at most the 8 slots of A.

**Probes.** Timed, so each (environment, candidate) is probed once and all arms share the result. An arm promotes
its 3 best first-stage candidates; second-stage probes (1.0 s) are repeated 3 times and the median decides, with
the adoption margin of 2 unchanged. Unseen tasks: 6 per environment at 3 s, RAW and ORACLE included.

**Phases** (`examples/ie2_run.py`, seed 21, primitive family A = divmod, diff, fst, snd, swap):
1. **Experience:** 8 family-A environments, channels B and E plus 8 random candidates. REL1 is selected over all
   pairs of base programs.
2. **Discovery:** 8 new family-A environments with REL1 in channel A. The representations adopted there are the
   genuine views. All experience so far feeds the next selection.
3. **Selection, same procedure, different pools:**
   - **REL:** base programs only.
   - **GEN:** plus views of the organism's own adoptions.
   - **UNREL:** plus views of codings of generated environments it never met, matched in number and depth.
   - **RAND:** plus views of random candidates of the same depth.
   - **HAND:** plus three hand-written views.
   - **LR:** logistic ranker on base relation gains (control).
4. **Test:** 8 family-A, 8 family-B (every coding uses a primitive absent from all experience), 4 depth-4, the
   human-authored bits, runs, perm and grid, and the controls poly and null. Arms FIXED (the two IE-1 tests in
   channel A), ALLPAIRS, REL, GEN, UNREL, RAND, HAND, LR.

**Endpoints.** Primary and deterministic: the true encoding is among the arm's 20 probe slots, and among the top 8
of channel A alone. Secondary: adoptions and unseen tasks solved. Reported per group and for unfamiliar
environments (family B and human-authored) separately. Acquisition work per pool is reported.

**Readings, fixed now:**
1. **Acquired relations:** supported on development data only if REL has the true encoding in its slots in at least
   2 more environments than FIXED and than ALLPAIRS, with unseen solves not below either. Otherwise not shown.
2. **Feedback through acquired programs:** supported only if GEN exceeds REL, UNREL and RAND each by at least 2
   environments and solves more unseen tasks than each. If GEN beats REL but not UNREL or RAND, views help and
   acquisition is not shown.
3. **Engineer against organism:** if HAND is at least as good as GEN, the engineer's views still dominate.
4. **Transfer:** the same comparisons on family B and the human-authored environments alone. It transfers only if
   the sign holds there by at least 1 environment and no group loses 2 or more.
5. **Negative transfer:** environments where an arm misses a truth that FIXED finds are listed per arm.
6. **Statistical control:** LR against REL, same experience.
7. **Retention:** nothing adopted in null; no arm more than 1 unseen task below RAW in the controls.
8. **Compactness:** relations selected, their cost, candidates scored in channel A.
No reading supports an OUROBOROS claim. One seed, development data.

**Known weaknesses, stated before the run:**
- Positives are scarce: about one useful candidate per environment in the smoke test, so selection has little to learn from.
- The 16 environments of IE-2a and the DEV environments informed this design.
- A view through an adopted representation is close to scoring a deeper candidate of the same grammar.
- The unrelated control shares the generator; a truly unrelated source does not exist yet.
- Environments, candidates and tests have one author.

## 14. IE-2 results (2026-12-04; `results/ie2-2026-12-04/`; development; design committed at 78e0717 before the run)
One seed (21), 12 workers, 1,780 s wall, 7,873 CPU s in environment jobs. No code changed between the design commit
and the run (the stamp says `dirty` because of untracked results and working-copy site files). Every number below is
read from `summary.json`, `mechanisms.json` and `test.json`.

**Short version.** By the readings fixed in section 13, neither acquisition claim is shown. Compact relation sets find
more true encodings than the two IE-1 tests, and sets with views find more again, but views of codings the organism
never met did at least as well as views of its own adoptions, and nothing transferred to the unfamiliar environments.
The protected channels worked: no acquired arm lost a truth that FIXED found. No OUROBOROS claim.

### 14.1 What was acquired
| set | relations | through views | selection value | cost | selection work (units) |
|---|---|---|---|---|---|
| REL1 (phase 1, 2,624 rows, 69 useful) | 9 | 0 | 0.9446 | 0.412 | not recorded |
| REL | 13 | 0 | 0.9374 | 0.500 | 2.2 M |
| GEN | 11 | 4 (views g1i = decoder of `diff`, g4i = decoder of `divmod(3) then fst`) | 0.9450 | 0.529 | 12.5 M |
| UNREL | 12 | 6 (views u0f, u1f: encoders of two codings never met) | 0.9451 | 0.559 | 8.6 M |
| RAND | 10 | 1 (view r6f: `group then divmod^-1(7) then diff^-1`) | 0.9395 | 0.471 | 10.3 M |
| HAND | 13 | 0 (identical to REL) | 0.9374 | 0.500 | 7.9 M |
| LR | 40 weights | — | — | — | 7.3 CPU s to fit |

Phase 2 (8 new family-A environments, REL1 in channel A): 7 adoptions against 6 for FIXED, truth in the slots in 4
against 3. The 7 adoptions became the genuine views; 2 of the 7 were the true encoding of their environment.
- Selection on phases 1 and 2 used 5,260 rows with 125 useful candidates.
- Selection picked off-diagonal relations IE-1 could not express, e.g. `last(E(x)) = head(E(y))` and
  `sort(E(x)) = reverse(E(y))`.
- Selection work differs by pool (2.2 M to 12.5 M units). It was reported, not matched. A view pool costs 4 to 6 times
  the base pool to select from.
- The random view pool is drawn from the whole candidate grammar, so it contains primitives outside family A (`group`,
  `enum`). The organism's own views cannot.

### 14.2 Test: 24 environments with a constructible true encoding
Baseline and exploration slots alone contain the truth in 8 of 24.
| arm | truth in the 20 slots | in top 8 of channel A | adoptions (true) | unseen solved of 144 | candidates scored in A (mean) |
|---|---|---|---|---|---|
| RAW | — | — | — | 50 | — |
| FIXED (two IE-1 tests) | 12 | 12 | 13 (12) | 98 | 892 |
| ALLPAIRS (all 324, engineered) | 13 | 12 | 12 (11) | 96 | 851 |
| REL (selected, base) | 14 | 12 | 15 (14) | 103 | 1,477 |
| GEN (own adoptions as views) | 17 | 16 | 16 (15) | 108 | 1,600 |
| UNREL (unmet codings as views) | **19** | **18** | 16 (15) | 106 | 1,540 |
| RAND (random candidates as views) | 15 | 14 | 16 (15) | 108 | 1,605 |
| HAND (hand views offered) | 14 | 12 | 15 (14) | 103 | 1,477 |
| LR (logistic ranker, control) | 15 | 14 | 14 (13) | 101 | 937 |
| ORACLE (generated environments only, 120 tasks) | — | — | — | 110 | — |

By group, truth in slots / unseen solved:
| group | RAW | FIXED | ALLPAIRS | REL | GEN | UNREL | RAND | HAND | LR | ORACLE |
|---|---|---|---|---|---|---|---|---|---|---|
| family A (8 envs, 48 tasks) | 27 | 4 / 36 | 3 / 31 | 5 / 38 | 6 / 38 | 8 / 41 | 5 / 38 | 5 / 38 | 5 / 36 | 43 |
| family B, primitives never met (8, 48) | 10 | 7 / 42 | 7 / 42 | 7 / 42 | 8 / 45 | 8 / 45 | 7 / 42 | 7 / 42 | 8 / 45 | 45 |
| depth 4 (4, 24) | 12 | 0 / 12 | 1 / 12 | 0 / 12 | 2 / 17 | 2 / 12 | 1 / 17 | 0 / 12 | 1 / 12 | 22 |
| human-authored bits, runs, perm, grid (4, 24) | 1 | 1 / 8 | 2 / 11 | 2 / 11 | 1 / 8 | 1 / 8 | 2 / 11 | 2 / 11 | 1 / 8 | — |
| controls poly, null (2, 12) | 6 | 0 / 6 | 0 / 6 | 0 / 6 | 0 / 6 | 0 / 6 | 0 / 6 | 0 / 6 | 0 / 6 | — |

Unfamiliar environments (family B and human-authored, 12 environments, 72 tasks): FIXED 8 / 50; every other arm
9 / 53. The ninth environment differs: `perm` for ALLPAIRS, REL, RAND and HAND; `s21_7b` for GEN, UNREL and LR.

### 14.3 The eight readings, as fixed
1. **Acquired relations: not shown.** REL has the truth in 14 environments against 12 for FIXED (+2) and 13 for
   ALLPAIRS (+1). The rule needed at least +2 over each. Unseen solves are not below either (103 against 98 and 96).
   It misses the rule by one environment.
2. **Feedback through acquired programs: not shown. Views help; acquisition is not shown.** GEN exceeds REL by 3
   environments and RAND by 2, and is 2 below UNREL (17 against 19). Unseen: GEN 108, REL 103, UNREL 106, RAND 108.
   The rule needed GEN ahead of all three on both measures.
3. **Engineer against organism: the hand views do not dominate.** HAND 14 / 103 against GEN 17 / 108. Selection took
   no relation through a hand view, so HAND is the same set as REL.
4. **Transfer: none.** On the 12 unfamiliar environments REL is +1 over FIXED and 0 over ALLPAIRS; GEN equals REL,
   UNREL and RAND at 9. GEN and UNREL lose `perm` (true rank in channel A: 10 and 8, against 0 for REL). All of GEN's
   advantage over REL comes from family A and depth 4.
5. **Negative transfer against FIXED: none for the acquired arms.** Only ALLPAIRS misses truths FIXED finds
   (`s21_21a`, `s21_22a`, `s21_23a`; 31 unseen against 36 in family A). Between acquired arms there is one case:
   GEN and UNREL lose `perm` relative to REL.
6. **Statistical control: no difference.** LR 15 / 101 against REL 14 / 103, same experience. LR scores 937
   candidates per environment in channel A, REL 1,477.
7. **Retention: holds.** Nothing adopted in `null` or `poly`; every arm equals RAW (6) there.
8. **Compactness.** 10 to 13 relations at cost 0.41 to 0.56 of the full base table. At equal work, channel A scores
   about 1.7 times more candidates than with the two IE-1 tests on six tasks (1,477 to 1,605 against 892).

### 14.4 What the numbers do and do not say
- **Where the extra truths come from.** FIXED misses these and another arm finds them: ALLPAIRS `s21_17a`, `s21_20a`,
  `s21_3d`, `perm`; REL `s21_20a`, `perm`; GEN `s21_17a`, `s21_20a`, `s21_7b`, `s21_0d`, `s21_1d`; UNREL `s21_17a`,
  `s21_18a`, `s21_19a`, `s21_20a`, `s21_7b`, `s21_0d`, `s21_3d`; RAND `s21_20a`, `s21_1d`, `perm`; LR `s21_17a`,
  `s21_7b`, `s21_3d`.
- **The unrelated control is not a weak control.** Its views are true codings of sibling environments from the same
  generator: correct by construction, 7 of 7. The organism's views are its adoptions, of which 2 of 7 were the true
  encoding. So the comparison says that views of good codings from this generator help, and that the organism's own
  are not better than the generator's. This was listed as a weakness before the run and it decided reading 2.
- **Two things changed at once between FIXED and the selected sets:** which relations are counted, and how many
  candidates the budget reaches (1.7 times more). A random set of the same size and cost was not run, so the run does
  not separate selection from compactness. IE-1 found a random policy as good as the selected one; the same doubt
  applies here until that control exists.
- **Finding the truth is not adopting it.** UNREL has the truth in its slots in 19 environments and adopts 15. In
  `s21_17a`, `s21_19a` and `s21_3d` the truth was probed and not adopted; in `s21_0d`
  RAW already solves all six unseen tasks. Downstream, GEN and RAND (108) are ahead of UNREL (106).
- **Depth 4 opened a little.** FIXED reaches no depth-4 truth. GEN and UNREL reach 2 of 4, and `s21_1d` is adopted by
  GEN and RAND (unseen 1 to 6). The human-authored depth-4 `perm` is adopted by ALLPAIRS, REL, RAND and HAND.
- **Still unsolved by every arm:** `runs` (true rank in channel A 257 to 463), `grid` (147 to 910; every arm adopts the
  same untrue encoding, worth one task), `s21_2d` (68 at best).
- **Repeated probes mattered little, and not nothing.** 3 of 109 second-stage candidates had disagreeing repeats; in 2
  a single probe could have crossed the adoption margin the other way.
- **Screening cost.** 3,033 of 5,800 CPU s in the 26 test environments (52 %), serving 8 arms from one table.
- **Sizes.** One seed. The differences that decide the readings are 1 to 3 environments out of 24.

### 14.5 Engineered and acquired, kept apart
- **Engineered by us:** the execution table (21.1 to 4.2 ms per candidate), removal of constants by rule, work units,
  the relation form, view placements, the selection procedure, the channels, shared and repeated probes.
- **Chosen by the organism from its own experience:** which relations are in the set, and the adopted representations
  offered as views. The first is close to its fixed reading and unseparated from compactness. The second shows no
  advantage over views it did not acquire.

### 14.6 Open, for Astra's audit (nothing below has been run)
1. A random relation set of the same size and cost as REL, and a random view set matched to GEN's cost. Without it,
   selection is not separated from compactness.
2. The same design on more seeds before any further mechanism. Every reading here turns on 1 to 3 environments.
3. A source of views that does not share the generator, so the unrelated control stops being an oracle in disguise.
4. Match selection work across pools, or charge it to the arm's test budget.
5. `runs` and `grid`: pair-valued encodings have had no useful signal in IE-0, IE-1 or IE-2.

## 15. Before IE-3: is ranking the wrong kind of feedback? (2026-12-04; analysis, recorded data, one deterministic count)
Astra accepted IE-2's negatives and asked for a different question before any IE-3: instead of acquiring better
orderings inside a fixed space, can acquired discoveries change what is computationally reachable? Nothing in this
section was timed or probed. IE-3 is not started.

### 15.1 The pattern, read from the registry
| experiment | what the acquired thing does | acquired against its control | status |
|---|---|---|---|
| CA2: library compressed from own solutions | adds steps to the search (reach) | +11.2 per 40 on related tasks, +1.0 on unrelated; sealed family +15 pp, 9 wins / 0 losses | **confirmed** |
| PROP-1A: acquired witness functions | adds a search direction (reach) | 99 of 166 against SHAM 45 and forward 46 | **confirmed** |
| OURO-ACQ: witnesses used to find witnesses | reach, in discovery | 92 certified against 36 at matched CPU, sham 39 | supported (dev) |
| H28, HD1: externally supplied seeds and archives | adds steps nobody needed | every seed worse than empty (−16, −26) | failed / not supported |
| DL1: laws derived from the learned library | second generation | 0 solves used one, 5 seeds | not supported |
| OURO-0: second-generation witnesses downstream | second generation | B − D = 0 on every distribution | not supported |
| PROP-1B: new witnesses downstream | second generation | +2 of 132, ceiling +6 | mixed |
| MS1A: task-conditional choice of search mode | orders | −0.4 against the best fixed schedule | mixed |
| SEL-0: utility order over witnesses | orders | no better than random order | diagnostic |
| RS2B: learned predictor of a macro's value | selects what to keep | +16 to +44 over shuffled labels (dev) | supported (dev) |
| IE-1: selected screening policy; derived prior | orders | 45 against random policy 44; prior harms transfer | not supported |
| IE-2: selected relations; own adoptions as views | orders | 14 against 13; 17 against 19 for unmet codings | not supported |

Two regularities, and one correction to "random or unrelated knowledge performs approximately as well":
1. **Acquired knowledge that adds reach has passed confirmation twice** (CA2, PROP-1A), against a sham in the witness
   case. Acquired knowledge that only orders or selects has been matched by its control every time but one (RS2B,
   development only).
2. **No second-generation effect has been shown anywhere.** Knowledge acquired with the help of earlier knowledge
   has never added downstream value over a matched control: DL1, OURO-0, PROP-1B, IE-1's lineage, IE-2's views.

So the record supports Astra's hypothesis about the form of feedback, and it also says the direction is not new
here: `knowledge.library-learning` (macros compressed from solutions, Stitch-like) is an adopted capability. The open
part is the second regularity.

### 15.2 Three reasons the second link fails, each checkable before a run
- **No downstream need.** If later problems do not require what the second generation found, it cannot help.
  OURO-DEV2's oracle headroom was 5.6 %; PROP-1B's ceiling was +6 of 132.
- **The control has the same information as the history.** IE-2's unrelated views were true codings from the same
  generator (7 of 7 correct). A history can only matter if the world has structure that could have been otherwise,
  and the control comes from a world where it was otherwise.
- **Branching cost.** Every added step widens every level (H28, HD1, SEL-0: −13 valid from second-generation
  witnesses on an irrelevant distribution).

**Headroom check on IE-2's own environments** (`examples/ie3_factor.py`, `results/ie3-reach-2026-12-04/factor.json`;
recorded data, string matching). Is one of the organism's 7 adoptions, or its inverse, a contiguous part (2 steps or
more) of a later true encoding?
| library | exact parameters: truths shortened (of 24) | shape only, parameters free |
|---|---|---|
| own adoptions | 3 | 5 |
| unmet codings (IE-2's unrelated control) | 0 | 10 |
| random candidates | 1 | 4 |
None of the four human-authored encodings (bits, runs, perm, grid) is shortened by any library. In this generator
codings are independent draws, so the organism's history contains nothing about later environments that a sibling
sample does not. An abstraction experiment on these environments would repeat IE-2's result. That is a property of
the test world, found before spending a run on it.

### 15.3 Prior work (each checked against its arXiv abstract)
- **DreamCoder** (Ellis, Wong, Nye, Sablé-Meyer, Cary, Morales, Hewitt, Solar-Lezama, Tenenbaum; arXiv:2006.08381):
  wake-sleep loop that grows a library of symbolic abstractions together with a neural search guide; concepts are
  built from earlier ones. The repository's DC experiment is a neural-free reduction of it.
- **Stitch**, "Top-Down Synthesis for Library Learning" (Bowers, Olausson, Wong, Grand, Tenenbaum, Ellis,
  Solar-Lezama; arXiv:2211.16605): corpus-guided top-down search for abstractions, far cheaper than DreamCoder's
  compression. `knowledge.compress` is Stitch-like.
- **babble** (Cao, Kunkel, Nandi, Willsey, Tatlock, Polikarpova; arXiv:2212.04596): library learning modulo an
  equational theory, with e-graphs and anti-unification, so that syntactically different but equivalent programs
  share abstractions. Relevant here: the constructor already merges candidates that are equal on all values.
- **egg** (Willsey, Nandi, Wang, Flatt, Tatlock, Panchekha; arXiv:2004.03082): fast equality saturation.
- **LILO** (Grand, Wong, Bowers, Olausson, Liu, Tenenbaum, Andreas; arXiv:2310.19791): LLM synthesis plus Stitch
  compression plus documentation of the abstractions. Outside this organism's rules (no external LLM in the runtime).
- **"Library Learning Doesn't: The Curious Case of the Single-Use 'Library'"** (Berlot-Attwell, Rudzicz, Si;
  arXiv:2410.20274): in two LLM library-learning systems for mathematics (LEGO-Prover, TroVE) learned functions are
  almost never reused, and ablations attribute the reported gains to self-correction and self-consistency. It is
  the same pattern as ours, found independently: the system improves, and the acquired library is not why.
- **PowerPlay** (Schmidhuber; arXiv:1112.5309): search for the simplest still-unsolvable task and keep a solver
  change only if all earlier tasks stay solved. Relevant to the curriculum question in 15.6.

### 15.4 The mechanism, and how it differs from the earlier pathways
**Proposal: an adopted representation becomes a constructor step.** The representation constructor
(`examples/eh2a1_build.py`) composes nine fixed primitives breadth-first under a budget of 5,000 attempts, which ends
inside depth 4. Depth 5 and beyond do not exist for the organism. A macro move applies a whole adopted composition,
or its inverse, as one step. Candidates remain flat compositions of the nine trusted primitives, so validation,
probing, the adoption rule and scoring are untouched, and a macro can be discarded without losing anything else.
| earlier pathway | what it changed | difference |
|---|---|---|
| witness archive (PROP, OUROBOROS) | inverse semantics per operator, for backward search in the task language | a witness answers "which inputs give this output" for one operator; a macro is a composed coding that enters the generator of representations. Different object, different layer. |
| `knowledge.library-learning` (CA2, DC) | macros in the task language, compressed from solved programs | **same idea, one layer down.** This is library learning applied to the representation layer, where EH2-0 measured the largest headroom (82 against 9 of 88). It is not a new principle. |
| IE-2 views | scored candidates of the same pool through an adopted coding | a view can only reorder the 3,000 candidates that exist; a macro changes which candidates exist. |
| EH1-0 family macros | the same knowledge as free operators inside the task search | there the macro lost to the representation used once at the leaves (80 against 114). Here macros build the representation and are not offered to the task search. |

What would be new is not the mechanism but the test: a second generation built with the first, against controls
that do not share the world's structure.

### 15.5 The interrupted first REACH-0 run, and what it showed about its own design
The first version of `examples/ie3_reach.py` ran library arms at one cap (5,000 step applications) and the no-library
arm also at 4 and 16 times that. The session crashed about 90 seconds into the job phase. No experiment process
survived and no summary was written. `results/ie3-reach-2026-12-04/rows.partial.jsonl` holds the 22 rows that had
finished, all from the no-library arm at cap 80,000, worlds 0 to 2. They are kept as they are.

Those rows are the fastest finishers, so they say nothing about rates. They do show a design fault:
- **Generation 2 was inside the base cap without any library.** All 17 recorded generation-2 environments were
  reached at a cost of 83 to 4,906 steps. Construction is deterministic, so the same environments are reached at
  cap 5,000. A library arm at that cap could not reach more of them; it could only reach them sooner.
- **Five of the eight generation-3 environments of world 0 were reached in 4 moves** (cost 2,391 to 4,020). A
  composition of three themes often collapses to a shorter equal encoding.
- So "which encodings become reachable" rested on a subset of generation 3, and on one arbitrary cap.

Nothing from a library arm was seen. Worlds 0 to 5 are not used again.

### 15.6 What the test has to be (review of the record before the redesign, 2026-12-04)
- **Two claims had been merged.** *Cumulative:* what was acquired at stage n makes stage n+1 reachable at equal
  total compute. *Individual:* the organism's own history beats another history. Only the first is the aim. IE-2's
  reading 2 required views of the organism's adoptions to beat views of sibling true codings, which is the second
  claim against a near-oracle (7 of 7 correct against 2 of 7).
- **In an exchangeable world the individual claim cannot hold.** `ie_envs.make` draws every hidden coding
  independently from one pool. The organism's history then carries nothing about later environments that a sibling
  sample lacks (15.2: own adoptions shorten 3 of 24 later encodings). A control from the same generator ties by
  construction.
- **Section 15.1's regularity is confounded with the world.** The acquisitions that passed (CA2, PROP-1A) were tested
  where the world reuses structure. Those that failed were mostly tested on independent draws. Knowledge that adds
  reach also failed where nothing reused it (H28, HD1, LE). The record does not separate "reach against ordering"
  from "reused against not reused".
- **Controls that follow from this:** no accumulation at equal total compute (acquisition work charged); a library
  from a different world; a random library of matched number and length; the hand-written encodings; and, new here,
  environments from the same pool and depth whose parts the lineage never met, with a half-met group between, so the
  effect can be read as a dose.
- **Power.** IE-0, IE-1 and IE-2 each ran on one seed, and IE-2's readings turned on 1 to 3 environments of 24.
  REACH-0 counts instead of timing, so it can use several worlds and report per-world agreement.
- **The curriculum question stays open.** Here the generations arrive in order, which is an external curriculum.
  A lineage that has to choose its own next environment is a further step (PowerPlay). M4 found self-generated
  practice no better than practising the external tasks.
- **Limits of the library itself, not addressed by REACH-0** (recorded for later; nothing started):
  `knowledge.compress` keeps exact repeated subtrees, unary and list to list, without parameters; every acquired prior
  is unconditional (`fit_grammar` tiers, IE-1's construction prior), so nothing says when an entry applies; the
  element-function pool of the higher-order operators is fixed at 3 operators. Candidates: abstractions with
  parameters by anti-unification over solutions, learned element functions, and library access indexed by the
  organism's own signatures. A natural, externally authored test bed is BIG-bench list_functions (43 of 250 solved;
  per-element and conditional functions 0 of 86).

### 15.7 REACH-0, recalibrated: design and readings (fixed before the run; development only)
**Question.** At a fixed budget per environment, how far does a lineage climb when what it reaches becomes moves of
its constructor, and is the effect tied to what it met?

**What changed from the first version** (`examples/ie3_reach.py`, `tests/test_ie3.py`, 9 tests):
1. **No single cap.** Every (environment, library) pair is constructed once up to 16,000 steps and its cost recorded.
   "Reached at budget b" is cost ≤ b, exact because a smaller cap only stops the same construction earlier (tested).
   Budgets: 250, 500, 1,000, 2,000, 4,000, 8,000, 16,000. The ladder was chosen knowing the 22 no-library rows of
   15.5 (generation 1 costs under 100, generation 2 costs 83 to 4,906).
2. **A strict developmental simulation for every budget b.** Stage 1: no library, generation 1; what is reached
   within b is adopted. Stage 2: its moves, generation 2 within b; reached is adopted. Stage 3: both sets of moves,
   generation 3 within b. A lineage that reaches nothing at b has nothing to build with at b.
3. **Matched probes the lineage never met**, from the same pool, depths and validity checks, never adopted:
   `mix2` (one theme, one unmet piece), `off2` and `off3` (two and three unmet pieces). A separate seeded stream
   draws them, so a world's themes do not depend on them.
4. **The no-library arm runs to 64,000** on generations 2 and 3, to state a library's effect as the budget multiple
   plain construction needs.
5. **Fresh worlds:** indices from 10, 8 worlds. Calibration and smoke tests used worlds 100 and 101 only.

**Arms** (libraries are moves: each entry and its inverse).
| arm | stage 2 | stage 3 |
|---|---|---|
| NONE | none | none |
| G | what this lineage adopted at generation 1 | generations 1 and 2 |
| G1 | | generation 1 only |
| UNREL | the next world's lineage, same budget, same procedure | same |
| RAND | random executable compositions of this world's data, matched in number and length | same |
| HAND | the four human-authored encodings (bits, runs, perm, grid) | same |

**Statistic.** *Ladder reach* of an arm on a group: the fraction of (environment, budget) cells reached, over the
seven budgets. It needs no reference budget. It is reported for all worlds together and per world.

**Readings, fixed now:**
1. **Size (a positive control by construction; no claim).** G against NONE on generations 2 and 3, per budget; the
   median budget multiple (no-library cost over library cost, censored at 64,000).
2. **Specificity.** Supported if G exceeds the best of UNREL, RAND and HAND by at least 0.15 ladder reach on
   generation 2 and on generation 3, in at least 6 of 8 worlds each. Otherwise: any library of this shape does it.
3. **Dose.** Supported if G − NONE falls in the order generation 2, `mix2`, `off2`, and is at most 0.05 on `off2`.
4. **Price where nothing is reused.** G − NONE on `off2` and `off3`; UNREL − NONE and RAND − NONE on generations 2
   and 3. Negative values are the branching cost. Reported without a threshold; where NONE is at 0 there is a floor
   and no price can show.
5. **Second level.** G − G1 on generation 3. At least +0.15 and positive in at least 6 of 8 worlds: second-generation
   moves add reach beyond first-generation moves at the same budget. At most −0.05: their branching cost outweighs
   them. Between: not shown.
6. **Equal total compute.** For each budget b, generation 3 reached by G at b against NONE at b plus the lineage's
   acquisition work spread over the generation-3 targets (unreached environments charged b). Supported if G is not
   below at any budget and above at half of them or more. NONE at 4b is reported beside it.

**What no outcome of this run shows.**
- That such worlds exist outside this generator: later codings are compositions of earlier ones because we wrote
  them so, from the same nine primitives the constructor uses.
- That the organism would adopt what it reaches: construction counts as adoption here (IE-2: 15 of 19 found).
- Anything about a downstream task, about OUROBOROS, or about an organism choosing its own curriculum.
- One author for worlds, constructor and readings.

**Smoke test** (`results/ie3-reach-smoke-2026-12-04/`; calibration worlds 100 and 101, budgets 250, 500 and 1,000,
no-library arm to 2,000; not evidence, the thresholds above were written after seeing it): ladder reach on
generation 2 NONE 0.27, G 1.00, UNREL 0.33, RAND 0.42; on generation 3 NONE 0.07, G 0.67, G1 0.12. It ran 322
pairs in about 2 minutes on 10 workers.

**Amendment after a failed launch (2026-12-04; before any library-arm result of the run existed).**
The first launch of this design (commit 9980efb, `results/ie3-reach0-2026-12-04/`, 16 workers) died with a
`MemoryError` after about 47 minutes, still in stage 1. It left 30 no-library rows (23 generation-2 environments
reached at 2,645 to 4,299 steps; 7 generation-3 environments not reached at 64,000) and no summary. The directory and
its log are kept. Two causes, both measured on calibration world 100:
- **Unbounded values.** The `nz^-1` step zero-fills a list up to its largest index, and nothing limits that index.
  At 12,000 steps candidate lists already reach 4,786 items; `eh2a1_build` never shows this because it stops at
  5,000 steps. **Change:** an attempt whose values exceed 400 items (the bound `group` already has) or 10^6 in
  magnitude (the environments' own bound) is charged and dropped, in every arm alike, and `nz^-1` beyond 400 is
  refused before it is built. On the calibration job this drops 83 of 64,000 attempts.
- **Memory per worker.** The frontier kept every node's values: about 1 GB per 64,000-step construction, on a
  15.7 GB machine with 16 workers. **Change:** the frontier keeps specs and recomputes a node's values when it is
  expanded. Same job before and after: identical counts (64,000 used, 45,167 distinct, 83 oversize), 91 s, peak
  working set 47 MB.

The value bound changes which candidates exist, so the 30 rows are not reused: the run restarts in
`results/ie3-reach0b-2026-12-04/` on the same worlds (indices from 10). Those rows are no-library rows only, so no
library-arm outcome was seen before this change. The design, arms, statistic and readings above are unchanged.
`tests/test_ie3.py` has 10 tests (one new: oversize values are charged and dropped before they are built).

### 15.8 REACH-0 results (2026-12-04; `results/ie3-reach0b-2026-12-04/`; development; design 9980efb, amendment b7509fe)
8 worlds (indices 10 to 17), 16 workers, about 28 minutes, 1,007 (environment, library) pairs, 9.8 M step
applications, 0.28 % of attempts dropped by the value bound. No code changed between the amendment commit and the
run (the stamp says `dirty` because of untracked results and working-copy site files). Everything below is a count
read from `summary.json`, `plan.json`, `rows.json` and `worlds.json`.

**Short version.** In worlds built so that later codings are compositions of earlier ones, moves made from what the
lineage reached turn generation 3 from unreachable into cheap, and the effect is tied to what it met: other
libraries of the same shape do not do it, and on targets whose parts it never met the same library costs reach. All
four readings with a threshold pass. This is a positive control by construction and a measurement of sizes. It is
not evidence that such worlds exist outside this generator, and no OUROBOROS claim follows.

**Environments reached, by budget** (step applications per environment):
| group (environments) | arm | 250 | 500 | 1,000 | 2,000 | 4,000 | 8,000 | 16,000 | ladder reach |
|---|---|---|---|---|---|---|---|---|---|
| generation 2 (39) | NONE | 1 | 1 | 1 | 3 | 31 | 39 | 39 | 0.42 |
| | **G** | 39 | 39 | 39 | 39 | 39 | 39 | 39 | **1.00** |
| | UNREL | 5 | 5 | 7 | 17 | 17 | 35 | 39 | 0.46 |
| | RAND | 1 | 1 | 4 | 13 | 15 | 34 | 39 | 0.39 |
| | HAND | 1 | 1 | 1 | 1 | 3 | 30 | 39 | 0.28 |
| generation 3 (46) | NONE | 0 | 0 | 0 | 0 | 5 | 5 | 5 | 0.05 |
| | **G** | 1 | 45 | 46 | 46 | 46 | 46 | 46 | **0.86** |
| | G1 | 0 | 0 | 1 | 46 | 46 | 46 | 46 | 0.57 |
| | UNREL | 0 | 2 | 2 | 2 | 3 | 5 | 8 | 0.07 |
| | RAND | 0 | 0 | 0 | 0 | 0 | 0 | 5 | 0.02 |
| | HAND | 0 | 0 | 0 | 0 | 0 | 5 | 5 | 0.03 |
| `mix2`, half met (32) | NONE | 1 | 1 | 1 | 9 | 30 | 32 | 32 | 0.47 |
| | G | 2 | 4 | 17 | 32 | 32 | 32 | 32 | 0.67 |
| `off2`, none met (32) | NONE | 0 | 0 | 0 | 6 | 27 | 32 | 32 | 0.43 |
| | G | 0 | 0 | 0 | 3 | 8 | 30 | 32 | 0.33 |
| `off3`, none met (32) | NONE | 0 | 0 | 0 | 0 | 1 | 1 | 1 | 0.01 |
| | G | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0.00 |

Generation 1: 24 of 24 reached at every budget, so the lineage's library is the same at every budget (6 moves for
stage 2, 14 to 18 for stage 3; HAND has 8).

**The readings, as fixed:**
1. **Size (no claim).**
   - Generation 2: no-library median cost 3,083 steps against 174 with the library; median budget multiple 17
     (quartiles 16 and 22), none censored.
   - Generation 3: the library reaches 45 of 46 at 500 steps (median cost 316, always 2 moves). Without it, 8 of 46
     are reached at 64,000. Five of those are codings that collapse to 4 moves (worlds 15 and 16, cost about 3,000);
     three are true 6-move constructions at 54,000 to 64,000. The multiple is at least about 200 (38 of 46 censored).
   - The first version's cap of 5,000 sat where NONE already reaches 31 to 39 of 39 generation-2 environments.
2. **Specificity: supported.** G minus the best of UNREL, RAND and HAND is at least 0.21 ladder reach on generation 2
   and at least 0.32 on generation 3 in every world (8 of 8 each; the rule was 0.15 in 6 of 8).
3. **Dose: supported.** G − NONE is +0.58 where both parts were met, +0.20 where one was, and −0.11 where none was.
4. **Price where nothing is reused.**
   - `off2`: G − NONE is −0.11 ladder reach, zero or negative in every world. At 4,000 steps the library leaves 8 of
     32 reached against 27 without it. Median cost 5,557 against 3,130: about 1.8 times dearer.
   - `off3`: a floor (NONE 1 of 32), so no price can show.
   - Other libraries on generation 2: RAND − NONE −0.03, HAND − NONE −0.14, UNREL − NONE +0.04 (see below). At 4,000
     steps NONE reaches 31, UNREL 17, RAND 15, HAND 3.
5. **Second level: supported.** G − G1 on generation 3 is +0.28 (+0.25 to +0.32 in every world; the rule was +0.15 in
   6 of 8). First-generation moves alone need 2,000 steps (3 moves); with second-generation moves 500 suffice
   (2 moves), although the library grows from 6 to 14-18 moves.
6. **Equal total compute: supported.** The lineage's acquisition work is 1,084 steps per world on average. NONE with
   that work added reaches 0, 0, 0, 0, 5, 5, 5 of 46 across the budgets, against 1, 45, 46, 46, 46, 46, 46 for G.
   NONE at four times the budget: 0, 0, 5, 5, 5, 5, 8.

**What else the rows show:**
- **The unrelated control was not clean, and that turned into a second dose.** Three neighbouring pairs of worlds
  share themes (11-12 one, 12-13 two, 13-14 one), because the pool of depth-2 themes is small (23 to 34) and five of
  the eight worlds drew the same latent family. UNREL − NONE on generation 2 is positive in exactly those three
  worlds (+0.31, +0.39, +0.11) and negative in the five without a shared theme (−0.04 to −0.14). This favours the
  control, so reading 2 stands; it also says again that reach follows shared parts, in an arm that was not designed
  to show it.
- **An irrelevant library is not neutral.** HAND, eight moves from the human-authored encodings, is the worst arm on
  generation 2 until 8,000 steps: pure branching cost, as in H28, HD1 and SEL-0.
- **The gain and the price are of different sizes.** Where parts were met the library saves a factor of 17 to more
  than 200; where none were met it costs a factor of about 1.8.

**Limits, beyond those stated before the run:**
- Worlds, constructor, readings and thresholds have one author, and the thresholds were written after a smoke test
  on two calibration worlds.
- The lineage never stalled: generation 1 and, with the library, generation 2 were reached at the smallest budget in
  every world, so the per-budget developmental simulation never differed from a fixed library. Whether a lineage
  that stalls recovers is untested.
- Construction counts as adoption. Probing adopted 15 of 19 found encodings in IE-2.
- The value bound (400 items, 10^6) was added after the first launch failed; it applies to every arm.
- Macro moves are exact stored compositions with fixed parameters. `factor.json` (15.2) suggests parameterised shapes
  would match more often; that is untested here.
- Eight worlds from one generator; five share a latent family.

**What it changes for the programme** (a reading, not a result):
- The mechanism in 15.4 does what it should when the world reuses what was met, including at a second level, and
  its cost when the world does not is measured. The open problems are therefore outside the mechanism: a source of
  environments with reuse that we did not write, and a way to tell before paying whether an entry applies.
- Next candidates, none started: (a) the same lineage on environments authored independently (Codex, sealed), with
  the constructor and these readings frozen first; (b) access conditioned on the organism's own signatures, tested on
  the `off2` price; (c) parameterised macros; (d) a lineage that chooses its own next environment.

### 15.9 REACH-0 audit (2026-12-04; `examples/ie3_audit.py`, `results/ie3-audit-2026-12-04/`; after Astra's review)
Astra asked three things before any REACH-1: are the budget multiples what the reach curves say, is a macro step
comparable to a primitive step, and what does the price depend on. The recount reads the recorded rows of 15.8 and
executes nothing. Timing and library size were measured on calibration worlds 100 to 103 (never in a run), 12
workers, CPU seconds per process under shared load: compare arms inside this audit only.

**1. Recount.** Every reach count of `summary.json` recomputes from the per-pair costs: 0 mismatches of 189.
| | environments | median multiple | range | censored at 64,000 | at least 10 times | at least 100 times |
|---|---|---|---|---|---|---|
| generation 2 | 39 | 17.1 | 0.9 to 29.3 | 0 | 92 % | 0 |
| generation 3 | 46 | 201.9 (a lower bound) | 4.9 to 258 | 38 | 93 % | 89 % |
- Among the 8 generation-3 environments that plain construction does reach, the median multiple is 13: those are
  mostly the codings that collapse to 4 moves.
- Stated as budgets: plain construction needs 4,694 steps to reach all 39 generation-2 environments, the library 250
  or fewer (18.8 times). From 8,000 steps on, both reach all of generation 2: the library's advantage there is cost,
  not reach. For generation 3 at 500 steps, no recorded budget matches the library (more than 128 times).

**2. A step application is not more computation under the library; it is less.** The budget unit charges a macro of
n steps as n. Measured CPU per step application (cap 16,000):
| group | no library | lineage library | first-generation moves only |
|---|---|---|---|
| generation 2 | 2.08 ms | 1.23 ms | |
| generation 3 | 2.85 ms | 0.84 ms | 1.75 ms |
- Paired on the same environments: median multiple 11.1 in steps and 20.8 in CPU at generation 2 (20 pairs, none
  censored); 41.9 in steps and 127 in CPU at generation 3 (24 pairs, 13 not reached without a library at 16,000).
- Reason: this implementation re-encodes the independent draws through the whole candidate at every attempt, so deep
  candidates cost more per step, and plain construction works deeper. An incremental implementation would narrow
  the CPU gap. **The step multiple is the conservative figure;** no CPU speedup is claimed beyond this audit.
- Median CPU to reach a generation-3 encoding: 0.28 s with the library, 6.6 s without where it is reached at all.
- Memory: 47 MB peak working set for a 64,000-step construction (15.7 amendment). Acquisition: 1,084 steps per
  world (15.8). Wall-clock time and maintenance of a long-lived library are not measured.

**3. Library size.**
- **The gain dilutes steadily.** Generation 2 under the lineage's 6 moves padded with random moves (20 environments,
  all still reached): median cost 176 steps with 6 moves, 236 with 12 (1.29 times), 280 with 18 (1.63), 386 with 26
  (2.17), 553 with 44 (2.91). About 10 more steps per added move for a two-move construction. Plain construction
  costs about 1,800 there, so at this rate the advantage is gone near 200 moves, and sooner for deeper targets.
- **The price is not cleanly measured.** Never-met targets under random libraries (16 environments, cap 32,000):
  median cost ratio 2.12 with 6 moves and 2.44 with 10, then 1.32 with 22, and with 40 moves 11 are reached at
  about the plain cost while 5 are not reached at all. Large random libraries drawn from the same small grammar start
  to contain parts of the targets, the same contamination as the unrelated control in 15.8. A clean price curve
  needs libraries guaranteed disjoint from the targets' parts. The lineage's own 6 moves cost 1.74 times here.
- **Consequence.** A library that only grows cannot stay useful: access has to become selective well before a
  hundred moves. That is a requirement for anything long-lived (EDEN), not an optimisation.

## 16. REACH-1: design (2026-12-04; fixed before any implementation or run; development only)
Astra's question after REACH-0: can the organism find reusable structure in environments not arranged for it, adopt
it from evidence it can access, and become more capable for it? Her nine requirements are kept as the checklist.
The design below orders them so that each step adds one thing.

**The idea: take the ladder away.** In REACH-0 the generations arrived in order, so the stepping stones were handed
over. Here the organism gets only hard targets and has to make its own stepping stones. Reuse then comes from the
structure of the problems in front of it, not from a curriculum.

**What the organism may change, one rung at a time** (the kernel stays fixed: bounded execution, trusted primitive
code, an evaluator it cannot edit):
| rung | what becomes the organism's | status |
|---|---|---|
| contents | which programs and representations it holds | CA2, PROP-1A (confirmed) |
| moves | what it builds with: reached representations as constructor moves | REACH-0 (supported, constructed worlds) |
| shapes | moves with parameters refitted where they are used | REACH-1A |
| stones | which intermediate results it keeps, with no curriculum | REACH-1B |
| criteria | the rule by which stones are kept | after 1B, only if one criterion beats random |
| constructor | the move set and composition rules themselves | open (H18 to H24 of the open-endedness audit) |

### 16.1 REACH-1A: parameterised moves on environments nobody planted
- **Mechanism.** A shape move is a sequence of (primitive, direction). At application each step refits its parameters
  from the values in front of it, with the primitive's own option rule, as base steps already do. Cost: every
  primitive step applied, over all option combinations tried. Candidates stay flat compositions of trusted primitives.
- **Environments (existing, development data, not built for reuse):** IE-2's 24 independently drawn environments with
  a constructible truth, and the four human-authored ones (bits, runs, perm, grid).
- **Predictions on record, from recorded data** (`factor.json`, 15.2): exact moves from the organism's adoptions
  shorten 3 of 24 later true encodings; shapes shorten 5; shapes of unmet codings shorten 10. The grid encoding is
  the inverse of the bits encoding with another length, followed by one step, so a lineage holding bits as a shape
  should construct grid in two moves. Every arm failed grid in IE-0, IE-1 and IE-2.
- **Arms:** no library; exact moves; shape moves; shape moves from random candidates of matched number and length;
  shape moves from the human-authored encodings. Budget ladder as in REACH-0, costs recorded once.
- **Endpoints:** reach of the true encoding (deterministic); then, for chains that are reached, adoption by the
  existing probe rule and unseen tasks solved with IE-2's harness (timed, repeated probes).
- **Readings:** shapes add reach over exact moves in at least 3 more of the 24 environments at 4,000 steps, with no
  more than 2 lost; the random-shape arm stays within 1 of no library; bits to grid is reported as one chain.
  If shapes do not add reach here, natural reuse at the level of shapes is weak in this generator and the next step
  is authoring, not mechanism.

### 16.2 REACH-1B: the self-built ladder
- **Setting.** Fresh worlds from the REACH-0 generator. The organism never sees generation 1 or 2. It gets a batch of
  hard targets and a total budget per environment, all rounds charged.
- **Batches:** (a) the generation-3 environments of one world, which share three themes nobody shows it; (b) eight
  generation-3 environments from eight different worlds, which share nothing by design; (c) later, independently
  authored batches.
- **Loop (three rounds, equal shares of the budget).** Construct from every environment's raw values with the
  current library. Keep the top stones by a criterion computed from the organism's own data. Their moves join the
  library. Restart.
- **Criteria (arms):**
  - DL, compression progress: a stone is kept for how much shorter it makes the data, summed over the environments
    of the batch where it applies. Description length is fixed here: each integer costs 2 bits plus the bit length
    of its magnitude.
  - AP, adjacent possible: a stone is kept for how many distinct new encodings lie one move beyond it (the criterion
    of E1, applied to stones).
  - RANDOM: the same number of stones of the same depths, drawn from what was constructed.
  - NONE: no stones, the whole budget in one construction.
  - Ceilings, not competitors: the true theme inverses as stones, and REACH-0's handed-over ladder.
- **Endpoints, all deterministic:** the true encoding constructed within the total budget; **self-recognition**, the
  share of environments where the organism's own final choice (the shortest description among what it constructed)
  is the true encoding, so that reaching no longer counts as adopting; the number of distinct encodings constructed
  (breadth); the same on batch (b), where a wrong stone can only cost.
- **Readings.**
  1. The ladder can be self-built if DL or AP exceeds NONE by at least 0.15 ladder reach on batch (a) in 6 of 8 worlds.
  2. Stones are not arbitrary if the better criterion exceeds RANDOM by at least 0.15 in 6 of 8 worlds.
  3. Convergent against divergent: DL and AP compared on reach and on breadth; reported, no threshold.
  4. Stall and price: on batch (b), each criterion minus NONE; a negative value is the cost of building a ladder
     where there is nothing to climb.
  5. Fraction of the ceilings reached; reported.
- **Expectations, stated to be checked:** DL should work where the hidden codings inflate values and fail where they
  only re-base them; RANDOM should be at or below NONE; AP should construct more distinct encodings and reach fewer
  targets. M4's self-generated sub-goals failed (views of the output were as hard as the output), so a null here is
  a live outcome.

### 16.3 After 1A and 1B
- **Downstream:** for every chain that succeeds, unseen tasks solved by Genesis in the adopted representation
  against raw, retention on earlier environments, acquisition and deployment charged.
- **Selective access:** applicability from what a move already carries (type, domain predicate, shape), tested on the
  dilution curve of 15.9 with libraries of 50 to 200 moves; a protected share of plain construction in every arm.
- **Independent worlds:** Codex-authored, sealed, with the constructor, criteria and readings frozen first. The
  frequency of natural reuse there is itself a result.
- **Baseline to add:** a generic compression library (`knowledge.compress` on constructed candidates) as the
  library-learning control Astra asked for.
- Not touched: EH2 seeds 2 and 3, OURO-ACQ material, any sealed file.

### 16.4 Amendments after Astra's review of the design (2026-12-04; before any REACH-1 code or run)
Astra approved 1A and 1B and asked for six refinements (`research/chatgpt_outbox.md`). The predictions and readings
of 16.1 and 16.2 are not changed; these are additions.
1. **Reference recovery and functional utility are separate endpoints.** A representation that differs from the
   reference and works is an invention, not a miss.
   - *Reference recovery:* the candidate equals the reference encoding on every value (diagnostic; the reference is
     never available to the organism).
   - *Functional utility:* tasks solved through the candidate minus tasks solved raw, by the existing probe and
     adoption rule, measured for whatever an arm adopts, whether or not it is the reference.
   - 1A reports both for every arm. 1B's "self-recognition" is reported as reference recovery and is not a success
     criterion on its own.
2. **Parameter fitting uses accessible evidence only.** A shape step refits from the values in front of it with the
   primitive's own option rule; no reference encoding, latent or label enters. Every option tried is charged.
3. **A fourth stone criterion in 1B: developmental value (DV).** A stone is kept for what it lets the organism
   construct next, estimated on its own data: add the stone as a move, run a short construction on the batch (a fixed
   share of the round's budget, charged), and count the encodings that become constructible and were not without it.
   No hidden target is consulted. Known risk, from this repository: direct counterfactual valuation cost more than it
   returned in RS2 and per-entry credit was noise in CF-R; here the count is deterministic, so the open question is
   cost, and DV is applied to a shortlist only.
4. **Selective access is tested alongside 1B, not after it.** Arms on libraries of 6 to 200 moves, with padding that
   is disjoint from the targets' parts (15.9 showed why) and with mixed-relevance libraries:
   - ALL: every move offered at every node (the control).
   - TYPE (engineered): a move is offered only where its first step's type and domain hold; the check is charged.
   - TIERS (engineered): moves used on a kept path stay active; the rest are dormant and revisited through a small
     protected share. Nothing is deleted.
   - ENVELOPE (acquired): for each move the organism records cheap features of the values where it produced a new
     encoding (type, length range, value range), and offers the move only inside that envelope, plus the protected
     share. This is the first applicability condition the organism derives from its own experience.
   - Reported: construction cost and retrieval overhead by library size; reach on never-met targets.
5. **Causality and horizon.** Add stones from an unrelated batch as a control, the generic compression library as a
   baseline, ablation of each round's stones, and a fourth and fifth round where a third succeeds.
6. **Downstream is not postponed.** As soon as one chain succeeds in 1A or 1B, its adopted representation is tested
   on unseen tasks under matched resources (IE-2's harness), then on independently authored tasks.
7. **The rungs are milestones, not limits.** Each is opened when the previous one shows acquisition that beats its
   controls; none restricts what the organism may later modify inside the trusted evaluation boundary.

Order of work: 1A reach, then 1A adoption and unseen tasks for what is reached, then 1B with criteria DL, AP, DV and
RANDOM, then selective access on the 1B libraries.

### 16.5 REACH-1A reach results (2026-12-04; `results/ie3-reach1a-2026-12-04/`; development; runner 23c36a7)
`examples/ie3_shapes.py`, 24 environments, 100 seeded raw draws each, every reference encoding checked constructible
from the primitives (24 of 24). Deterministic counts. Endpoint: reference recovery.

**Short version. Not supported, and the question was badly posed for these environments.** Plain construction
already reaches 23 of 24 reference encodings at 4,000 steps and all 24 at 8,000, so no library could add reach
there. Shape moves made reach worse. One predicted chain holds: bits to grid.

| arm | moves | 250 | 500 | 1,000 | 2,000 | 4,000 | 8,000 | 16,000 |
|---|---|---|---|---|---|---|---|---|
| NONE | 0 | 17 | 17 | 20 | 21 | 23 | 24 | 24 |
| EXACT (IE-2's adoptions) | 14 | 15 | 17 | 17 | 19 | 21 | 22 | 23 |
| SHAPE (the same, refitted) | 10 | 15 | 15 | 15 | 15 | 15 | 16 | 19 |
| SHAPE-UNMET | 11 | 15 | 16 | 16 | 16 | 18 | 18 | 21 |
| SHAPE-RAND | 14 | 3 | 3 | 5 | 10 | 16 | 16 | 16 |
| SHAPE-HAND | 8 | 17 | 18 | 18 | 20 | 21 | 23 | 24 |

**Readings of 16.1, at 4,000 steps:**
1. **Shapes over exact moves: not supported.** Gained 0, lost 6 (bits, grid, s21_1b, s21_1d, s21_3d, s21_7b). The rule
   was at least 3 gained and at most 2 lost.
2. **Random shapes within 1 of no library: does not hold.** 16 against 23. A random shape library is not neutral;
   it is the most expensive library tried.
3. **Bits to grid: holds.** With the bits encoding as the only shape, grid is constructed in 2 moves at 103 steps,
   against 4 moves and 544 steps without a library; as an exact move the bits encoding does nothing (700 steps,
   4 moves), because the length parameter differs. With the shapes of the other three human-authored encodings:
   125 steps, 2 moves.

**What the costs show:**
- **The move-count predictions were right; the cost was not counted.** Shapes shorten the construction in moves where
  `factor.json` said they would (s21_17a and s21_20a to 1 move, s21_1d to 2, s21_3d to 3) and in s21_5b. Only the
  one-move cases get cheaper (26 against 56, 23 against 36, 29 against 81). Elsewhere a shape library costs 2 to 75
  times more steps than none (s21_1b: 113 without, 463 with exact moves, 8,503 with shapes).
- **Why.** A shape tries every parameter option of every step, so a two-step shape with `divmod` costs up to 49
  constructions where an exact move costs one, at every node. Refitting by exhaustive options is the wrong way to
  fit parameters.
- **Natural reuse does occur.** Beyond bits to grid, the generated environment s21_1b is reached in one move (16
  steps against 113) with the human-authored shapes: its coding has the bits shape, by chance. Shapes of unmet
  codings make 5 environments cheaper.
- **Exact moves from IE-2's adoptions:** cheaper in 2 environments, reach lost in 2 at 4,000 steps (perm, s21_0d).

**Mistake to record.** The reading was fixed from `factor.json` (which encodings a library shortens) without first
measuring what plain construction reaches at the budget. That is the repository's own lesson about baseline
headroom (ID1). In IE-2's environments the reference is cheap to construct; IE-2's difficulty there was recognising
it among 3,000 candidates (truth in the probe slots in 12 to 19 of 24). Reach is the wrong endpoint for them.

**Consequences.**
- For the mechanism: parameters should be inferred from the data in front of a move (constraints, one fitted value),
  not enumerated; and a shape library needs selective access even at ten moves. This moves selective access ahead
  of everything else, as Astra's refinement 4 already argued.
- For 1B: unaffected in principle, because the REACH-0 worlds do have headroom (8 of 46 at 64,000 without a
  library), but stones must be few and exact, and the price of every added move is charged.
- The functional part of 1A still runs: whether a library changes what IE-2's organism adopts and solves is a
  different question from reach, and the expected answer after this is "no, or worse".

### 16.6 REACH-1A functional results (2026-12-04; `results/ie3-adopt1a-2026-12-04/`; development; runner 8d0e819)
`examples/ie3_adopt.py`: IE-2's organism, screening (its FIXED arm), probe and adoption rule and recorded tasks,
unchanged; only the constructor's library differs. Construction budget 5,000 step applications as in IE-2. 88 jobs
in one shuffled pool, 12 workers, 1,066 s wall, 11,701 CPU s. Probes and evaluations are timed: the reference
ceiling, evaluated three times, came out 124, 123 and 123, so differences of 1 or 2 tasks are noise.

| constructor | reference constructed (of 24) | in the 20 probe slots | adopted | adopted = reference | adopted, other | unseen solved (of 144) |
|---|---|---|---|---|---|---|
| RAW (no representation) | | | | | | 50 |
| NONE | 24 | 12 | 12 | 11 | 1 | 97 |
| EXACT (IE-2's adoptions as moves) | 22 | 11 | 14 | 10 | 4 | 98 |
| SHAPE (the same, refitted) | 16 | 13 | 13 | 11 | 2 | 91 |
| reference encoding (ceiling) | | | | | | 123-124 |

**Readings.**
- **Functional utility: no gain from a library.** EXACT against NONE: +1 task (one environment better, one worse).
  SHAPE against NONE: −6 (two better, two worse; one environment, s21_1b, loses all six tasks because its reference
  is no longer constructed inside 5,000 steps and `diff` is adopted instead).
- **Reference recovery falls with a library at this budget:** 24, 22, 16 constructed. Every library arm exhausts the
  5,000 steps (24 of 24 environments, against 4 of 24 without) and builds fewer distinct candidates (2,146 and 1,953
  on average against 3,016).
- **Where the missing tasks are.** Without a library the reference is constructed in all 24 environments, is among
  the 20 probed candidates in 12 and is adopted in 11. The gap to the ceiling, 97 against 124, is recognition and
  adoption. Construction is not the limit in these environments.
- **The bits-to-grid chain does not reach the tasks.** With the bits shape the grid reference is built in 2 moves, but
  the two tests rank it 82nd (50th with all three human-authored shapes), so it is never probed. Every arm adopts a
  partial encoding worth 1 of 6 tasks. The reference itself solves only 1 or 2 of the 6 grid tasks at 3 s.
- **Adoptions that are not the reference** (Astra's refinement 1), main arms: 7. Three have real utility: under
  EXACT, bits adopts a longer equivalent encoding and solves 6 of 6, as the reference does; s21_22a and s21_7b adopt
  other encodings worth 4 of 6 (RAW 2, reference 5). Three are the partial grid encoding (1 of 6). One is harmful:
  s21_1b under SHAPE.
- **A library can cause a bad adoption.** On bits, with the grid shape or all three human-authored shapes in the
  library, the reference drops out of the probe slots (rank 67 and 37) and a seven-step encoding is adopted that
  passed the margin on the acquisition tasks and solves 0 of 6 unseen tasks, where the reference solves 6. The
  adoption rule is fooled; the unseen tasks are what caught it.

**Verdict for REACH-1A, both parts.** Not supported. On environments that were not built for reuse, moves from
earlier adoptions add neither reach nor solved tasks, and refitted shapes cost both. The reason is specific and
measured: here the reference is cheap to build and hard to recognise, so a mechanism that builds further does not
help, and anything that widens the search makes recognition harder.

**What this says about the two regimes.**
| | REACH-0 worlds | IE-2's environments |
|---|---|---|
| reference constructed without a library | 8 of 46 at 64,000 steps | 24 of 24 at 8,000 steps |
| limiting step | construction | recognition |
| what a library of earlier results does | 45 of 46 at 500 steps | nothing, or harm |
A developing organism needs both: moves that extend what it can build, and a way to tell which of the things it
built is worth probing. REACH-0 measured the first where the second was not needed (construction counted as
adoption); IE-1 and IE-2 tried to acquire the second and did not. 1B has to face both at once, which is why its
endpoint is the organism's own choice, not reach.

**Next, in order (nothing started):** selective access and parameter inference before any larger library;
then 1B on the REACH-0 worlds, with the stone criteria also serving as the recognition signal; independent authoring
after that.

## 17. Construction and recognition together (2026-12-04; after Astra's review of REACH-1A; development only)
Astra's reading (`research/chatgpt_outbox.md`): selective access and parameter fitting are necessary engineering,
but REACH-1A exposes a second bottleneck, recognition, and the two should develop together. Her hypothesis: search
for a representation and an explanatory program jointly, y = D(P(E(x))), so that partial explanations constrain
construction and partial representations constrain explanation. She asks for a minimal example before any large
build, separate headroom for construction, recognition and downstream reasoning, and a decomposition of the gap.

### 17.1 Decomposition of the 27-task gap (recorded rows of 16.6, no-library arm; nothing run)
| what happened to the reference | environments | tasks lost against the ceiling | tasks the reference is worth over RAW |
|---|---|---|---|
| adopted | 11 | 0 | 46 |
| built, never probed | 11 | 25 | 25 |
| probed, not adopted | 1 | 1 | 1 |
| another encoding adopted (grid) | 1 | 1 | 2 |
- **The gap is probe exclusion.** 25 of 27 tasks are lost where the reference was built and never reached a probe
  slot. When it was probed it was adopted in 11 of 12 environments, so the adoption rule is not the loss here.
  (It does have a false-positive side: the bits adoption of 16.6.)
- **Two kinds of miss,** by the rank the two tests give the reference among about 3,000 candidates:
  near misses at ranks 9, 19, 37, 49, 53, 56, 147 and 216 (worth 15 tasks), and blind spots at 547, 760, 816 and 911
  (runs and three depth-4 environments, worth 11).
- **Downstream search is a separate limit:** 20 of 144 tasks stay unsolved with the reference itself, and in two
  never-probed environments the reference is worth nothing over RAW.

### 17.2 Headroom, kept separate
| | construction | recognition | downstream |
|---|---|---|---|
| IE-2's 24 environments | none (24 of 24 built by 8,000 steps) | 27 tasks, 25 of them probe exclusion | 20 of 144 unsolved with the reference |
| REACH-0 worlds | large (8 of 46 at 64,000 steps) | not measured: they have no tasks yet | not measured |
Before any experiment with a threshold on the REACH-0 worlds, tasks are installed on them and the two missing cells
are measured (development only).

### 17.3 Three observations that shape the design (Claude's additions)
1. **The probe already is the joint search.** A probe runs Genesis for P on (E(x), E(y)). The two tests are that
   search cut down to programs of one operator. So "joint" cannot mean a new search: it has to mean sharing and
   ordering the explanation work across candidates, or letting it prune construction.
2. **Deeper evidence is not free.** A probe is about 1.8 CPU s. One execution table of level-2 evidence costs on the
   order of thousands of table units per candidate, so a second stage on 220 candidates may cost as much as the 20
   probes it is meant to direct. It has to be compared with the trivial alternative: probe a few more candidates.
3. **Guidance needs a signal on the way, not only at the end.** Joint inference can prune construction only if a
   partial encoding already looks better than its siblings. That is a property of the evidence and the environments,
   and it can be measured on recorded material before anything is built.

### 17.4 RECOG-0: a diagnostic before joint synthesis (readings fixed before the full run)
`examples/ie3_recog.py`; IE-2's constructor and FIXED screening reproduced exactly; oracle-labelled; deterministic
work units; the 24 environments are development data that informed everything in this document. A two-environment
smoke test (s21_16a, runs) was seen before these readings were written: it showed the reference of runs at rank 760
under the two tests and 760 to 762 under the deeper evidence, and a shortlist of 220 costing 3.6 times the work of
the two tests.
- **Deeper evidence:** x1, every pair of level-1 programs across input and output (IE-2's ALLPAIRS); x2, level-2
  programs and level-1 programs on pair lists as explanations, q(E(x)) = E(y) and q(E(x)) = q(E(y)); x12, both.
- **Staged:** the top K = 60 or 220 by the two tests are re-ordered by the deeper evidence and fill channel A.
- **Readings.**
  1. *Near misses:* staged evidence is worth building if, at K = 220 with x12, the reference enters the 20 slots in
     at least 6 of the near-miss environments (rank under 220, not probed) and none of the probed ones is lost.
  2. *Cost:* reported in table units against the two tests, and against the references that probing the next
     candidates in the two-test order would reach at about the same work (an estimate; probes are timed).
  3. *Blind spots:* with the deeper evidence computed for every candidate, this kind of evidence can see a blind spot
     if the reference ranks in the top 20. Expectation: it does not, at least for pair-valued encodings.
  4. *Path signal:* guidance by this evidence is plausible if, for at least half of the references with two or more
     steps, every proper prefix that exists as a candidate is in the top fifth of the candidates of its own depth.
     Otherwise explanation evidence of this kind appears only at the complete encoding, and joint synthesis has to
     use another kind of partial evidence.

### 17.5 What follows, by outcome (nothing built)
- **If reading 1 holds:** a staged screen is the cheap fix for 15 of the 27 tasks; test it end to end with probes.
- **If reading 4 holds:** build the minimal joint search, best-first construction ordered by partial explanation,
  against the sequential pipeline at matched work, on IE-2's environments (recognition-limited) and on REACH-0 worlds
  with tasks (construction-limited).
- **If neither holds:** the evidence itself is the problem. Candidates, in order of cost: explanation fragments from
  what the organism already holds (acquired witnesses decomposing E(y) into sub-goals, solved programs of earlier
  environments as P), which is where acquired knowledge would enter recognition; then statistical evidence
  (conditional description length of E(y) given E(x)); then a learned recogniser.
- **Independently of the outcome:** a held-back validation split in the adoption rule (the bits case); parameter
  inference for shapes from constraints, with exhaustive options kept as the control; minimal selective access (type
  and domain first, an acquired envelope second) on the dilution curve with disjoint padding; then 1B, with every
  lineage failure attributed to one of four causes: could not construct, constructed but not recognised, recognised
  but not validated or deployed, earlier discoveries irrelevant.

### 17.6 RECOG-0 results (2026-12-04; `results/ie3-recog0-2026-12-04/`; runner 5abcf47; oracle-labelled, deterministic)
24 environments, IE-2's own constructor (about 3,000 candidates each), 17 level-1 programs for the two tests, 231
programs for the deeper evidence. With IE-2's exact constructor the reference is in the FIXED slots in 10
environments (12 in 16.6, whose constructor has the value bound), a near miss in 10 and a blind spot in 4.

**Reading 1, near misses: holds.**
| channel A ordered by | shortlist | reference in the 20 slots (of 24) | near misses recovered (of 10) | probed ones lost | work against the two tests |
|---|---|---|---|---|---|
| the two tests (FIXED) | | 10 | | | 1 |
| x1, all level-1 pairs | 60 | 11 | 3 | 2 | 0.87 |
| x1 | 220 | 12 | 4 | 2 | 3.09 |
| x2, level-2 explanations | 60 | 16 | 6 | 0 | 0.87 |
| x2 | 220 | 17 | 7 | 0 | 3.09 |
| **x12, both** | 60 | **17** | 7 | 0 | 0.87 |
| **x12** | 220 | **19** | 9 | 0 | 3.09 |
The rule was at least 6 of the near misses at K = 220 with none lost: 9 of 10, none lost. Only grid is not recovered.
For comparison, IE-2's arms reached 12 (FIXED), 13 (ALLPAIRS), 14 (REL), 17 (GEN), 19 (UNREL) with acquired
relation sets and views; an engineered second stage with level-2 programs as explanations reaches 17 and 19.

**Reading 2, cost.** The second stage on 60 candidates costs 0.87 times the work of the two tests on all 3,000;
on 220 it costs 3.09 times. By the timing of 12 (about 32 microseconds per unit; an estimate) that is about 11 s
and 39 s, or 6 and 22 probes. Spending the same on more probes in the two-test order would reach 11 and about 15
references, against 17 and 19. The staged screen is the better use of the work at both sizes.

**Reading 3, blind spots: mostly not at affordable cost.** With the deeper evidence computed for every candidate (35
times the work of the two tests), the four blind spots rank 0, 33, 48 and 762 (s21_0d, s21_1d, s21_2d, runs): one
of four in the top 20. The three depth-4 environments move from ranks 547 to 911 into the top 50, so this evidence
does see them, but only if every candidate is scored. Two environments are blind to all of it: runs (762) and grid,
which the deeper evidence ranks worse than the two tests do (915 against 56). Over all 24 environments the reference
is first in 9 and in the top 20 in 19.

**Reading 4, path signal: does not hold.** 36 proper prefixes of 21 references, all present as candidates. In the top
fifth of their own depth by the deeper evidence: 11 of 36 (8 by the two tests). References whose every prefix is in
the top fifth: 2 of 21; the rule was at least half. Explanation evidence of this kind cannot steer construction
step by step.
- Observed after the fact, not a reading: the signal is not absent, it is uneven. In all four depth-4 environments
  the two-step prefix is the single best candidate of its depth (rank 0 of 65 to 70), while the one-step and
  three-step prefixes are unremarkable. In the three-step references the first step ranks 0 to 2 of about 10 and
  the second near the bottom. For grid the two tests rank every prefix first at its depth. So some intermediate
  results are recognisable as stepping stones, which is the question of 1B, and most single steps are not.

**What follows (17.5).**
- Reading 1 holds, so the staged screen is tested end to end, with probes and unseen tasks, on FRESH environments:
  the 24 above chose its two parameters (x12, K) with oracle labels and cannot confirm it.
- Reading 4 does not hold, so no step-by-step joint search is built on this evidence. Astra's hypothesis stays open in
  the form the data suggests: evidence attaches to some intermediate results, not to every step. That is tested as
  stone recognition in 1B, where the explanation evidence becomes a fifth stone criterion beside DL, AP, DV and
  RANDOM.
- runs and grid need a different kind of evidence (pair-valued encodings; known since IE-0).

### 17.7 STAGED-1: the staged screen end to end on fresh environments (design fixed before the run)
- **Environments:** a new seed (31) of IE-2's generator, never used: 8 of family A, 8 of family B, 4 of depth 4, with
  acquisition and evaluation tasks drawn as in IE-2. The four human-authored environments are reported separately
  as development material.
- **Arms** (IE-2's organism, probes, adoption rule and evaluation, unchanged; probes shared inside an environment):
  FIXED; STAGED-60 and STAGED-220 (channel A = the top K by the two tests, re-ordered by x12).
- **Endpoints:** reference in the probe slots (deterministic); adopted; unseen tasks solved; screening work.
- **Readings, fixed now:**
  1. STAGED-220 has the reference in the slots in at least 4 more of the 20 fresh environments than FIXED.
  2. STAGED-220 solves at least 8 more unseen tasks than FIXED, and no environment loses 2 or more.
  3. STAGED-60 is reported beside it; no threshold.
  If 1 holds and 2 does not, the gain stops at adoption or at downstream search, and the rows say which.
- This is engineering, credited to no acquisition: the evidence, the shortlist and the stages are ours.

### 17.8 STAGED-1 results (2026-12-04; `results/ie3-staged1-2026-12-04/`; runner 5e746d4; timed, one pool)
Seed 31, 20 fresh generated environments (120 unseen tasks), 12 workers, 699 s wall, 5,156 CPU s.

**Short version. Not supported. The staged screen does not transfer to a fresh seed,** and RECOG-0's baseline was
weaker than IE-2's real FIXED arm.

| arm | reference in the 20 slots (of 20) | adopted | adopted = reference | unseen solved (of 120) | work of channel A against the two tests |
|---|---|---|---|---|---|
| RAW | | | | 40 | |
| FIXED | 8 | 8 | 8 | 79 | 1.00 |
| STAGED-60 | 7 | 7 | 7 | 76 | 0.80 |
| STAGED-220 | 8 | 8 | 7 | 76 | 2.91 |
| reference encoding (ceiling) | | | | 109 | |

**Readings of 17.7.**
1. Reference in the slots, at least 4 more than FIXED: **no.** STAGED-220 gains 2 (s31_1b, s31_2a) and loses 2
   (s31_6a, s31_7a).
2. At least 8 more unseen tasks, no environment losing 2 or more: **no.** −3 tasks; s31_1b gains 5, s31_6a loses 5
   and s31_7a loses 3.
3. STAGED-60: one gained, two lost, −3 tasks.
By group: family A 39 against 31 (worse), family B 28 against 33 (better), depth 4 unchanged at RAW (12 of 24;
no arm has a depth-4 reference in its slots).

**Why it failed here.**
- **Most unprobed references are outside any shortlist on this seed.** Their ranks by the two tests are 96, 158, 173,
  213, 224, 249 and 282 in families A and B and 712 to 900 at depth 4. On IE-2's seed the family-A near misses were
  at ranks 19 to 49. Re-ordering the top 220 cannot reach what is not in it, and inside the shortlist the deeper
  evidence put the three that were there at ranks 14, 30 and 35, not in the top 8.
- **The staged channel replaced something that worked.** IE-2's real FIXED channel A is not "the next eight by the
  two tests": it re-scores candidates on all six tasks, taking them alternately from the two-test order and from
  construction order. That catches s31_6a, a one-step reference that the two-task tests rank 933rd, and s31_7a.
  The staged channel dropped both.

**Correction to 17.6 (the original text is kept).** RECOG-0 computed its FIXED baseline as the top 16 by the two
tests plus 4 in construction order. That is not IE-2's FIXED arm, whose channel A is as described above. The real
arm has the reference in the slots in 12 of IE-2's 24 environments (16.6, and IE-2's own result), not 10, and the
sentence in 17.6 attributing the difference to the value bound is wrong. Against the real baseline RECOG-0's staged
figures are +5 and +7, not +7 and +9, and they were obtained with oracle labels on the environments that chose
the variant. Reading 1 of RECOG-0 is therefore recorded as: held on the tuning environments against a weak baseline,
not replicated on a fresh seed.

**Development material, not a test:** on the four human-authored environments the staged channel gets perm probed and
adopted (1 to 4 of 6 unseen tasks); bits, runs and grid are unchanged.

**What stands after RECOG-0 and STAGED-1.**
- Recognition is the limit in these environments (17.1), and on a fresh seed the gap is as large: 79 against a
  ceiling of 109, with the reference probed in 8 of 20.
- Evidence built from short programs over the encoded cases, however it is staged, does not close it: it was tuned
  into working on one seed and did not carry to the next. This is the third time (IE-1's policy, IE-2's relations,
  this screen) that a way of ordering candidates looked good on the environments it was shaped on.
- Partial encodings do not carry that evidence step by step (17.6, reading 4), so the step-by-step form of joint
  synthesis has nothing to run on here.
- Still untested, and now the candidates in 17.5's third branch: explanation fragments from what the organism holds
  (acquired witnesses decomposing E(y), solved programs as P), a statistical description-length criterion, a learned
  recogniser; and, more simply, the price of probing more. Any of them is shaped on one seed and judged on another
  from the start.

## 18. REACH-1B: development record of the ladder (2026-12-04; shaping runs, NOT a test; nothing frozen)

Engine `examples/ie3_ladder.py`, worlds 100 to 103 (the calibration worlds, also used for timing in REACH-0's
audit; never used for a reading), 24 generation-3 targets (8, 6, 6 and 4 by world; an earlier version of this
line said six per world, corrected 2026-12-04), three rounds, three stones per round, deterministic counts. Each run changed the engine after reading the
previous one, on the same four worlds, so none of these figures is evidence. They are kept so the shaping is
visible. Targets reached of 24, at total budgets 3,000 and 12,000 constructor steps:

| arm | dev1 | dev2 | dev3 |
|---|---|---|---|
| NONE (no stones) | 7 / 11 | 7 / 11 | 7 / 11 |
| RANDOM, AP, COMPRESS | 2 / 11 | 2 / 11 | 2 / 11 |
| UNREL (another world's stones) | 1 / 11 | 2 / 11 | 3 / 11 |
| DL (compression progress) | 1 / 11 | 6 / 15 | 8 / 18 |
| DV (charged lookahead) | 1 / 7 | 4 / 17 | 9 / 18 |
| ORACLE (diagnostic ceiling) | 7 / 24 | 7 / 24 | 7 / 24 |

- **dev1** (`results/ie3-ladder-dev1-2026-12-04/`): no criterion beat no stones. Useful stones were constructed
  and not kept; the compression criterion kept the true stone followed by delta coding.
- **Change 1 (ours):** description length is taken under a fixed generic coder (plain or delta) and a stone is paid
  for its gain over that coder, so "anything, then diff" earns nothing.
- **dev2** (`results/ie3-ladder-dev2-2026-12-04/`): DL and DV pass NONE at 12,000 (15 and 17 against 11) and lose
  or tie at 3,000. Second-round stones were often a first-round stone plus one step.
- **Change 2 (ours):** second-order delta in the generic coder, and a rule that skips a candidate equal to a
  library move plus or minus one step at either end.
- **dev3** (`results/ie3-ladder-dev3-2026-12-04/`): DL 8 / 18 and DV 9 / 18 against NONE 7 / 11; by world at 12,000,
  DL and DV reach 5, 4, 5, 4 (of 8, 6, 6, 4 targets) against 3, 2, 2, 4. `DL+PRE` equals DL. On the mixed batch (one target per
  world, 4 targets) DL reaches 1 / 2 against 1 / 1. Whenever a target is reached, the organism's own choice (largest
  gain under the generic coder) is the reference, in every arm but UNREL at 12,000 (10 of 11). All six remaining misses of DL and of DV are
  "a useful stone was kept, target not reached": the stone is in the library and the budget runs out before the
  last steps, which is a cost-of-access miss, not a selection miss. ORACLE at 3,000 is no better than NONE (7): at
  a small budget even the right stones do not pay for the rounds spent finding them.

**What this is and is not.**
- Both changes are scaffolding: we diagnosed the fault and wrote the fix. The organism did not change its own
  criterion. `docs/PRIOR_ART.md` 8.3 (MIRROR-0) proposes turning exactly these two faults into tasks it solves.
- Two rounds of shaping on four worlds is how IE-1, IE-2 and RECOG-0 produced gains that vanished on a fresh seed.
  The same must be assumed here until untouched worlds say otherwise.
- AP, COMPRESS and RANDOM are indistinguishable and below NONE at 3,000: their stones cost budget and open nothing.
- Shaping stops here. Next: freeze the design and readings (a new section, committed before the run), then one run
  on worlds that no version of this engine has seen.

## 19. REACH-1B, first judging run: design and readings (2026-12-04; fixed and committed BEFORE the run; development evidence)

Requested by Astra and Frank after section 18 ("freeze the design now; no further improvements until the
untouched-world experiment has finished").

**Frozen.**
- Engine: `examples/ie3_ladder.py` and `examples/ie3_reach.py` exactly as committed in 7a67f2a (the state that
  produced dev3). No edit between that commit and the run; the commit that adds this section changes documents only.
- Worlds: the first eight valid worlds from index 30 of the REACH-0 generator. Indices 0 to 5 (interrupted run),
  10 to 17 (REACH-0) and 100 to 103 (calibration and shaping) are the only ones any `ie3` code has constructed on.
- Batch (a): the six generation-3 targets of each world. Batch (b), "mixed": one generation-3 target from each world.
- Three rounds, three stones per round, lookahead share 0.25, total budgets 3,000 and 12,000 constructor steps with
  every round and every lookahead charged. Deterministic counts: no seeds to average, no timing.
- Arms: NONE, DL, AP, DV, RANDOM, COMPRESS (the generic compression control), UNREL (the DL stones of the next
  world), DL+PRE (the one-step applicability check), ORACLE (diagnostic ceiling, never a competitor).
- Command: `python examples/ie3_ladder.py OUT --first 30 --worlds 8 --budgets 3000,12000 --workers 16`, profile
  `pulsar.dev_default()`, one run. A crash is rerun unchanged into a new directory and both are kept.
- "Ladder reach" of an arm in a world: the share of its (target, budget) pairs reached, over the two budgets.

**Readings.** Readings 1 to 5 are those of 16.2, fixed before any ladder code existed, and are not changed.
1. *The ladder can be self-built* if DL or AP exceeds NONE by at least 0.15 ladder reach on batch (a) in 6 of 8 worlds.
2. *Stones are not arbitrary* if the better of the two exceeds RANDOM by at least 0.15 in 6 of 8 worlds.
3. DL against AP on reach and on breadth (distinct encodings); reported.
4. Stall and price on the mixed batch: each criterion minus NONE; reported, a negative value is the cost.
5. Share of the ORACLE ceiling reached; reported.

Additions fixed now, before the run. They can make the verdict "mixed"; they cannot make it "supported".
6. *DV* (added in 16.4 after the readings): the same two thresholds, reported separately. A pass by DV alone is
   recorded as "DV passes", not as reading 1.
7. *Direction at the larger budget:* DL minus NONE in targets reached at 12,000, summed over the eight worlds,
   with the count of worlds where DL is above, equal to and below NONE. "Direction replicated" needs at least +8 of
   48 (half of the shaping-world effect, +7 of 24) and DL at or above NONE in at least 6 worlds. The same for DV.
8. *Controls:* UNREL and COMPRESS against NONE and RANDOM at both budgets; `DL+PRE` against DL.
9. *Price at the small budget:* every arm minus NONE at 3,000, including ORACLE.
10. *Attribution of misses* by the engine's five categories, per arm.

**Verdict rule.** Supported: readings 1 and 2 both hold. Not supported: reading 1 fails and reading 7 fails for DL
and for DV. Mixed: anything else, stated as which parts held.

**What is expected, written down to be checked.**
- The shaping-world lead will shrink (CLAUDE.md, "dev effects shrink"; three earlier cases on this branch).
- On the shaping worlds DL cleared the 0.15 margin in 2 of 4 worlds and DV in 3 of 4, so reading 1, which needs 6
  of 8 for DL or AP, is more likely to fail than to hold even if the average effect is real. AP equalled RANDOM in
  every shaping run and is expected to again.
- RANDOM, AP and COMPRESS at or below NONE at both budgets.

**What this run cannot show.** These are worlds from our own generator, in which later codings are compositions of
earlier ones by construction; the criteria were shaped by us on the same generator; there are no tasks, so nothing
is said about functional utility; nothing here is the organism improving itself. A positive result would mean:
with no curriculum, a compression-progress criterion we wrote builds a ladder that reaches targets plain
construction does not, on worlds it was not shaped on. Independently authored worlds are the step after.

### 19.1 Results (2026-12-04; `results/ie3-ladder-judge1-2026-12-04/`; design a88931f; one run, deterministic counts)

**Verdict by the frozen rule: MIXED.** Readings 1 and 2 fail on their per-world threshold; the direction at the
larger budget (reading 7) holds for DL and for DV. Development evidence on our own generator.

**Provenance.** Worlds 30 to 37, all valid. Profile `accelerated`. The stamp in `summary.json` records commit
4283fe1 and `dirty: true`: that commit was made while the run was in progress and changes documents and the
registry only, and the dirty flag comes from files outside the engine (`site/`, `film/`). `git diff a88931f` over
`examples/` is empty before and after the run. Readings are recomputed from `rows.json` by `readings.py` in the
results directory (`readings.txt`).

**An error in the frozen text, found on reading the result.** Section 19 says six targets per world and "+8 of 48".
The generator gives up to eight generation-3 environments per world; these eight worlds have 8, 8, 4, 8, 6, 8, 4, 8,
that is 54 targets. The shaping worlds had 24 in all (8, 6, 6, 4), which I had read as six each. The absolute threshold (+8 targets) is applied
as written; as a share it would be +9 of 54. The result clears both.

Targets reached of 54 (own final choice equal to the reference in brackets):

| arm | 3,000 steps | 12,000 steps |
|---|---|---|
| NONE | 1 (1) | 6 (5) |
| RANDOM | 0 | 5 (4) |
| AP | 1 | 5 (4) |
| COMPRESS | 0 | 5 (4) |
| UNREL | 3 | 6 (4) |
| DL | 10 (9) | 19 (17) |
| DL+PRE | 10 (9) | 19 (17) |
| DV | 9 (8) | 18 (16) |
| ORACLE (ceiling) | 4 (3) | 54 (41) |

Ladder reach by world (share of target-budget pairs reached):

| arm | 30 | 31 | 32 | 33 | 34 | 35 | 36 | 37 |
|---|---|---|---|---|---|---|---|---|
| NONE | 0.125 | 0.062 | 0 | 0 | 0 | 0 | 0 | 0.250 |
| RANDOM | 0.062 | 0.062 | 0 | 0 | 0 | 0 | 0 | 0.188 |
| DL | 0.188 | 0.062 | 0.250 | 0.250 | 0 | 0.125 | 0.625 | 0.750 |
| DV | 0.188 | 0 | 0.250 | 0.250 | 0 | 0.125 | 0.625 | 0.688 |

**Readings.**
1. *Self-built ladder (DL or AP above NONE by 0.15 in 6 of 8 worlds):* **fails.** DL clears the margin in 4 worlds
   (32, 33, 36, 37), AP in none.
2. *Not arbitrary (above RANDOM by 0.15 in 6 of 8):* **fails**, 4 worlds.
3. *DL against AP:* DL reaches 19, AP 5; AP constructs slightly more distinct encodings (4,286 against 4,019 per
   environment at 12,000). Every stone arm constructs about half of what NONE does (8,765), because rounds restart.
4. *Mixed batch:* 1 of 8 at 12,000 and 0 at 3,000 for NONE, DL, AP and RANDOM alike. No gain and no measurable price.
5. *Share of the ceiling:* 19 of 54 at 12,000. ORACLE reaches all 54 there and only 4 at 3,000.
6. *DV:* the same as DL within one target; clears the margin in 4 worlds; "DV passes" is not recorded.
7. *Direction at 12,000:* **holds.** DL minus NONE is +13 targets, by world -1, 0, +2, +4, 0, +2, +3, +3 (above in
   5, equal in 2, below in 1). DV: +12 (above 5, equal 1, below 2). Target by target, DL reaches 14 that NONE does
   not and loses 1 that NONE reaches.
8. *Controls:* RANDOM, AP and COMPRESS are at or one below NONE at both budgets. UNREL equals NONE at 12,000 (6) and
   is above it at 3,000 (3 against 1), all in world 37, which received world 30's stones. `DL+PRE` is identical to
   DL in every row.
9. *Price at 3,000:* none visible here. DL +9, DV +8, ORACLE +3, RANDOM and COMPRESS -1.
10. *Misses at 12,000:* DL has 35: in 26 a useful stone was kept and the target still not reached, in 9 a useful
    stone was constructed and not kept. DV: 29 and 7. RANDOM and COMPRESS: 49 constructed, not kept. UNREL: 42 with
    no useful stone constructed at all.

**Expectations, checked.**
- "The lead will shrink": wrong in total. At 12,000 the lead over NONE is +13 of 54 (0.24 of targets) against +7 of
  24 (0.29) on the shaping worlds; at 3,000 it is +9 of 54 against +1 of 24. These worlds are harder for plain
  construction (NONE 6 of 54 against 11 of 24), which leaves more room.
- "Reading 1 more likely to fail than to hold": right, 4 of 8 worlds.
- "RANDOM, AP and COMPRESS at or below NONE": right.

**What the result supports, and its limits.**
- On worlds it was not shaped on, the compression-progress criterion builds ladders that reach about three times as
  many hard targets as plain construction, random stones or n-gram compression at the same total budget, with no
  curriculum. This is the first Invention Engine mechanism since REACH-0 whose development gain did not vanish on
  fresh material.
- It is uneven. Two worlds (31, 34) gain nothing and one loses a target. Eight worlds give a weak test at the world
  level (five up, one down: an exact two-sided sign test gives p of about 0.22); the 14-to-1 count at target level
  is not independent evidence because targets in a world share themes.
- UNREL's 3 at 3,000 in world 37 shows that some stones are generic to the generator, not specific to a world, so
  part of DL's gain there may be generic too.
- The organism's own choice is no longer always right: 17 of 19 for DL, 41 of 54 for ORACLE. On the shaping worlds
  it was right every time; that part did shrink.
- The hand fixes do not generalize as rules: world 31 kept "diff then diff then diff" and "diff then diff" as
  stones, the same fault one order of difference beyond what the generic coder covers. Patching the coder again
  would be a third round of the same thing. This is the case for MIRROR-0.
- The dominant miss is still access: the right stone is in the library and 12,000 steps do not finish the climb
  (26 of 35 for DL), while ORACLE with the same budget reaches everything. Selection accounts for 9.
- The criterion and both fixes are ours. Nothing here is self-improvement, and there are no tasks, so nothing here
  is functional utility.

**Next, in this order.** (1) GRAVITY-0 and MIRROR-0 on these libraries and rows, as one instrument (which stones
paid, in hindsight; a rule the organism finds for keeping and for offering them), design fixed before any run and
judged on worlds from index 40. (2) Independently authored worlds (Codex), sealed, with this engine frozen.
(3) Tasks on the worlds, for functional utility.

### 19.2 Two diagnostics on the judged run, and three corrections (2026-12-04; `examples/ie3_ladder_diag.py`; `results/ie3-ladder-diag1-2026-12-04/`)

Asked for by Astra after 19.1. Deterministic counts, ladder engine untouched. Worlds 30 to 37 are development
material from here on. The DL lineage of every world was re-run to recover the kept stones as specs; its rows
equal the recorded rows (reached, attribution, steps spent), so the judged run reproduces.

**D1. Why ORACLE reached 4 at 3,000 steps and DL reached 10.** An artifact of the arm. ORACLE receives the three
true theme inverses at the start and keeps nothing afterwards, so its three rounds are the same construction run
three times with a third of the budget each. With the oracle library, one construction reaches the reference
within 1,000 steps for 4 targets, within 2,000 for 42 and within 3,000 for all 54. Given its 3,000 steps in one
piece, ORACLE reaches 54 of 54. So the complete right library is a ceiling at these budgets, and it is far above
everything else: 54 at 3,000 against DL's 10. DL's own reached targets arrive in rounds 2 and 3 (5 and 5 at 3,000;
5, 10 and 4 by round at 12,000), and its five round-1 targets are the ones plain construction also reaches.
Plain construction reaches its six targets within 4,069 steps and nothing further up to 12,000.

**D2. The 35 targets DL missed at 12,000.** For each: (A) the final library with the whole 12,000 steps in one
construction; (B) only the kept stones that are useful for that environment, 12,000 steps.

| class | targets | worlds |
|---|---|---|
| no useful stone kept (selection) | 9 | 33 (4), 32 (2), 30, 34, 36 |
| useful stone kept, reached under A (the last round was too short) | 0 | |
| useful stone kept, reached only under B (the other stones cost too much) | 9 | 35 (6), 37 (2), 30 (1) |
| useful stone kept, not reached even under B (what was kept is not enough) | 17 | 31 (7), 30 (5), 34 (5) |

- Where B reaches, it takes 5,463 to 11,134 steps; the oracle library takes 1,426 to 2,088 on the same targets.
- All 17 of the last class are in the three worlds whose themes include double differencing ("diff^-1 then
  diff^-1": worlds 30, 31, 34). Those are the worlds where the ladder gained nothing (-1, 0, 0). The stones kept
  there are differences of order two to four, alone or prefixed to other steps; the stones for the other two
  themes were never kept.

**Corrections to 19.1 and 18 (the original text is kept).**
1. *19.1 said the dominant miss is access (26 of 35).* Wrong. In those 26 a stone that is useful was kept, but
   "useful" means it performs one true decoding stage, and a target needs three. 17 of the 26 lack the other
   stones (possession), 9 are held back by the other stones in the library (access), none by the length of the
   last round. With the 9 where nothing useful was kept, 26 of 35 misses are about what is kept and 9 about how
   it is offered.
2. *19.1 named "diff then diff" in world 31 as the redundancy fault.* Half wrong. "diff then diff" is the true
   inverse of one of that world's themes. The redundant stones are "diff then diff then diff" (world 31) and
   "diff then diff then diff then diff" (world 34), useful for nothing. The broader point stands in a sharper form:
   the generic coder I patched with first- and second-order differences interacts with worlds whose own themes are
   differences, and those are the worlds where the criterion fails. Not analysed further here.
3. *Section 18 explained ORACLE's 7 at 3,000 on the shaping worlds as "the right stones do not pay for the rounds
   spent finding them".* Wrong: ORACLE spends no rounds finding anything; it restarts (D1). ORACLE is a
   reference-library control whose budget is split by the arm's design; its 12,000 column is the ceiling.

**What this changes.** The first rule to hand to the organism is retention (which stones to keep, and keeping a
complete set), with access second. The distance to the reference library is large: 54 of 54 inside 3,000 steps
against 19 of 54 inside 12,000.

## 20. GRAVITY-0: what is one stone worth? Design and readings (2026-12-04; fixed before any GRAVITY code; development)

Approved by Astra and Frank together with MIRROR-0 (`research/chatgpt_outbox.md` (12), (13)). GRAVITY-0 is the
instrument; MIRROR-0 (20.3) uses what it measures and is designed in detail only after its result.

### 20.1 The instrument
- **Material.** For a world, the stones the frozen ladder's DL arm keeps at 12,000 steps (at most six), re-run
  with `ie3_ladder.unit` unchanged.
- **Table.** For every sub-library S of those stones (64 at most, kept order preserved) and every target of the
  world: one construction with the moves of S, 12,000 steps, no rounds. Recorded: the cost at which the reference
  is reached, if it is, and the best description-length gain among encodings constructed within 1,000, 2,000,
  4,000, 8,000 and 12,000 steps. Deterministic counts; a counterfactual here is exact.
- **Two value functions**, at a budget b (4,000 is the ladder's last-round share and the primary budget; 12,000
  is secondary):
  - *reference value* V_ref(S, b): targets whose reference is reached within b. Uses the hidden reference, so it
    is ours alone, a diagnostic.
  - *own value* V_own(S, b): summed over targets, the best gain under the generic coder within b. Uses only what
    the organism can see. This is the form in which the organism could run the instrument itself.
- **Per stone:** exact Shapley value under each value function; add-one value V({m}) - V(empty), which is Astra's
  G(m | L) at the empty library; leave-one-out value V(L) - V(L - m); pairwise interactions.
- **Per library (Astra's distinction):** *possession* P(L, b) = the best V_ref over sub-libraries, what the kept
  stones could deliver if the right ones were offered; *accessibility loss* P(L, b) - V_ref(L, b); *retention gap*
  = targets the oracle library reaches within b, minus P(L, b).
- **Cost:** every construction's steps and CPU seconds. The exact table costs 64 lineages' worth of steps per
  target, so it cannot sit inside the loop. A sampled estimate (for each stone, 8 random sub-libraries of the
  others, each evaluated with and without it; read from the same table) is compared with the exact values.

### 20.2 Readings, fixed now
Judged on worlds from index 40, which nothing has constructed on. Worlds 100 to 103 and 30 to 37 are development
material for the instrument (their stones and misses have been read); their figures are reported as development.
- **G1, the reference value is a valid measure.** Over the kept stones of the judging worlds, the Shapley value
  under V_ref at 12,000 separates stones that perform a true decoding stage from stones that perform none: area
  under the curve at least 0.75, and the mean value of the stones that perform none is not above zero.
- **G2, the organism's own value tracks it.** Spearman correlation between the two Shapley values (ranks within a
  world, pooled) at least 0.5, and the own-value Shapley separates true-stage stones with area at least 0.70. If
  G2 fails, the organism cannot yet value its own stones, and MIRROR-0 starts from the value signal, not from a rule
  trained on it.
- **G3, single ablations mislead.** The share of stones with positive reference Shapley value whose add-one value
  is zero. "Mislead" is recorded if it is a quarter or more. (My disagreement with starting from G(m | L), put to
  the test.)
- **G4, possession and access.** Summed over the judging worlds at 4,000 and at 12,000: V_ref of the full library,
  possession, accessibility loss, retention gap. Reported; from 19.2 I expect the retention gap to be the larger.
- **G5, developmental value.** For round-1 stones: Shapley value against whether a round-2 stone extends them.
  Reported only; at most 24 stones.
- **G6, cost.** Steps and CPU of the exact table against one lineage; rank agreement of the sampled estimate
  with the exact one. Reported. Per-entry valuation did not pay in RS2; this says what it costs here.

Expectations, to be checked: G1 holds (the constructor is deterministic and the oracle label is close to the
definition of reaching); G2 is uncertain, and likely to fail in worlds whose themes are differences (19.2); G3
records "mislead", because a target needs three stages and one stone alone rarely reaches it.

### 20.3 MIRROR-0, outline (details fixed after GRAVITY-0's result)
- **If G2 holds.** The organism labels its own candidate stones with sampled own-value; Cosmos searches bounded
  scoring programs over features the engine already measures (gain, children, uses, length, depth, cost, overlap
  with the library) for a rule that predicts it; the rule replaces the ranking inside `ie3_ladder.select`, held as
  data. Retention first (19.2), then access.
- **If G2 fails.** The first mirrored mechanism is the value signal itself, the generic coder that was patched twice
  by hand, and the open problem is a criterion for a coder that needs no reference.
- **Controls (Astra's list):** the original rule; the hand-patched rule; random rules of equal size; a fitted
  linear rule on the same features (the "strong generic learned policy", and the first fitted mechanism through
  the same interface); the constructed replacement; a fixed improver with the same memory and compute. Test design
  as in `docs/PRIOR_ART.md` 8.5: one resource vector including the search and the valuation, sealed endpoint
  worlds, a pre-specified equivalence margin. Labels come from past worlds; no target encoding or hidden outcome
  reaches the deployed rule.
- **Attribution, four columns from now on:** taught capability, learned parameters, autonomously constructed
  mechanism, cumulative self-improvement.

### 20.4 GRAVITY-0 results (2026-12-04; development evidence; readings of 20.2 applied as written)
**Provenance.** Runner `examples/ie3_gravity.py` at commit 14a276a, committed before the runs; source commit
fd10a59 (the stamp says dirty: the working copy holds only the uncommitted `site/*.html` and `film/`; `git diff
fd10a59 -- examples exnihilo` is empty); profile accelerated, mechanisms M1.1, M3.1, M3b.1, M5.1, pool by count
(cap 1,500); cap 12,000 steps per construction; 18 workers; deterministic counts, so load does not enter. Judging
run: worlds 40 to 47, 60 targets, 48 stones (six kept in every world), 3,840 constructions, 46.1 million steps,
104,790 CPU-seconds, `results/ie3-gravity-judge1-2026-12-04`. Development run: worlds 30 to 37, 54 targets, 48
stones, 3,456 constructions, 41.5 million steps, `results/ie3-gravity-dev1-2026-12-04`. Both ran once; nothing was
changed between the design and the runs.

| reading | rule | judging worlds 40-47 | development worlds 30-37 |
|---|---|---|---|
| G1 area, V_ref Shapley, true-stage against other stones, 12,000 | at least 0.75 | 0.88 (14 against 34 stones) | 0.77 (21 against 27) |
| G1 mean value of the stones that perform no stage, 12,000 | not above 0 | -0.09 | -0.08 |
| G2 Spearman, own against reference Shapley, 4,000 / 12,000 | at least 0.5 | 0.57 / 0.77 | 0.64 / 0.69 |
| G2 area, own-value Shapley, 4,000 / 12,000 | at least 0.70 | 0.88 / 0.89 | 0.81 / 0.84 |
| G3 positive-Shapley stones with add-one value zero, 4,000 / 12,000 | "mislead" at a quarter | 1 of 9 / 1 of 14 | 6 of 16 / 1 of 18 |
| the same stones with leave-one-out value zero (not a fixed reading) | | 2 of 9 / 8 of 14 | 10 of 16 / 13 of 18 |

- **G1 holds.** As expected, and it is close to true by construction: the label and the value both come from the
  hidden reference. It is a check of the instrument, not a finding.
- **G2 holds** at both budgets (20.2 did not name the budget; both are given). The expectation that it would
  probably fail was wrong on the judging worlds. On the development worlds it is weakest exactly where 19.2 put
  the trouble: the per-world correlation at 12,000 is 0.31 in world 30 and 0.26 in world 34 (double-difference
  themes), against 0.53 to 1.0 in the judging worlds (world 45 undefined: no sub-library reaches anything).
- **G3: "mislead" is not recorded.** My expectation was wrong on the judging worlds: add-one value at the empty
  library misses 1 valuable stone of 14. At the primary budget on the development worlds it would have been
  recorded (6 of 16). The ablation that fails is the other one, leave-one-out from the full library, which gives
  zero to 8 of 14 valuable stones (13 of 18 in development): stones substitute for each other. This is the CF-R
  finding again, now with the cause visible.
- **G4, targets reached (judging, of 60; development, of 54):**

| | empty library | full kept library | possession (best sub-library) | accessibility loss | oracle library | retention gap |
|---|---|---|---|---|---|---|
| judging, 4,000 | 3 | 7 | 15 | 8 | 60 | 45 |
| judging, 12,000 | 3 | 13 | 22 | 9 | 60 | 38 |
| development, 4,000 | 5 | 14 | 19 | 5 | 54 | 35 |
| development, 12,000 | 6 | 18 | 33 | 15 | 54 | 21 |

  The retention gap is the larger loss in all four rows, as expected from 19.2. Accessibility loss is not small:
  on the judging worlds the kept library delivers 13 of the 22 targets its own stones could deliver. The best
  sub-library has one or two stones in every judging world. World 45 reaches nothing under any sub-library; world
  46 loses nothing (4 of 4).
- **Interactions.** On the judging worlds every non-zero pair interaction under V_ref at 12,000 is negative (16
  pairs in worlds 41, 42 and 46): stones that substitute for or obstruct each other. No complementary pair appears
  there. Development has two worlds with positive pairs (world 35, up to +4; world 37, +1). 4 of 14 true-stage
  stones have a Shapley value of zero or less at 12,000, and 4 of 34 others have a positive one: performing a true
  stage is not the same as being worth keeping in this library.
- **G5 (reported only, 24 round-1 stones per run).** Mean V_ref Shapley at 12,000 of round-1 stones that a later
  stone extends against those none extends: 0.68 against 0.28 (judging), 0.79 against -0.09 (development); 12 and
  12 stones. Counts too small for more than the direction.
- **G6, cost.** The exact table is 64 lineages' worth of steps, as computed in advance. The sampled estimate
  (8 sub-libraries per stone, 16 constructions in place of 64 per target, read from the same table) against the
  exact values at 12,000: Pearson 0.97 (judging) and 0.95 (development). 20.2 said "rank agreement" and the runner
  printed Pearson; the Spearman correlation, computed afterwards from `stones.json`, is 0.85 and 0.93 (0.68 and
  0.89 at 4,000). The sample is drawn from the exact table, so this understates nothing about cost but says nothing
  yet about an estimate the organism runs on its own budget.

**What this is and is not.** A valuation instrument that works on these worlds, and the first sign that a value
the organism can compute itself (description length under the generic coder) ranks its stones like the hidden
reference does. It is not a demonstration that the organism values its own knowledge: the coder is the one patched
twice by hand, the worlds are from our own generator, nothing was acted on, and 48 stones with 14 positives carry
the areas. No intervals are given; worlds, not stones, are the independent units, and there are eight.

**Consequence for MIRROR-0 (20.3).** The "G2 holds" branch applies: sampled own-value as the label, a retention
rule first. Two things the results add to the design before it is fixed: (a) the label should be own-value
measured against sub-libraries, not leave-one-out from the full library, which is blind to 8 of 14; (b) access is
a second, separate target of about a third of the reachable loss (9 of the 22 at 12,000), so the rule that decides
which stones are offered is worth mirroring after retention. Judging worlds from index 50.

## 21. MIRROR-0, stage A: the census of rejected candidates (2026-12-04; fixed before the runner is written; development)

Astra approved MIRROR-0 on retention first (`research/chatgpt_outbox.md` (14)) and named the gap in GRAVITY-0:
it values only stones the current rule kept, while 38 of the 47 missed targets are counted as "never kept". That
figure does not separate a stone that was generated and rejected from a stone the constructor never generated.
A retention rule can recover the first kind only. Before any rule language, label or threshold for MIRROR-0 is
fixed, this stage measures which kind the gap is. It is the headroom check that ID1 and REACH-1A taught.

### 21.1 What is run
- **Worlds:** 30 to 37 and 40 to 47, all development material now (114 targets). No judging world is touched.
- **Engine:** `ie3_ladder.measure`, `select`, `diverse` and `is_reference` unchanged; three rounds of 4,000 steps,
  three stones per round, as frozen. The runner repeats the loop of `ie3_ladder.unit` so that it can see the
  candidate pool; its DL arm must reproduce `unit`'s kept stones and reached targets exactly in every world, or
  the run is void.
- **Census, per world and selection round (reported):** size of the candidate pool; how many pool candidates
  perform a true decoding stage for at least one target (the oracle label `useful`); their ranks under the
  ladder's own order; whether each of the world's three true themes (or its inverse) is in the pool, and at what
  rank; for every kept stone, whether it performs a stage.
- **Two lineages per world, equal budget, same generator:**
  - DL, the frozen rule.
  - HIND, hindsight retention: at each selection the pool is ordered by the number of targets a candidate performs
    a true stage for (ties by the ladder's order), candidates with none are dropped, and `diverse` takes three.
    It uses hidden references. It is a diagnostic ceiling for a retention rule over the candidates the constructor
    actually generated, and a rough one: one true stage is not a whole decoding, and greedy choice is not optimal,
    so the true ceiling can be higher.

### 21.2 Reading and decision rule, fixed now
- **A1, retention has headroom.** HIND reaches at least 10 more of the 114 targets than DL at 12,000 steps, and
  more than DL in at least 10 of the 16 worlds.
- **If A1 holds:** MIRROR-0 proceeds on retention as approved; the candidate pools of this run, with features the
  engine already measures, are the development data, rejected candidates included.
- **If A1 fails:** the missing stones were mostly never generated or cannot be picked out even with hindsight, and
  a retention rule is the wrong first mechanism. This is reported to Astra and Frank before MIRROR-0 is designed,
  with the census saying where the stones are lost (not in the pool; in the pool but HIND's ceiling is rough;
  removed by `diverse`).
- Reported beside it: targets reached by DL, HIND, the oracle library (from GRAVITY-0) per world; themes present
  in the pool in round 1 and round 2.

Expectation: A1 holds in total, with most of HIND's gain outside the double-difference worlds; in those I expect
the true stage to be in the pool and ranked low.

### 21.3 Census results (2026-12-05; development evidence; one run, nothing changed after 21.1 and 21.2)
**Provenance.** Design a1f2952, runner 357a473 committed before the run (`git diff 357a473 -- examples exnihilo`
empty; stamp dirty from the uncommitted `site/*.html` and `film/` only); profile accelerated, pool by count;
12,000 steps in three rounds, three stones per round; 16 worlds, 114 targets; DL 1,367,844 steps, HIND 1,367,917;
`results/ie3-mirror-census1-2026-12-05` (`lineages.json` holds 19,452 candidate records with rank, gain,
children, cost, depth, length, the oracle label and whether kept). The runner's DL lineage equals
`ie3_ladder.unit` in all 16 worlds (kept stones and reached targets), so no world is void.

**A1 holds.** Targets reached at 12,000 steps:

| | targets | DL (frozen rule) | HIND (hindsight over generated candidates) | oracle library (20.4, 19.2) |
|---|---|---|---|---|
| worlds 30 to 37 | 54 | 19 | 49 | 54 |
| worlds 40 to 47 | 60 | 15 | 59 | 60 |
| all | 114 | 34 | 108 | 114 |

HIND is above DL in 14 worlds, equal in 1 (world 36, 3 and 3 of 4), below in 1 (world 46, 3 against 4 of 4). The
rule was +10 targets and 10 worlds; the result is +74 and 14.

**Where the stones are.**
- *Generated, almost always.* Of the 48 true themes, 44 are in the first-round candidate pool (as the theme or
  its inverse). The 4 that are missing are in worlds 32, 34, 36 and 46, one each; those are the worlds where HIND
  does not reach every target. A useful candidate exists in the pool for every target in every world, in both rounds.
- *Ranked low by the frozen rule.* The 44 generated themes have a median rank of 20.5 under the ladder's own order
  (summed description-length gain) in pools of about 4,300 candidates; 8 are in the first three, 16 in the first
  ten, 30 in the first fifty; the worst is at rank 707. The rule keeps three.
- *What the rule keeps instead.* 35 of the 96 stones DL keeps perform a true stage. Its first-round stones have a
  mean length of 3.4 steps against 2.1 for HIND's: it prefers longer compositions that compress more at once
  over the short stage itself. Of the 54 two-step stage candidates it leaves out in round 1, 19 are contained in a
  stone it does keep and 13 of those are its prefix, which `diverse` then blocks; the other 35 are simply ranked
  below the cut.
- *Needles.* About 31 of 4,300 first-round candidates perform any true stage (0.7%).

**Corrections and limits.**
- This settles the question left open by G4 in 20.4 for these worlds: the "retention gap" (38 of 60 on worlds 40
  to 47) is almost entirely stones that were generated and rejected, not stones never generated. Astra's reading
  (retention first) stands, and my caution in outbox (14) point 1 is answered in her favour.
- My expectation was half wrong. A1 holds, but the gain is not smaller in the double-difference worlds: worlds 30
  and 31 go from 1 to 8 of 8. There `diff then diff` is ranked first or second and kept; what the rule ranks low
  are the other two themes (ranks 14 to 180). World 34 goes from 0 to 3 of 6 and lacks one theme in the pool.
- HIND is an oracle: it uses the hidden references and the stage structure of our generator. 108 of 114 is a
  ceiling for a retention rule over these pools, not something a rule built from description length is shown to
  approach. That the frozen rule already ranks by description-length gain and reaches 34 is the caution: the
  signal that agreed with the reference in G2 was a Shapley value over sub-libraries, not this ranking.
- One generator, 16 development worlds, one hindsight heuristic. HIND loses a target in world 46, so "one true
  stage for many targets" is itself not the right criterion everywhere.

**Consequence.** MIRROR-0 proceeds on retention. The development data now includes rejected candidates (the
census pools). Headroom is large enough that thresholds can be set in targets, at world level. The detailed design
(rule language, the organism's own label and its cost, the comparison arms of outbox (14), judging worlds from
index 50) is the next section and is fixed before any MIRROR code.

**Reconciliation asked for by Astra (outbox (15)): 15 of 60 here, 13 of 60 in 20.4.** Same engine, same lineage,
different protocol. The ladder (and this census) counts a target as reached in any of its three rounds; 20.4's
"full kept library" is the final six stones in one construction of 12,000 steps. Seven of the eight worlds agree
target for target. In world 42 the ladder reaches two targets in round 1, before it keeps any stone, and the final
library in one construction reaches neither within 12,000 steps (the no-stones construction does: "empty 2" in
20.4). The difference of two is accessibility loss, already counted there.

## 22. MIRROR-0: design (2026-12-05; fixed before any MIRROR code; development until the judging run is frozen)

Approved by Astra and Frank (`research/chatgpt_outbox.md` (14), (15)). The question: can the organism construct,
from its own measurements, a replacement for one of its decision mechanisms that makes its later invention better,
at a cost that is charged.

### 22.1 The mechanism that is exposed
The ordering inside `ie3_ladder.select`. Today it is one line: order the candidate pool by summed
description-length gain; `diverse` then takes three. In MIRROR-0 the ordering is a *rule*: a bounded program,
held as data, that maps the measurements of one candidate to a score. `diverse`, the constructor, the rounds, the
library size (three stones a round) and the budget stay as frozen at 7a67f2a. The rule is versioned, installed
through one interface, and removable (the frozen ordering is rule version 0).
- **Measurements a rule may read** (all computed by the engine without any reference): summed gain, largest gain
  on one target, number of targets on which the candidate appears, number of children in the pool, number of pool
  candidates that contain it, length in primitive steps, depth in moves, construction cost, and its rank under
  rule 0. Supplied by us: scaffolding. Not available to any rule: `useful`, themes, references, target identities.
- **Rule language** (scaffolding): expressions over those measurements with + - * / min max, comparison and
  if-then-else, small integer constants, at most 9 nodes. A fitted rule is the same expression with free
  constants set by least squares on the label; a linear rule over all measurements is the generic learner.
- What would be the organism's: the rule. What is ours: the measurements, the language, the search procedure.
  Recorded in the four attribution columns of 20.3.

### 22.2 The supervision, and the frame
Astra's frame, adopted: distillation. An expensive valuation the organism can run itself becomes the material
for a cheap rule. The label is *own add-one value*: for a candidate c at a selection with library L, the summed
best description-length gain over the world's targets when constructing with L plus c, minus the same with L,
at the round's budget. No reference enters. It costs one extra construction per candidate and target, so it can
be bought only for a sample, on past worlds, and every step of it is counted.
Known cautions: (a) the ladder's DV arm already bought this kind of look-ahead for a shortlist of six and reached
18 of 54 against DL's 19 (19.1); its shortlist came from the top of rule 0, where the census found 8 of 44 themes.
(b) G2 validated a Shapley value over sub-libraries of *kept* stones; add-one value on *rejected* candidates is
untested. (c) A long composition that compresses a lot also has a high add-one value; the label may simply agree
with rule 0. Stage B measures (b) and (c) before anything is built on the label.

### 22.3 Stage B: calibration on the 16 development worlds (readings fixed now)
**B1, what trivial rules recover.** Lineages under hand rules, same budget and interface: SHORTEST (order by
length, then gain), PER-STEP (gain divided by length), RANDOM, beside DL (34) and HIND (108).
- Reading B1: reported. *Decision fixed now:* if SHORTEST or PER-STEP reaches 86 or more of 114 (80% of HIND),
  then on this generator, whose themes are all two steps long, retention is solved by one hand-written line. A
  constructed rule that does the same would be rediscovering a property of our generator. In that case the judging
  worlds must come from a generator variant whose themes vary in length (specified before judging, built by us)
  as well as from the unchanged generator, and the hand rule is the comparison to beat on both.

**B2, is the label valid on rejected candidates.** For each world's first-round pool, a sample the organism could
draw itself (the first 40 under rule 0 and 40 drawn uniformly from the rest, seeded), plus, for the external
diagnostic only, up to 20 further candidates with the highest oracle stage count. Own add-one value at 4,000
steps for each (1,000 and 2,000 read from the same construction).
- Reading B2: within each world, area under the curve of the label for *stage candidates* (oracle: performs a
  true stage for at least half the world's targets) against the organism-drawn sample. The label is called usable
  if the median world area is at least 0.75 and the area is at least 0.60 in 12 of 16 worlds.
- Reported: the same areas for rule 0's score on the same candidates (if the label is no better than rule 0,
  caution (c) is confirmed); the areas at 1,000 and 2,000 steps; label cost in steps against one lineage.
- *If B2 fails:* the valuation signal is the failure, not the rule language or the search, and that is reported
  before stage C. The alternatives then are value over pairs or small sub-libraries, at a higher price.

### 22.4 Stage C and the judging run (outline; numbers fixed after stage B and before any judging world is touched)
- **Construction (C).** Search of the rule language for the rule whose scores best order the label, with whole
  worlds held out in turn (never single candidates). Arms, all through the same interface: rule 0; the strongest
  hand rule from B1; random rules of equal size; the generic linear learner on the same labels; the constructed
  exact rule; its fitted and hybrid forms; direct valuation (greedy by own value at deployment, its cost taken out
  of the same budget); and, as diagnostics only, a rule fitted to the oracle label (do the measurements contain
  the information at all), HIND, the oracle library and no stones.
- **Costs.** Labels, measurements, search, fitting, validation and deployment are all counted in constructor
  steps or reported beside them; the result is given both with the label cost charged in full to the judged worlds
  and spread over them (amortized). The fixed-improver arm receives the same labelled experience and the same
  steps and spends them by a fixed procedure (direct valuation).
- **Judging.** Worlds from index 50, untouched; world-level comparison of targets reached at equal total steps;
  thresholds, the negative-transfer bound and the overhead bound are fixed after stage B and C calibration and
  before the run. Primary outcome: reach. Agreement with the label is an intermediate figure and never the verdict.
  Failures are reported by kind: candidate missing, valued wrongly, rejected by `diverse`, clutter, deployment.
- **Not claimed by MIRROR-0 whatever happens:** recursive improvement (one installed rule), utility on tasks (the
  worlds have none yet), anything outside our generator until independently authored worlds exist.

Expectations: B1, SHORTEST recovers much of HIND's gain, because our themes are short; this is the main threat to
the meaning of the experiment. B2, uncertain; I expect the label to beat rule 0 but not to reach 0.75 in the
double-difference worlds.

### 22.5 Stage B results (2026-12-05; development evidence; readings of 22.3 applied as written)
**Provenance.** Design 90b5c91, runner b48e305 committed before the run (`git diff b48e305 -- examples exnihilo`
empty; stamp dirty from `site/*.html` and `film/` only); profile accelerated, pool by count; 16 development worlds,
114 targets; `results/ie3-mirror-calib1-2026-12-05`. The run was interrupted at 02:58 when the session that
started it ended, with 8,924 of 10,644 label cells written; it was resumed with the same command at the same
commit and wrote the remaining 1,720 (`run-part1.log`, `run-part2.log`). Counts are deterministic and the table
had no broken or repeated line, so the interruption does not enter the figures. The runner's rule 0 equals
`ie3_ladder.unit` in all 16 worlds.

**B1, trivial rules. Targets reached of 114 at 12,000 steps:**

| RANDOM | rule 0 (summed gain) | PER-STEP | SHORTEST | HIND (21.3) |
|---|---|---|---|---|
| 8 | 34 | 46 | 63 | 108 |

- The line fixed beforehand (86, 80% of HIND) is not reached. The consequence written for that case does not
  apply: a one-line hand rule does not solve retention on this generator, and 45 targets remain between the best
  hand rule and hindsight. My expectation was right in direction and too strong in size.
- SHORTEST is not a clean improvement: above rule 0 in 7 worlds, below in 6, equal in 3 (PER-STEP: 5, 3, 8). It
  takes worlds 30, 40, 41, 42 and 44 to 8 of 8 and drops worlds 32, 33, 37 and 46 below rule 0. It is the hand rule
  to beat in the judging run. Worlds with themes of varying length remain desirable for the meaning of a win, and
  are no longer a precondition.

**B2, the label on rejected candidates. Usable, by the rule as written.** 1,499 candidates (1,280 drawn as the
organism could draw them, 219 added by the oracle for the diagnostic), 214 stage candidates.

| score, per world, stage candidates against the drawn sample | median area | worlds at 0.60 or more |
|---|---|---|
| own add-one value at 4,000 steps | 0.85 | 16 of 16 (lowest 0.60, world 42) |
| the same at 2,000 / 1,000 steps | 0.89 / 0.86 | |
| rule 0's score | 0.62 | |
| shortness alone | 0.64 | |

- The label is above rule 0's score in 14 of 16 worlds, so caution (c) of 22.2 is not confirmed: the label does
  not simply agree with rule 0. Within two-step candidates alone it still separates (areas 0.5 to 1.0, tiny counts).
- My expectation for the double-difference worlds was wrong again: 0.94, 0.71 and 0.85 in worlds 30, 31 and 34.
- **What the label is not.** Of the 1,280 drawn candidates, 1,184 have a *negative* add-one value: at a fixed
  budget one more move usually makes the best encoding found worse. Stage candidates hurt less (median -344 bits
  against -798); only 34 of 214 help outright. And the top of the order is weak: taking the three best-labelled
  of each world's drawn sample gives 17 stage candidates of 48, against 13 for rule 0. A good area does not make
  a good top three, and three is what retention keeps. The oracle stage label is itself loose ("performs a stage
  for half the targets" includes 165 four-step compositions).
- **Cost.** 42.6 million steps for 1,499 candidates, 31 times one rule-0 lineage over the same worlds, for about
  2% of each first-round pool. The 1,000-step label is as good by area at a quarter of the price.

**Consequences for stage C, fixed here before any stage C code.**
1. The label is used as *relative* value (rank within a world), never by sign or threshold.
2. The primary criterion in rule construction is the top of the order (stage C scores a rule by the label mass of
   the three candidates it would keep after `diverse`, on held-out worlds), not area.
3. Labels are bought at 1,000 steps. Direct valuation, the fixed improver, is given the same number of label
   steps at deployment.
4. Rule 0, SHORTEST and PER-STEP are the hand arms; SHORTEST is the one to beat.
5. Still open and to be fixed with the judging thresholds: the number of labelled candidates per world, the search
   budget for rules, the margins. Next step is the stage C design in full, then its runner.

### 22.6 Stage C, first part: the gate (2026-12-05; fixed before its runner; development worlds only)
Astra's review of 22.5 (`research/chatgpt_outbox.md` (16)) asks that decisions, not classification, be optimized;
that deployment be on full pools; that a strong generic learner be diagnosed before compute goes into rule
enumeration; and that conditional retention be investigated. Adopted. Two figures she asked for, read from the
stage B records without a new run:
- *Share of the pools labelled.* The 16 first-round pools hold 68,683 candidates. 1,280 were drawn (1.86%); with
  the 219 oracle-added diagnostics, 1,499 (2.18%). The census's 19,452 records are a different count (candidates
  ranked under 300 or stage-performing, two rounds, two lineages).
- *The 1,000-step label at the top of the order.* Stage candidates among the three best-labelled of each world's
  drawn sample: 19 of 48 at 1,000 steps, 22 at 2,000, 17 at 4,000 (rule 0: 13; the best possible from these
  samples: 36, since the drawn samples hold only 68 stage candidates). The cheap label is no worse at the top, but
  the three it picks differ from the 4,000-step label's in 23 of 48 places, so the labels are noisy near the cut.

**What the gate asks.** Before any symbolic rule search: can *any* simple learned rule over the engine's
measurements, trained on labels the organism bought, keep better stones than "shortest first" when it is deployed
on the full pool of a world it has not seen? And do the measurements carry the information at all?
- **Rule form (generic learner, ours):** a linear score over seven measurements of a candidate, each made
  world-relative: the within-pool percentile of summed gain, largest gain, gain per step, children, number of
  targets it appears on and construction cost, plus length and depth. Ridge regression, penalty 1, no tuning.
- **LIN-OWN:** trained on the 1,000-step own add-one value, as a percentile within each world's drawn sample
  (22.5: rank, never sign). Only the 1,280 drawn candidates. No reference enters.
- **LIN-ORACLE (diagnostic only):** the same learner trained on the oracle stage count of all 1,499 labelled
  candidates. It says whether the measurements contain the information; it is never a candidate mechanism.
- **Protocol:** leave one world out, sixteen times. The rule fitted on fifteen worlds orders the *full* pool of
  the sixteenth at both selections (the labels are first-round labels; using the rule in round 2 is extrapolation
  and is part of what is tested); `diverse` keeps three; the ladder runs as frozen, 12,000 steps. Compared with
  rule 0 (34), PER-STEP (46), SHORTEST (63) and HIND (108) on the same worlds.
- **Readings, fixed now.**
  - *C1-info:* LIN-ORACLE reaches at least 73 of 114 (SHORTEST + 10) and is above SHORTEST in more worlds than
    below. If not, the measurements are the bottleneck and new measurements come before any rule search.
  - *C1-own:* LIN-OWN reaches at least 63 and is above SHORTEST in at least as many worlds as below. If so, rule
    construction (22.7, to be written) proceeds with LIN-OWN as the generic learner to beat. If C1-info holds and
    C1-own fails, the supervision is the bottleneck (Astra's outcome A or B): which candidates are labelled and how
    is then the next question, including labels conditional on what is already kept, before any rule enumeration.
  - Reported: stage candidates among the three kept in round 1 (external diagnostic), reach by world, the fitted
    weights, and the label cost: steps of the 1,000-step labels against lineages, in full and per world.
- **Conditional retention** (select one, re-value the rest given it, select the next) is not in the gate. At the
  frozen budget one selection has 32,000 steps for eight targets; re-valuing even twelve candidates three times
  at 1,000 steps costs about 264,000. It enters as the direct-valuation arm with its cost taken from the same
  budget, after the gate, and only GRAVITY-0's substitution finding motivates it so far.

Expectations: C1-info holds. C1-own uncertain; the drawn samples hold few stage candidates (68 of 1,280), so I
expect LIN-OWN to land between rule 0 and SHORTEST.

**Qualification, added while the gate run was in progress and before any of its output was read (Astra, outbox
(17)).** Thresholds unchanged. The consequence written for a failing C1-info is too strong: a linear score may be
unable to express a relation the measurements do contain (shortness helping under some conditions and hurting
under others). If C1-info fails, the reading is "the measurements, the linear form or the training sample are
insufficient", and a separately registered diagnostic with a small decision tree and a light non-linear ranker,
same supervision and same whole-world splits, comes before any conclusion about the measurements. The fourth
cell is also possible: LIN-OWN passing where LIN-ORACLE fails would mean the oracle stage count is a worse guide
to development than the organism's own label.

### 22.7 Gate results (2026-12-05; development evidence; readings of 22.6 applied as written): both fail
**Provenance.** Design 50b24f5, runner 2379556 committed before the run; the stamp reads f648503, the
documentation-only commit of the qualification above, made during the run (`git diff 2379556 -- examples
exnihilo` empty); profile accelerated, pool by count; 16 development worlds, 114 targets, leave one world out;
labels read from `results/ie3-mirror-calib1-2026-12-05`; `results/ie3-mirror-gate1-2026-12-05`. One run.

| | RANDOM | LIN-ORACLE | rule 0 | LIN-OWN | PER-STEP | SHORTEST | HIND |
|---|---|---|---|---|---|---|---|
| targets reached of 114 | 8 | 8 | 34 | 42 | 46 | 63 | 108 |
| worlds above / below SHORTEST | | 0 / 13 | 6 / 7 | 0 / 4 | | | |
| stage stones among the 48 kept in round 1 | | 0 | | 24 | | | |

- **C1-own fails** (63 needed; 42, and below SHORTEST in 4 worlds, above in none, equal in 12). As expected it
  lands between rule 0 and SHORTEST. Against rule 0 it is above in 5 worlds and below in 6. In most worlds it
  keeps what SHORTEST keeps; in worlds 40, 41 and 42 it loses 19 targets to SHORTEST.
- **C1-info fails, and badly** (73 needed; 8, the level of random stones; not one stage stone among its 48
  first-round choices). The learner trained on the hidden answers is the worst arm. It keeps short candidates
  such as "divmod then swap": its fitted weights are negative on summed gain, on children and on targets covered,
  and strongly negative on length.
- **Reading, with the qualification recorded before the result:** this is the cell "measurements, linear form or
  training sample insufficient", and the oracle arm's collapse points at the last two. A learner that scores
  below shortest-first while length is one of its inputs has not failed for lack of information. The most likely
  cause, *not yet tested*, is the sample: rules were fitted on 80 to 100 labelled candidates per world (the first
  40 under rule 0, 40 random, the oracle's additions) and deployed on pools of about 4,300, most of which look
  like nothing in the sample. Under the lesson of 19.2 this is a label on a failure, not a cause, until an
  intervention shows it.
- **A second finding inside the failure.** LIN-OWN keeps 24 stage stones of 48 in round 1, more than the label
  itself put in its top three (19), yet reaches only 42 targets. Keeping stones that each perform a true stage is
  not the same as keeping a set that reaches targets (Astra's outcome C), and the oracle stage count is a loose
  target for the same reason.
- **Cost, for the record:** the 1,000-step labels of the drawn samples are 9.12 million steps, 6.7 lineages over
  the same worlds. Nothing was gained for them here.

**What is not concluded.** Not that the label is useless (it was never deployed directly), not that the
measurements lack the information, not that retention cannot be learned. A generic linear rule fitted on this
sample does not beat one hand-written line; that is all.

**Next, each fixed before its code (Astra's (17), no expansion beyond it):** a separately registered diagnostic
on the same supervision and splits with a small decision tree and a light non-linear ranker; and, because the
sample is the suspected cause, the same linear learner refitted with the unlabelled remainder of each pool given
an explicit low target (the organism can do this without any label: candidates it did not value are not assumed
valuable). If the oracle-supervised arm recovers under the second change alone, the cause was coverage and the
next purchase is labels chosen for coverage and for the cut, not more uniform ones.

### 22.8 Follow-up diagnostics to the failed gate (2026-12-05; fixed before their runner; development worlds only)
Astra's review (`research/chatgpt_outbox.md` (18)) approves the follow-ups and adds: audit the linear learner
before anything more complex; do not read low pseudo-labels as negatives, and separate them from complete oracle
labels; test whether the objective itself (individual stage stones) is wrong. Adopted. Complete oracle labels
cost nothing: the census stored every first-round candidate that performs a stage, so every other candidate in
those pools has stage count zero.

Same 16 worlds, same protocol as 22.6 (leave one world out, full pools at both selections, frozen engine, 12,000
steps), same eight measurements. No new label is bought. Arms:

| arm | learner | trained on | question |
|---|---|---|---|
| LIN-OWN, LIN-ORACLE | ridge | as in 22.6 | reproduction of the gate (must give 42 and 8) |
| LIN-SHORT | ridge | every pool candidate, target = its position under SHORTEST | audit: can this pipeline reproduce a rule it is shown |
| LIN-ORACLE-FULL | ridge | every pool candidate, true stage count | was the oracle arm's failure coverage |
| LIN-ORACLE-PESS | ridge | sampled oracle labels; the rest given 0 as pseudo-labels | pessimistic pseudo-labels against complete labels |
| LIN-OWN-PESS | ridge | own labels; the rest given 0 as pseudo-labels | the only organism-accessible intervention here |
| QUAD-OWN, QUAD-ORACLE-FULL | ridge on all pairwise products | own labels; complete oracle labels | light non-linear ranker |
| TREE-OWN, TREE-ORACLE-FULL | regression tree, depth 3, leaves of 20 or more | own labels; complete oracle labels | small tree |

In the two pessimistic arms the pseudo-labelled rows carry, per world, the same total weight as the labelled
rows. Pseudo-labels are a regulariser against extrapolation, not negatives: the census showed that unvalued
candidates include the useful ones.

**Audit, read from the same run:** the fitted weights; the distribution of each measurement in the labelled
sample against the full pool; the score rank of the labelled sample inside the pool under each rule.

**Collective diagnostic (external, uses the hidden themes after the choices are made):** for every arm, and for
rule 0, SHORTEST and HIND from their recorded lineages, the number of *distinct* true themes (0 to 3) that the
kept stones contain after round 1 and after round 2, beside the count of stage stones and the reach.

**Readings, fixed now.**
- *S, the pipeline is sound:* LIN-SHORT reaches at least 57 of 114 (within 6 of SHORTEST). If it does not, the
  learner or its deployment is at fault and no other arm of this run or of 22.7 is interpretable until it is fixed.
- *F, coverage:* LIN-ORACLE-FULL reaches at least 73 and is above SHORTEST in more worlds than below (C1-info's
  threshold). If F holds where 22.7 failed, the oracle arm's failure was coverage of the sample. If S holds and F
  fails for LIN, QUAD and TREE alike, then complete knowledge of which single candidates perform a stage does not
  yield a library that reaches, and the objective moves from valuing candidates to choosing sets (Astra's
  stopping condition); no rule synthesis is scaled before that is understood.
- *P:* reported. LIN-ORACLE-PESS against LIN-ORACLE-FULL separates pseudo-labelling from coverage; LIN-OWN-PESS at
  63 or more with worlds above at least equal to worlds below would pass C1-own under the pessimistic regulariser.
- *N:* reported, same thresholds: QUAD and TREE against their LIN twins.
- *K, collective:* reported: across arms and worlds, whether reach follows distinct themes covered more closely
  than it follows the count of stage stones.

Expectations: S holds. F holds for at least one learner. LIN-OWN-PESS improves on 42 without reaching 63. K: reach
follows distinct themes.

### 22.9 Follow-up results (2026-12-05; development evidence; readings of 22.8 applied as written): the audit fails
**Provenance.** Design 565da56, runner 0439eac committed before the run (`git diff 0439eac -- examples exnihilo`
empty; stamp 0439eac, dirty from `site/*.html` and `film/` only); profile accelerated, pool by count; 16
development worlds, 114 targets, leave one world out, full pools; labels from
`results/ie3-mirror-calib1-2026-12-05`, oracle stage counts from `results/ie3-mirror-census1-2026-12-05`;
`results/ie3-mirror-follow1-2026-12-05`. One run. The gate is reproduced exactly (42 and 8).

| arm | targets of 114 | worlds above / below SHORTEST | distinct themes covered after round 2 (of 48) |
|---|---|---|---|
| LIN-ORACLE (sampled, 22.7) | 8 | 0 / 13 | 1 |
| LIN-ORACLE-PESS | 10 | 1 / 12 | 11 |
| LIN-ORACLE-FULL | 17 | 0 / 10 | 26 |
| rule 0 | 34 | 6 / 7 | 26 |
| QUAD-ORACLE-FULL | 37 | 1 / 6 | 29 |
| TREE-OWN | 41 | 6 / 8 | 30 |
| LIN-OWN (22.7) | 42 | 0 / 4 | 32 |
| **LIN-SHORT (audit)** | **50** | 3 / 4 | 33 |
| QUAD-OWN | 52 | 1 / 3 | 33 |
| TREE-ORACLE-FULL | 52 | 7 / 5 | 36 |
| LIN-OWN-PESS | 59 | 0 / 1 | 34 |
| SHORTEST | 63 | | 35 |
| HIND | 108 | 11 / 0 | 44 |

- **S fails: the pipeline is not sound.** Trained on every candidate of fifteen worlds to imitate shortest-first,
  the learner reaches 50 where the rule it was shown reaches 63 (57 needed). By the rule fixed beforehand, no
  other arm of this run or of 22.7 can be read as evidence about labels, measurements or coverage. The numbers
  above are recorded, not interpreted: F fails for all three learners (17, 37, 52), LIN-OWN-PESS misses C1-own by
  four targets (59), and none of that says what it appears to say.
- **Why: the likely reason, not yet isolated by an intervention.** The scoring form could express shortest-first
  exactly (a large negative weight on length and a small positive one on the gain percentile). The fit does not
  find it, and the plausible cause is that the objective is least squares on a target for all 4,300 candidates, and the decision is the first three. A rule
  can be nearly right everywhere and wrong at the top. This is Astra's audit question "does the optimization
  objective reward the intended ranking": it does not. 22.5 had already fixed that construction must be scored at
  the top of the order; the gate's generic learner did not obey it, and that was my design error in 22.6.
- **Also from the audit:** the labelled sample is not the pool (mean gain percentile 0.75 in the drawn samples
  against 0.50 by definition in the pools; 258 stage candidates in 68,683). With complete labels the positives are
  0.4% of the rows, so a squared-error fit predicts nearly zero everywhere (the fitted LIN-ORACLE-FULL weights are
  all under 0.05 in size) and the top of its order is decided by noise.
- **K, the collective diagnostic, does not depend on the learners, and it is clear.** Over all 208 arm-world
  pairs, mean share of targets reached by the number of distinct true themes the kept stones cover after round 2:
  none 0.11, one 0.05, two 0.38, three 0.84 (24, 47, 88 and 49 pairs). Reach comes with the third theme. Simple
  correlation does not separate the two counts (reach against distinct themes 0.70, against stage stones 0.70,
  learned arms), so the earlier "24 stage stones and only 42 targets" is better read through this table: a set
  with two themes is worth little, whichever stones carry them. HIND covers 44 of 48 (the other 4 are never
  generated, 21.3), SHORTEST 35, rule 0 26.

**What is and is not concluded.**
- Not concluded: anything about the organism's labels, the measurements or coverage. Astra's stopping condition
  ("complete oracle labels and reasonable non-linear learners cannot beat shortest first") is *not* triggered,
  because the learners were not sound.
- Concluded: (1) regression on a per-candidate target followed by "take the best three" is the wrong learning
  problem for this decision, shown by its failure to copy a known rule; (2) on these worlds reaching is a
  property of the set (all three themes), which is Astra's set-against-sum reading with a number on it.
- The 22.7 text stands as written, with this limit added: its two failures are failures of that learning
  procedure and say less than they seemed to.

**Next, to be fixed before code:** repair the learner before any new question. A top-of-order objective (pairwise
or listwise on the candidates near the cut, or direct search of the rule's weights scored by the kept three) must
first pass S, reproducing SHORTEST within 6 targets, on these worlds. Only then are F and C1-own asked again. In
parallel on paper only: what a set-level objective the organism can compute would be (coverage or redundancy of
what the kept stones do to the targets' encodings), since K says the set is the unit.

### 22.10 The repaired learner: top-of-order ranking (2026-12-05; fixed before its runner; development worlds only)
Astra's review of 22.9 (`research/chatgpt_outbox.md` (30)) agrees that the gate's interpretation is void, asks
that the repaired learner be validated by direct agreement with the rule it imitates and not by reach alone, and
warns that imitating shortest-first does not show the learner can express every useful policy. Adopted. K is an
association over arms and worlds that share material, not a causal result; its intervention is named at the end.

- **Learner (ours, generic):** the same linear score over the same eight world-relative measurements, trained by
  pairwise ranking with a margin (averaged perceptron, 30 passes, fixed seed, no tuning): for a training world, a
  short *head* of the target order must outscore the rest and keep its own internal order. Nothing is fitted to
  candidates far from the cut except as the things the head must beat.
- **Arms** (leave one world out, full pools at both selections, frozen engine, 12,000 steps):

| arm | target order | head | must outscore |
|---|---|---|---|
| RANK-SHORT (audit) | SHORTEST over the whole pool | first 10 | the next 40 and 200 seeded random others |
| RANK-ORACLE-FULL (diagnostic) | oracle stage count over the whole pool, ties by rule 0 | first 10 with a count above 0 | the next 40 and 200 seeded random others |
| RANK-OWN | own 1,000-step label within the drawn sample, ties by rule 0 | first 5 | the other drawn candidates |
| RANK-OWN-PESS | as RANK-OWN | first 5 | the other drawn candidates and 200 seeded random unvalued ones (pseudo-negatives; Astra's caveat of (18) applies) |

- **Readings, fixed now.**
  - *S2, the learner is sound:* RANK-SHORT reaches at least 57 of 114 **and** its three first-round stones agree
    with SHORTEST's own three in at least 40 of the 48 places (set overlap summed over the 16 worlds). Reported
    beside it: exact agreement of the kept three per world, and agreement in round 2. If S2 fails, nothing else
    here is read, as in 22.8.
  - *F2 (only if S2 holds):* RANK-ORACLE-FULL reaches at least 73 and is above SHORTEST in more worlds than below.
    If it holds, the measurements and a linear form suffice when the teacher is the stage label and the objective
    is the top. If it fails with a sound learner, single-candidate stage labels do not teach a reaching library
    in this form, and Astra's stopping condition applies to rule synthesis on candidate values.
  - *C1-own again (only if S2 holds):* RANK-OWN, and separately RANK-OWN-PESS, at least 63 and above SHORTEST in at
    least as many worlds as below.
  - Reported for every arm: distinct themes covered after each round (external), stage stones, fitted weights.
- **Not in this run:** conditional or set-level selection. The intervention K needs is fixed as the step after
  this one: per world, constructions with libraries of equal size that differ only in how many distinct themes
  they cover (three themes; two themes and a second stone for one of them; and so on), under one budget, to test
  whether coverage causes reach when capacity, cost and the quality of each stone are held equal.

**Amendment before the run (2026-12-05; no development world had been run with this learner).** The runner's
smoke test on calibration world 100, fitted on that world itself, kept only 1 of SHORTEST's 3 first-round stones.
The cause is in the design above, not in the code: the head is compared with its neighbours in the target order
(short candidates too) and with a random 200 of about 4,300, so almost nothing tells the rule that a long
candidate with a large gain must lose; the fitted weights favour gain and barely penalise length. Change, for the
arms whose target order covers the whole pool (RANK-SHORT, RANK-ORACLE-FULL) and for the pseudo-negative arm
(RANK-OWN-PESS): three rounds of hard-negative mining. After each fit, the 40 candidates of each training world's
full pool that the current rule scores highest and that are not in the head are added to what the head must
outscore, and the rule is refitted. RANK-OWN is unchanged, because for it the rest of the pool has no label and
is not treated as negative. Readings and thresholds unchanged. This is one more fix written by us after looking
at a failure; if S2 fails again the learner is redesigned on paper, not patched a third time.

Expectations: S2 holds. F2 uncertain; if K is right, a head of ten stage candidates that all carry the same theme
teaches a one-theme library and F2 fails for a reason that is about sets. RANK-OWN lands near SHORTEST.

### 22.11 Repaired-learner results (2026-12-05; development evidence; readings of 22.10 applied as written)
**Provenance.** Design 06ad501, amendment and runner eedda55 committed before the run; the stamp reads 19919c8, a
documentation-only commit made during the run (`git diff eedda55 -- examples exnihilo` empty); profile
accelerated, pool by count; 16 development worlds, 114 targets, leave one world out, full pools;
`results/ie3-mirror-rank1-2026-12-05`. One run.

| arm | targets of 114 | worlds above / below SHORTEST | stage stones in round 1 (of 48) | distinct themes after round 2 (of 48) |
|---|---|---|---|---|
| RANK-ORACLE-FULL | 8 | 0 / 13 | 1 | 18 |
| RANK-OWN | 17 | 1 / 10 | 3 | 14 |
| rule 0 | 34 | | | 26 |
| RANK-OWN-PESS | 51 | 5 / 5 | 28 | 31 |
| SHORTEST | 63 | | | 35 |
| RANK-SHORT (audit) | 72 | 2 / 0 | 30 | 37 |

- **S2 holds: the learner is sound.** RANK-SHORT reaches 72 (57 needed) and its first-round stones agree with
  SHORTEST's own in 41 of 48 places (40 needed); identical three in 9 worlds; 35 of 48 in round 2. It reaches
  more than the rule it imitates because its imperfect copy differs in two worlds (world 33: 8 against 1; world
  47: 3 against 1) and is never below. Two worlds; no claim is made from it.
- **F2 fails with a sound learner.** Taught the oracle stage count over complete pools, with the objective on the
  top of the order, the rule reaches 8 of 114, the level of random stones, with one stage stone among its 48
  first-round choices. As fixed beforehand: single-candidate stage labels do not teach a reaching library in this
  form, and **Astra's stopping condition applies: no rule synthesis on per-candidate values is scaled.** Limits of
  that reading: the form is linear and the head of the oracle order is ten candidates with the highest stage
  count, ties broken by rule 0, which favours long compositions that happen to perform a stage for every target;
  what transfers across worlds from such a head is close to nothing.
- **C1-own fails, twice.** On the organism's own labels alone the rule reaches 17 and is below SHORTEST in 10
  worlds. With pseudo-negatives it reaches 51, level with SHORTEST by worlds (5 above, 5 below) and 12 targets
  short in total.
- **What the three arms say together.** The learner can copy an order it is shown over a whole pool. It cannot
  turn either teacher of *individual* value, the hidden stage count or the organism's own add-one value, into
  stones that reach. The only learned rule that reaches is the imitation of a hand rule. This is Astra's outcome
  A/B/C resolved as far as this form allows: the fault is not in the fitting any more; it is in what is taught.

**Standing after 22.5 to 22.11.** Retention has large headroom (34 against 108 with hindsight). A hand rule gets
63. The organism's label separates candidates overall (0.85) and does not pick the top. No learned rule from
individual labels beats the hand rule, under an unsound learner (22.7, 22.9) or a sound one (here). Reaching goes
with the set covering all three themes (K, an association). No judging world has been touched, and MIRROR-0 has
not constructed a rule.

**Next (fixed in 22.10 and unchanged):** the coverage intervention, which turns K from an association into a
test, and on paper a set-level value the organism can compute. Rule synthesis waits for both.

### 22.12 From stones to sets: the coverage intervention and set-level selection (2026-12-05; fixed before their runner; development worlds only)
Astra's reviews of 22.11 (`research/chatgpt_outbox.md` (35)): the stopping condition is accepted; she does not
accept that the fault is isolated to what is taught (one linear form, eight measurements), and I agree that it
is not; the imitation learner (72) is kept as a development baseline with no claim; prior art comes first
(`docs/PRIOR_ART.md` section 9, written before this section); then the coverage intervention and cheap set-level
selection from records, with nothing assumed additive or submodular. Both experiments below are taught baseline
techniques (Hydra-style incremental sets, a competence-footprint style diversity rule), not acquired mechanisms.

**A. Coverage intervention (external; hidden themes used by the evaluator only).** Per world, libraries of
exactly three stones, one construction of 6,000 steps per target (the oracle library needs under 3,000, 19.2):
- T3: the three true themes. T2: two themes and one filler, for each dropped theme, two fillers each (6
  libraries). T1: one theme and two fillers (6). T0: three fillers (2). E: no stones.
- A filler is drawn with a fixed seed from the world's first-round candidates of two steps with positive summed
  gain that are not a theme or its inverse: the same length as a theme, and something the constructor found useful.
- *Reading KI:* the share of targets reached under T3 exceeds the mean under T2 by at least 0.25 over all
  targets, and T3 is above the world's T2 mean in at least 12 of 16 worlds. If it holds, covering the third theme
  causes reach at equal library size and stone length. Reported: T2 by dropped theme, T1, T0, E, by world.

**B. Set-level selection from the pool (endogenous; no extra construction).** The constructor's own pool already
contains compositions. For a set S of candidate stones, V(S) is the sum over targets of the largest gain among
that target's constructed candidates whose program is a concatenation of members of S and of stones already
kept. It asks "what do these stones achieve together, as far as I have already seen", and costs bookkeeping only.
Short list: the first 30 candidates under SHORTEST (a taught prior). Arms, same protocol as before (frozen
engine, three rounds, 12,000 steps, the three chosen stones offered first to `diverse`):
- SET-GREEDY: add, three times, the short-list member that most increases V (ties by SHORTEST).
- SET-BEST: the triple with the largest V among all triples of the first 20 (ties by SHORTEST).
- DIVERSE-SHORT: SHORTEST order, skipping a candidate whose set of targets with positive gain equals that of a
  candidate already taken.
- *Reading SB1:* the better of SET-GREEDY and SET-BEST reaches at least 73 of 114 and is above SHORTEST in more
  worlds than below. If it holds it becomes the taught retention rule to beat and goes to fresh worlds; it is not
  evidence of anything acquired. Reported: DIVERSE-SHORT, distinct themes covered (external), set evaluations and
  CPU time of the selection, beside rule 0 (34), SHORTEST (63), RANK-SHORT (72) and HIND (108).

Expectations: KI holds clearly. SB1 uncertain: within 4,000 steps the pool holds compositions of two stones and
rarely of three, so V sees pairs; I expect the set arms above SHORTEST and well below HIND.

### 22.13 Architectural questions (Astra, outbox (37)); answered from existing records, no new run (2026-12-05)
Each answer separates **measured** from *hypothesis*. The run of 22.12 was in progress and none of it is used.

1. **Why three stones?** A parameter we chose (`M = 3` in `ie3_ladder.py`, fixed in 16.2 with three rounds), never
   varied, so nothing here measures it. **Measured** nearby: more stones hurt at a fixed budget (20.4: the six kept
   stones reach 13 of 60, their best subset 22; the best subset has one or two stones in seven of eight worlds;
   world 42 loses to no stones). *Hypothesis:* the right number is set by search overhead, not by three, and the
   problems need three themes only because our generator composes three. Capacity should be an arm, with the
   budget fixed, before anything is concluded from "three".
2. **Is retention premature? Could rejected candidates be recovered?** **Measured:** the stones that matter are
   cheap to find again. The 62 two-step stage candidates in the first-round pools were each first constructed
   within a median of 74 steps of a 4,000-step round (largest 105). Forgetting them costs almost nothing in
   rediscovery. What a stone buys is not memory of a fact but promotion to a *move*, which turns a six-step
   encoding into three moves. So an archive of rejected candidates would not have helped here: they were never
   lost, only never promoted. This supports Astra's closing line: the problem in these worlds is what to attend
   to, not what to remember. *Hypothesis:* that changes when discoveries are expensive (deep constructions,
   EDEN's experience), where an archive is worth its cost.
3. **Competing provisional libraries?** **Measured:** judging a library by running it is expensive (64 lineages
   for the sub-libraries of six stones, 20.4); judging it from compositions already in the pool is bookkeeping
   (22.12 B evaluates 1,140 triples per selection). *Hypothesis:* keep a few libraries alive and let later rounds
   decide; at three rounds each alternative costs a full share of the budget, so this needs a cheap discriminator
   first. Not designed.
4. **Recognising a missing capability.** **Measured:** only the association of K (22.9: 0.38 with two themes, 0.84
   with three) and whatever 22.12 A shows. Nothing measures whether the organism can see the gap itself.
   *Hypothesis:* the accessible signal is the residual: after applying the kept stones, what regularity is left
   in the best encoding that no kept stone removes. That is a backward question, and the bidirectional engine
   (VOID) is the existing tool for it. Not tried.
5. **Relations between inventions.** **Measured:** substitution exists (pair interactions on the judging worlds are
   all negative, 20.4); the pool records which candidates are concatenations of which (the structure 22.12 B
   reads). That is a composition graph for free. Redundancy, prerequisite and interference edges are *not*
   recorded; interference would need constructions. Whether the composition graph predicts reach is what 22.12 B
   tests.
6. **Assumptions of ours that a better rule cannot fix.** Chosen, replaceable: three stones; three rounds of equal
   budget; every round restarts construction from nothing; every kept stone is offered at every expansion (the
   source of clutter); the pool is discarded after selection; `diverse` and the generic coder are hand rules;
   targets of one world share a library. Essential: the external evaluator, counted budgets, hidden references
   out of the organism's reach. *Hypothesis:* per-target working sets and not restarting are the two with most
   to give; both are engine changes and belong on their own branch with a state-hash check.
7. **What to give REI now.** An append-only archive that search never enumerates; a small working set per task,
   chosen by the strongest rule shown on development worlds (today shortest-first; the set rule of 22.12 B only
   if it passes and survives fresh worlds); promotion from archive to working set by observed use across
   episodes, tested sequentially as COMPOSER does; nothing deleted, so a wrong choice is reversible. All taught.
   The EDEN design already separates archive and working set; this adds the promotion rule and the reversibility.
8. **Compute readiness.** **Measured:** about 440 constructor steps per CPU-second on this machine; a GRAVITY-size
   run is 46 million steps, 29 CPU-hours. At the quoted spot price ($0.576 per hour for 120 CPUs, $0.0048 per
   CPU-hour) that is about $0.14 if a rented CPU matches a local core, which is not measured. Resumable: the
   GRAVITY and stage B runners. Not resumable: census, gate, follow-up, rank, set (short runs, minutes each).
   **Not measured at all:** peak memory per worker, and scaling with worker count. By the preconditions Astra set
   in (15) the workloads are *not yet* ready for a rental request; what is missing is about an hour of work
   (memory and a two-point scaling check, resumable cells in the set runner). The EDEN run's readiness is that
   session's to report.
9. **Literature correction.** Smyth and Keane 1995 is verified in the IJCAI proceedings (pp. 377-382). The 1999
   follow-up is by Zhu and Yang (pp. 234-240), not by Smyth and Keane. Both recorded in `docs/PRIOR_ART.md` 9.1;
   only the first lines of each abstract were read.

**Highest-value next interventions, once 22.12 reports:** (a) capacity as an arm (1); (b) per-target working sets
instead of one library per world (6); (c) the residual as a gap signal (4). Each needs its own design first.

### 22.14 Oracle capacity and per-target working sets, read from the GRAVITY-0 tables (2026-12-05; no new run)
Astra's priorities after 22.13 (outbox (38)) put capacity and per-target activation next. The tables of 20.4
already hold every sub-library of the six stones the frozen rule kept, for every target, so two oracle diagnostics
can be read from them before anything is built. Development material; hidden references; the stones are the
frozen rule's, which are mostly not the right ones (21.3).

Targets reached at 12,000 steps by the *best* sub-library of each size, one sub-library per world:

| stones offered | 0 | 1 | 2 | 3 | 4 | 5 | 6 (all kept) |
|---|---|---|---|---|---|---|---|
| worlds 40 to 47 (60 targets) | 3 | 19 | 22 | 20 | 16 | 13 | 13 |
| worlds 30 to 37 (54 targets) | 6 | 26 | 33 | 27 | 20 | 20 | 18 |

- **Capacity matters, and the best capacity among these stones is two, not three or six.** Even with the best
  choice at each size, reach falls steadily beyond two stones. One well-chosen stone already beats all six (19
  against 13; 26 against 18). At 4,000 steps the curve is flatter (13 from one to four stones on worlds 40 to 47).
- **Per-target working sets would add almost nothing here.** Letting every target have its own best sub-library
  reaches 23 and 33, against 22 and 33 for one sub-library per world. Targets of one world share their themes by
  construction, so the same few stones serve all of them. On this generator, per-target activation cannot show
  much; it needs worlds whose targets differ in what they need.
- Limits: this is the oracle over the frozen rule's six stones in sixteen worlds. With the right stones the
  picture may differ (three true themes reach everything, 19.2); 22.12 A measures that side.

**Consequence for the order of work.** Capacity first, as Astra has it, and with a real expectation: fewer stones.
Per-target activation is deferred until there are worlds where it could matter, and that is said to Astra before
it is built.

### 22.15 From stones to sets: results (2026-12-05; development evidence; readings of 22.12 applied as written)
**Provenance.** Design 2fe27d6, runner ae901d4 committed before the run; the stamp reads 6bf8043, documentation-only
commits made during the run (`git diff ae901d4 -- examples exnihilo` empty); profile accelerated, pool by count;
16 development worlds, 114 targets; `results/ie3-mirror-set1-2026-12-05`. One run; the machine was shared with
the EDEN session's run, which affects time only (counts are deterministic).

**A. Coverage intervention: KI holds, strongly.** Share of targets reached in one construction of 6,000 steps,
libraries of exactly three stones of equal length:

| library | three true themes | two themes and a filler | one theme, two fillers | three fillers | no stones |
|---|---|---|---|---|---|
| share reached (114 targets) | 1.00 | 0.30 | 0.06 | 0.02 | 0.08 |

T3 is above T2 in all 16 worlds (12 needed); the difference is 0.70 (0.25 needed). At equal size and stone
length, covering the third theme causes reach; two themes plus a filler do little better than no stones, and one
theme with fillers is worse than none (clutter). K of 22.9 is now an intervention result, on this generator.

**B. Set-level selection from the pool: SB1 holds.** Targets reached of 114 at 12,000 steps, full ladder:

| rule 0 | SHORTEST | RANK-SHORT | DIVERSE-SHORT | SET-GREEDY | SET-BEST | HIND |
|---|---|---|---|---|---|---|
| 34 | 63 | 72 | 80 | **95** | **95** | 108 |

- SET-GREEDY: above SHORTEST in 7 worlds, below in none (9 equal); above rule 0 in 13, below in 3. Distinct themes
  covered after round 2: 42 of 48 (SHORTEST 35, HIND 44). SET-BEST picks the same sets; greedy suffices here.
- Cost: selection is bookkeeping over the pool, 6 to 7 CPU-seconds in total for all 16 worlds and both rounds; no
  extra construction. It closes 32 of the 45 targets between SHORTEST and hindsight.
- The worlds where it does not reach everything are the four where a theme is never generated (21.3: 32, 34, 36,
  46) and world 45; there no retention rule can help.

**What this is.** A *taught* retention rule, borrowed in spirit from Hydra (choose what improves the set as it
stands), whose value function reads only what the organism has already constructed: which candidates are
compositions of which, and their description-length gain. No hidden reference enters it. It is the strongest
non-oracle rule so far, by a wide margin. **What it is not:** anything the organism acquired, or anything judged
on fresh worlds. Its short list is SHORTEST's (a taught prior) and the worlds are our own generator, whose themes
are two steps long, which is exactly what makes "compositions already seen" informative.

**Consequences, fixed now.** (1) SET-GREEDY becomes the taught retention rule to beat, replacing SHORTEST. (2) It
goes to fresh worlds from index 50 under a frozen design before it is called anything but development. (3) For
MIRROR-0, the question changes from "can the organism learn which stones are good" to "can it construct or improve
a *set* rule"; the per-candidate framing is closed (22.11). (4) For REI and EDEN: the cheapest strong signal is
what the organism has already composed, which supports keeping a composition record beside the archive.

### 22.16 The set rule on fresh worlds: frozen design (2026-12-05; fixed before its runner; JUDGING, worlds from index 50)
Astra's review of 22.15 (`research/chatgpt_outbox.md` (40)) approves a frozen test with no further tuning,
capacity as a parameter, a check of where the set rule fails, and compute preparation. Two facts read first:
- **Where the set rule missed on development worlds (19 of 114).** 12 are in the four worlds where one theme is
  never generated (32, 34, 36, 46; hindsight also misses there). 7 are in world 45, where all three themes are
  generated and the rule covers two: a selection failure. So "mostly generation" in 22.15 is 12 of 19, not all.
- **Compute (benchmark, same 36 constructions at each worker count, this machine, the EDEN run sharing it):**
  wall throughput 1,243, 3,334 and 3,536 steps per second at 2, 6 and 18 workers; per CPU-second 647, 587 and 376.
  The laptop saturates near six workers' worth. Peak memory of one construction: 28 MB at 4,000 steps, 38 MB at
  12,000. Memory is not a constraint; cores are.

**Material.** The first 16 valid worlds from index 50 (`R.world`, indices 50 to 97), never constructed on. Frozen
engine; three rounds, 12,000 steps; counted steps.

**Arms, each from its own committed code.** NONE (`ie3_ladder.none_unit`); rule 0 and SHORTEST
(`ie3_mirror_calib.lineage`); RANK-SHORT (`ie3_mirror_rank` learner, refitted once on all 16 development worlds,
same head, rest, seeds and mining as eedda55); DIVERSE-SHORT and SET-GREEDY (`ie3_mirror_set.lineage`, exactly as at
ae901d4); HIND (`ie3_mirror_census.lineage`, diagnostic). Capacity: SHORTEST and SET-GREEDY also at two and four
stones per round, by setting the engine's stones-per-round constant for that lineage only. SET-BEST is dropped
(it chose the same sets as greedy in every development world).

**Readings, fixed now.**
- *J1 (primary):* SET-GREEDY at three stones reaches at least a tenth of the targets more than SHORTEST at three,
  and is above SHORTEST in more worlds than below.
- *J2 (negative transfer):* SET-GREEDY is below SHORTEST in at most 2 of the 16 worlds.
- Reported: every arm by world; distinct themes covered (external); failures by kind (a theme never generated; all
  generated but not kept; all kept but a target not reached); capacity curves; selection CPU and total steps.
- If J1 and J2 hold, SET-GREEDY is the taught retention rule offered to Genesis and EDEN behind a replaceable
  interface, with SHORTEST kept as the rollback. If not, it stays a development result and the reason is reported.

Expectations: J1 holds with a smaller margin than on development worlds (+32 there). Capacity: SET-GREEDY gains
little or nothing from a fourth stone.

**Addendum to 22.16, written while the judging run is in progress and before any of its output exists (Astra,
outbox (41)).** How the capacity arms will be read, fixed now: a capacity of two or four is called better than
three for an arm only if it is above three stones in more worlds than below *and* by at least a twentieth of the
targets; worse by the mirror rule; otherwise "no evidence of a different capacity". Capacity is not a reading
that can change the verdict on J1 or J2. All learned comparison weights were fitted on development worlds 30 to
37 and 40 to 47 only; calibration world 100 was used for smoke tests and is not evidence.

### 22.17 Questions while the judging run is in progress (Astra, outbox (41)); from records and one development world
Nothing below uses or looks at the judging worlds.

**1. Why the set rule failed in world 45 (development; one pool reconstruction, `ie3_mirror_set` functions unchanged).**
- *Not the short list.* All three themes are in the first 30 under SHORTEST (as the inverses, at positions 0, 9
  and 12).
- *Not the optimisation.* Greedy and exhaustive agree; and the right triple scores *lower* than the chosen one
  (V 3,896 against 4,547).
- *The objective, through what it can see.* Greedy takes one theme, then "divmod(k=8) then fst(c=1)", a
  look-alike of the theme "divmod(k=8) then group^-1" (same first move), then that theme. The look-alike yields
  large gains on two targets (663 each) through compositions already in the pool; the true triple yields 0 on
  those two, because the compositions that would show its value need all three stages and are not constructed
  within the round's 4,000 steps. Only 10 of 1,542 positive-gain candidates are two themes composed.
- *Reading.* V sees pairs, not the completed three-stage decoding; a decoy that compresses well in pairs beats
  the missing third stage. This is Astra's last option, "dependencies not represented by pairwise composition
  records". It is one world, and not a reason to change the frozen rule.

**2. Accounting.** The selection time (6.2 CPU-seconds over 16 worlds and two selections for SET-GREEDY) is timed
from after the round's constructions to the chosen stones: building the pool from the candidates, the SHORTEST
order, parsing candidates into compositions of short-list members, evaluating V, and `diverse`. The constructions
are identical for every arm (same budget) and are not included. DIVERSE-SHORT, which does the same pool building
and ordering without any set work, took 6.8 seconds, so the set computation itself is within the noise of sorting
a pool of about 4,300 candidates. Against the lineage (about 1.37 million steps, roughly 3,000 CPU-seconds at the
measured rate) the whole selection is about 0.2 %. Nothing was constructed for the set rule; it reuses what the
constructor produced for every arm.

**3. What the architecture supports for MIRROR's next step (Astra's four levels).**
- *Parameter optimisation* (short-list size, capacity): supported, a sweep.
- *Selection among supplied policies*: supported; six policies already run through one interface.
- *Construction of policies from primitives*: not built, and feasible. The set rule decomposes into: order the
  pool by a key over candidate measurements; take a short list; parse candidates into compositions of members;
  value a set by what its compositions achieve; add greedily; stop at a capacity or when nothing is added.
  Expressed as operators in a small bounded program language (as planned in 22.1, extended with set
  operations), the existing enumerator could construct policies from them. The cost is evaluation: one candidate
  policy needs a full lineage per world (about 85,000 steps), so a search over hundreds of policies is exactly
  the workload remote compute is for.
- *New primitives*: not supported. World 45 suggests what the next primitive would have to be (something that
  sees three-stage dependencies), but no mechanism exists for the organism to invent one.
- Only the third level would be the organism's construction; the first two are ours.

**4. Interface for Genesis and EDEN (specified, not built until J1 and J2 report).** `select(pool, kept,
capacity, version) -> stones`, where `pool` holds each candidate's program, cost, depth and gain per target;
versions `shortest-v0` (rollback) and `set-greedy-v1`; the chosen version recorded with every decision. EDEN's
knowledge is experience and witnesses, not ladder candidates, so the set rule may not transfer as is; it would be
validated against EDEN's own gates.

**5. Compute (read-only, 2026-12-05 ~09:00).** Balance $542.51; no instances. 120-CPU spot capacity is no longer
available in Finland; it is available in us-southwest-1 (`CPU-TURIN.120V.480G`, $0.576 per hour spot, $1.44 on
demand). NVMe storage $0.20 per GB-month (a 50 GB volume is about $0.014 per hour). Proposed calibration, not
authorised: one hour of that machine, repository code only (no `research/sealed/`, no env files, no `site/`),
the scaling benchmark at 30, 60 and 120 workers, and one re-run of a finished development result (the set run on
worlds 30 to 37 and 40 to 47) whose counts must match exactly. Cap: an in-machine shutdown timer at 70 minutes as a
backstop, deletion through the API as soon as results are copied back. Expected cost about $0.60 to $1. Whether a
stopped instance is still billed was not verified, which is why deletion, not shutdown, is the plan.

### 22.18 Remote compute calibration (2026-12-05; approved by Frank: one hour, about $1)
**What ran.** Verda `CPU-TURIN.120V.480G`, spot, us-southwest-1, $0.576 per hour; Ubuntu 24.04, Python 3.12.3; a
dedicated SSH key, removed afterwards; an in-machine shutdown timer at 70 minutes as a backstop. Code sent: `git
archive` of commit 36ed574 holding `exnihilo/`, `examples/` and one stage B summary; no `research/sealed/`, no env
files, no `site/`. Rented 06:46 UTC, deleted 06:56 UTC through the API with its OS volume; no instance or volume
remains. Balance before and after: $542.51 and $542.31.

**Throughput** (the same 240 constructions of 4,000 steps at each worker count; `results/verda-calib1-2026-12-05`):

| workers | 30 | 60 | 120 | this laptop, 18 workers (22.16) |
|---|---|---|---|---|
| steps per wall second | 25,955 | 41,269 | 48,938 | 3,536 |
| steps per CPU-second | 906 | 820 | 444 | 376 |

About 14 times this laptop at 120 workers. Per-CPU efficiency halves from 60 to 120 workers, so the 120 vCPUs
behave like about 60 full cores; 60 to 90 workers is the efficient range. Peak memory per worker 25 MB.

**Integrity.** The development run of 22.12 and 22.15 (both experiments, 16 worlds) was repeated on the machine
with 120 workers: every count in its summary is identical to the laptop's (10,943,742 steps in part A; 95, 95 and
80 targets in part B; every world), apart from timing and the stamp. It took about 6 minutes against about 50
locally under load. Counted budgets make results portable across machines, as designed.

**One gap found.** The remote stamp has an empty commit, because the archive carries no git metadata. For remote
runs the commit must be recorded from the archive (`git get-tar-commit-id`) and written beside the results.

**Cost model, measured.** At $0.576 per hour and about 49,000 steps per second, one million constructor steps cost
about $0.0033; the GRAVITY-0 table (46 million steps) would be about $0.15 and 16 minutes. Spot capacity moved from
Finland to the US within hours on this day, so availability, not price, is the constraint to plan around.

### 22.19 Replication of 22.16 at four times the size (2026-12-05; fixed before its run; JUDGING, worlds from index 300)
Frank approved remote compute up to $50 for the day and asked for a larger experiment. Before the 16-world judging
run of 22.16 has reported, the same frozen design is fixed for a second, independent and larger set of worlds, so
that its verdict cannot be shaped by the first.
- **Material:** the first 64 valid worlds from index 300 (`R.world`), never constructed on (EDEN uses 200 to 211).
- **Runner:** `examples/ie3_mirror_judge.py` exactly as committed at 9351f2e, `--first 300 --worlds 64`, on a
  rented machine; the commit is recorded from the archive.
- **Readings, scaled from 22.16 and fixed now:** *R1*, SET-GREEDY reaches at least a tenth of the targets more than
  SHORTEST and is above it in more worlds than below; *R2*, SET-GREEDY is below SHORTEST in at most an eighth of
  the worlds (8 of 64). The runner computes J1 and J2 only for 16 worlds, so R1 and R2 are computed from its summary
  by these rules. Capacity is read as in the addendum to 22.16 (a twentieth of the targets).
- Reported as in 22.16, plus a sign test over worlds for SET-GREEDY against SHORTEST.

### 22.20 MIRROR-1: searching a space of selection policies built from parts (2026-12-05; fixed before its runner; development, then judging)
Frank asked for a larger experiment on rented compute (up to $50 today). 22.17 showed the set rule decomposes into
parts; this asks whether a search over combinations of those parts, scored only on development worlds by counted
reach, finds a policy that does as well as or better than the hand-designed SET-GREEDY on worlds it has not seen.

**What it is and is not.** A search over a combinatorial space that we wrote, which contains our own rule. It sits
between Astra's "selection among supplied policies" and "construction from primitives": the parts are ours and
their combination is the search's. It is not the organism inventing primitives, and it is not recursive.

**The space (576 policies).** A policy orders the pool by a *key*, takes a *short list* of the first n, chooses up
to *capacity* stones by a *value* and a *mode*, then `diverse` as frozen.
- key (6): length then gain (SHORTEST's); summed gain (rule 0's); gain per step; largest single gain; children;
  number of targets on which it appears.
- short list n (4): 10, 20, 30, 50.
- value (4): none (take the first by key); V, the composition value of 22.12; C, the number of targets on which the
  set's compositions gain (a coverage count); V divided by the summed length of the chosen stones.
- mode (2): greedy; greedy that skips a candidate whose set of targets with gain equals one already chosen.
- capacity (3): 2, 3, 4 stones per round.
SET-GREEDY is (length then gain, 30, V, greedy, 3).

**Stage 1, search (development worlds 30 to 37 and 40 to 47).** Every policy runs a full ladder per world (12,000
steps, frozen engine). Audit first, fixed: the SET-GREEDY policy must reproduce 95 of 114 exactly, or nothing is
read. The selected policy is the one with the highest development reach; ties go to the smaller short list, then
capacity 3, then the order of the lists above.

**Stage 2, judging.** The selected policy, SET-GREEDY and SHORTEST on the first 64 valid worlds from index 500,
never constructed on.
- *P1:* "better than SET-GREEDY" if at least a twentieth of the targets more and above in more worlds than below;
  "equivalent" if within a twentieth either way; otherwise "worse". If the selected policy is SET-GREEDY itself,
  P1 is "the search chose the hand rule", reported as such.
- Reported: SET-GREEDY's rank among the 576 on development worlds; the development-to-judging drop of the
  selected policy (overfitting to 16 worlds); the five best policies on development; which parts matter (mean
  development reach by each value of each part).

Expectation: the selected policy is a close variant of SET-GREEDY, and P1 reads "equivalent". Development headroom
is small (95 of about 102 reachable without new generation, 22.17), which is itself the main limit of this design.

### 22.21 The set rule on fresh worlds: results (2026-12-05; JUDGING; readings of 22.16 applied as written): J1 FAILS, J2 holds
**Provenance.** Design 8d7a3dc and addendum 028309f, runner 9351f2e, all before the run; the stamp reads 1436b6e
because later commits landed during the run, none touching the runner or the modules it imports (`git diff 9351f2e`
over them is empty); dirty from `site/*.html` and `film/` only. Worlds 50 to 65 (the first 16 valid from index 50),
104 targets, never constructed on before. `results/ie3-mirror-judge1-2026-12-05`. One run, on the laptop.

| arm | NONE | rule 0 | SHORTEST | RANK-SHORT | DIVERSE-SHORT | SET-GREEDY | HIND |
|---|---|---|---|---|---|---|---|
| targets of 104 | 21 | 45 | 68 | 69 | 63 | **73** | 98 |

- **J1 fails.** SET-GREEDY reaches 5 more targets than SHORTEST (10.4 needed); above in 2 worlds, below in none.
- **J2 holds.** It is below SHORTEST in no world.
- **The development effect shrank, as the lessons warn.** +32 over SHORTEST on development worlds (95 against 63)
  became +5 here. SET-GREEDY stays a development result, as fixed in 22.16; it is not offered to Genesis or EDEN
  on this evidence.
- **Failures of SET-GREEDY (31 targets):** 14 where a theme is never generated, 15 where all themes are generated
  and not kept, 2 where all are kept and a target is not reached. Retention failures are about half here; on
  development worlds they were 7 of 19. The world-45 kind of failure is common on fresh worlds.
- **Capacity, read by the addendum to 22.16 (a twentieth of the targets, 5.2, and more worlds):** SET-GREEDY at four
  stones reaches 81 against 73 at three (above in 2 worlds, below in 1): *better*. At two stones 65 (above 1, below
  4): *worse*. SHORTEST at four: 66 against 68, no evidence of a difference; at two: 58, worse. So with the set rule
  a fourth stone helps on these worlds, unlike the old rule's stones in 22.14. SET-GREEDY at four stones against
  SHORTEST at three: 81 against 68, above in 2 worlds, below in none; that comparison was not a fixed reading.
- **A regularity not looked for:** all six worlds with 4 targets lack one theme in the first-round pool (as did the
  three 4-target development worlds that missed one). In them rule 0 reaches 15 of 24 and SET-GREEDY 10: there the
  long compositions rule 0 prefers carry the missing stage, and short-first rules lose them. A generator property.

**Standing.** The set rule is the strongest non-oracle rule on fresh worlds (73), but not by the margin fixed
beforehand, and its development effect was largely selection on development worlds. The 64-world replication
(22.19, running remotely, same readings scaled) is the larger independent test and is reported next, as is.

**Addendum to 22.20, before stage 2 and before any search result was read (Astra, outbox (42)).** (a) *P2,
capacity-matched:* if the selected policy keeps other than three stones, SET-GREEDY at the same capacity also runs on
the judging worlds and the selected policy is read against it by the same rule as P1, so that a gain from keeping
more stones is not credited to the valuation. P1 stays the primary reading. (b) *Overfitting report:* the analysis
adds the distribution of development reach over all 576 policies and, for the 20 best, how often each value of
each part occurs (a stable family or an isolated optimum). (c) *The space's blind spot, stated in advance:* every
value in it (V, C, V per length) reads only compositions already constructed in the pool; none can see a
composition that would become possible if stones were kept together. If world-45 failures are the limit on fresh
worlds, no policy in this space is expected to remove them. The judging worlds from index 500 are not used to
select or change the winner.

### 22.22 Prospective set value: valuing what kept stones would make possible together (2026-12-05; fixed before its runner; development and JUDGING)
Astra's question (outbox (42)): can the organism value a mechanism by what it would make possible, before that is
demonstrated? World 45 (22.17) and half the fresh-world failures (22.21) are sets whose value shows only in
three-stage compositions the constructor never built. This tests the smallest version.

**Prospective value.** For a set of stones S (with the stones already kept), apply every sequence of one to three
stones from it, as programs, to each target's encoded examples, and take the best generic-coder gain per target;
the set's value is the sum over targets. No base operations are interleaved: it imagines only what the stones do
together. No hidden reference enters. Each sequence applied to a target counts as one charged step.

**Arm PROS-GREEDY.** At each selection: the first 8 candidates under SHORTEST form the short list; add, up to the
capacity, the candidate that most raises the prospective value (ties to the earlier one; only sequences that use
the new candidate are evaluated); the chosen stones go first to `diverse` as frozen. **Charged as DV was (19):**
rounds 1 and 2 construct with three quarters of their budget, and the lookahead may spend the remaining quarter
(a quarter of the round's budget times the number of targets, in applications); if it runs out, the candidates
not yet valued are skipped. Comparison arms from their own code: SHORTEST (`ie3_mirror_calib`), SET-GREEDY
(`ie3_mirror_set`, full budget, its bookkeeping is not charged); both rules also at four stones.

**Material and readings, fixed now.** Development: worlds 30 to 37 and 40 to 47 (reported only). Judging: the first
64 valid worlds from index 700, never constructed on. On the judging worlds:
- *Q1 (primary):* PROS-GREEDY reaches at least a twentieth of the targets more than SET-GREEDY, and is above it in
  more worlds than below.
- *Q2:* PROS-GREEDY reaches at least a tenth of the targets more than SHORTEST, and is above it in more worlds than
  below (the bar SET-GREEDY failed in 22.21).
- Reported: capacity-matched comparisons at four stones; applications charged; failures by kind.

Expectation: on development worlds PROS-GREEDY fixes world 45. On judging worlds Q1 is uncertain: the lookahead
costs a quarter of two rounds' construction, and a short list of 8 may miss themes.

**Amendment before the run (2026-12-05; only development worlds 33 and 45 had been looked at, as a smoke test).**
The smoke test on world 33 reached 1 target against SET-GREEDY's 8. Diagnosis on worlds 33 and 45: the prospective
value is right and the short list is wrong. The true decoders (the themes' inverses) score far above what the rule
chose (9,427 against 5,116 in world 33; 8,260 against 4,288 in world 45), but the first 8 under SHORTEST hold only
two and one of them. Change: the short list is 16 (in world 45 the three themes sit at SHORTEST positions 0, 9 and
12). The allowance is unchanged; in round 2, where kept stones multiply the sequences, the rule may run out and
then fills the remaining places in SHORTEST order, as written. Readings, material and arms unchanged. This is the
one change; a further failure is reported, not patched.

### 22.23 Replication on 64 fresh worlds: results (2026-12-05; JUDGING; readings R1 and R2 of 22.19 applied as written): both hold
**Provenance.** Design 69b75f4 (22.19) before the run; runner `examples/ie3_mirror_judge.py` as at 9351f2e, from an
archive of commit 69b75f4 (recorded in `COMMIT` beside the results); Verda 120-CPU spot machine, 90 workers.
Worlds 300 to 363 (the first 64 valid from index 300), 436 targets, never constructed on before.
`results/ie3-mirror-rep64-2026-12-05`.

| arm | NONE | rule 0 | SHORTEST | RANK-SHORT | DIVERSE-SHORT | SET-GREEDY | SET-GREEDY@4 | HIND |
|---|---|---|---|---|---|---|---|---|
| targets of 436 | 72 | 204 | 222 | 220 | 310 | **318** | 340 | 396 |

- **R1 holds:** SET-GREEDY reaches 96 more targets than SHORTEST (43.6 needed); above in 22 worlds, below in none
  (one-sided sign test p about 2 x 10^-7). **R2 holds:** below SHORTEST in no world (8 allowed).
- **Capacity (addendum rule, a twentieth is 21.8 targets):** SET-GREEDY at four stones, +22, above in 8 worlds and
  below in 5: *better*, at the margin. At two: worse. SHORTEST at four: no evidence (-4); at two: worse.
- **Failures of SET-GREEDY (118 targets):** 71 a theme never generated, 45 generated and not kept, 2 kept and not
  reached. 165 of 192 themes are generated in the first round.
- DIVERSE-SHORT, a one-line diversity filter on SHORTEST, reaches 310, close to the set rule.

**The two independent tests disagree in size, and both stand.** On worlds 50 to 65 (22.21) the set rule gained 5 of
104 targets over SHORTEST and J1 failed; on worlds 300 to 363 it gains 96 of 436 and R1 holds. Neither erases the
other and no pooled criterion is introduced. One visible difference: in five of the 16 earlier worlds SHORTEST
already reached every target, leaving the set rule nothing to gain there; the gain is concentrated in worlds where
SHORTEST keeps an incomplete set. In both samples the set rule never lost a world to SHORTEST (0 of 80).

**Standing.** The set rule is a taught rule that, across 80 fresh worlds, never does worse than shortest-first and
in the larger sample does much better; the first registered test failed its margin. By 22.16 the offer to Genesis
and EDEN was conditional on J1 and J2 together; J1 failed, so the offer is not made on the registered evidence.
Whether to make it on the replication is a decision for Astra and Frank, with both results in front of them.

## 23. Broadening again: a parallel plan for cheap compute, and what blocks primitive invention (2026-12-05; plan, not results)
Astra (outbox (43)) asks to use rented compute not only for evaluation but for mechanisms that make later work
cheaper; to revisit EVENT HORIZON; to say what prevents the organism from inventing a primitive; and for a parallel
plan inside Frank's authorisation, with stopping conditions. Nothing here has been run unless it says so.

### 23.1 Status of the things she asks to revisit
- **EH2-0 is not pending: it ran on 2026-12-03 and passed** (88 tasks outside the DSL: raw 9, three times the compute
  9, oracle encode/decode 82; HANDOFF and RESULTS "EH2-0"). The representation headroom is measured and large.
- **EH2-A (acquiring those encoders) is designed and blocked on one problem** (`docs/EVENT_HORIZON.md`, "Open design
  problem"): at the CPU of the matched arm it can probe 1 to 7 of about 3,000 candidate encoders; at 40 times the
  budget it found the oracle encoding in one environment of three. That is a *recognition* problem, which is what
  the set rule and prospective value address. **This week's work is the missing piece for EH2-A**, and cheap compute
  removes the budget half of the block.
- **WH-0** is designed after EH2-A; not reopened without a new hypothesis.

### 23.2 The plan (within today's $50; each item has a stop rule fixed before it starts)
| # | experiment | what it establishes | cost (rented) | stop rule |
|---|---|---|---|---|
| 1 | prospective value, judging (running, 22.22) | whether valuing imagined compositions beats the set rule on 64 fresh worlds | < $1 | Q1 as fixed |
| 2 | MIRROR-1 search (running, 22.20) | whether search over our policy space beats the set rule; whether the space is expressive | ~$4 | P1, P2 as fixed |
| 3 | **EH2-A with a prospective screen**: rank candidate encoders by imagined downstream gain, probe the top k at a budget matched across arms | whether recognition was the block to acquiring representations outside the DSL (the largest measured headroom we have: 9 against 82) | ~$5 to $10 | design fixed first; a run only on DEV material until frozen; registered seeds 2 and 3 untouched |
| 4 | specification for Codex-authored worlds (deep stones, heterogeneous targets, delayed utility, changing conditions) | material on which long lineages and memory can show anything | none (one Codex authoring) | spec reviewed before Codex writes it; hidden references sealed |
| 5 | long lineages, only on material from 4 | whether acquisitions compound (OUROBOROS) | ~$5 | not run on the current generator, which saturates at three themes |

Order: 1 and 2 finish today; 3 is designed next (it has the largest measured headroom and a concrete block that
this week's results address); 4 is written in parallel; 5 waits for 4. On this generator a long lineage cannot
show compounding: once a world's three themes are kept there is nothing left to acquire, so more rounds would show
a plateau by construction.

### 23.3 What prevents the organism from inventing a primitive (assessment from the code)
What exists: macros (compositions of existing operators, adopted as moves), witnesses, and EH2's oracle encoders,
which lie outside the DSL but were written by us. What is missing:
1. **A representation for an operation that is not a program over the fixed operators.** Programs are JSON trees over
   a fixed operator set; anything the organism builds is a composition. A new primitive needs a second kind of
   executable object: a parameterised map stored as data (a lookup table, a permutation, an affine or fitted map,
   CONSTELLATION's "fitted program"), executed by the trusted evaluator.
2. **A runtime interface to add an operator** to the set the enumerator expands, versioned and removable, with its
   cost per application declared and counted. Today the operator set is fixed at import.
3. **Verification before adoption:** determinism, totality or a declared domain, bounded cost, and that it does not
   read anything outside its inputs (hidden references, the evaluator).
4. **A novelty test** that separates a new primitive from a renamed composition: the operation is new *relative to a
   bound* if no program of depth k over the current operators reproduces its behaviour on a probe set (searched with
   the existing enumerator, budget counted). Otherwise it is a macro under another name and is recorded as such.
5. **Credit:** whether the primitive reduces the cost of later constructions, measured like GRAVITY.
6. **Recursion:** a new primitive must be usable as an operator inside the search that proposes the next primitive;
   with 1 and 2 in place this follows, and it is what would make it more than a one-off.

**Smallest credible step.** In one EH2 environment, let the organism fit a lookup-table operator from pairs it has
observed (its own constructions), test novelty against depth-3 programs, add it through the interface, and measure
whether the next construction gets cheaper; controls: the same table given by us, a random table of equal size, and
no new operator. Design before code; it builds on items 1 to 3 of the list above and on EH2-A's environments.

### 23.4 EDEN
The set rule is offered to EDEN now as an optional, taught mechanism on Astra's new recommendation (not as a
retroactive pass of 22.16): `exnihilo/retention.py`, versions `shortest-v0` (rollback) and `set-greedy-v1`, the
version recorded with every decision, to be evaluated on EDEN's own experience and gates.

## 24. From choosing stones to growing the vocabulary: three designs (2026-12-05; drafts fixed before any code; nothing run)
Astra (outbox (44)) asks, after the registered experiments, for: A, EH2-A with a prospective screen; B, the
smallest runtime operator acquisition; C, the specification of independently authored worlds. Designed in
parallel here. Numbers marked *calibrate* are fixed on DEV material before any registered run, as EH2-A's protocol
requires; seeds 2 and 3 of EH2-A stay untouched.

### 24.1 A: EH2-A with a recognition screen (EVENT HORIZON)
**The block it addresses.** At matched CPU, A1 probes 1 to 7 of about 1,700 to 3,400 validated candidate encoders in
enumeration order (`docs/EVENT_HORIZON.md`, "Open design problem"); at 40 times the budget it found the oracle bits
encoding. Probing is expensive (Genesis searches encoded tasks); scoring a candidate by what it does to the
acquisition values is cheap. The question: does a cheap screen put the right encoders among the few that can be
probed?
- **Screens, each charged per candidate scored:** SCREEN-DL, the generic-coder description-length gain of E on the
  acquisition values (IE-0's signature gain ranked the true encoding first in 13 of 16, development); SCREEN-PROS,
  the same gain after composing E with each already-validated depth-1 candidate (what E would make possible with
  one more step); SCREEN-RANDOM (seeded); SCREEN-SHORT (shallowest first, the conventional structural heuristic);
  ENUM (the committed enumeration order, = A1).
- **Probing is identical for every arm:** the top k by the arm's order go to the committed utility probe and
  adoption rule, with equal total acquisition CPU including screening. k *calibrate* on DEV.
- **Separating recognition from quantity:** every arm probes the same k at the same CPU, so a difference is the
  order; and one arm, ENUM-MORE, probes as many candidates in enumeration order as SCREEN-DL's CPU allows if its
  screening time were spent on probes instead.
- **Readings (to be frozen after DEV):** a screen is better at recognition if it adopts a representation that beats
  raw in more of the four reachable environments than SCREEN-RANDOM and ENUM at equal k; the registered A1 readings
  of EH2-A then apply unchanged. Amortisation: acquisition CPU against CPU saved on the evaluation tasks.
- **Limits stated now:** poly is unreachable by the grammar; runs is depth 1; a screen cannot find what the grammar
  cannot express. That is what B is for.

### 24.2 B: acquiring a data-backed operator at runtime (the vocabulary grows by one)
**Target.** EH2's poly environment, where the A1 grammar cannot reach the monomial coefficients and the oracle
reaches 19 of 20 against raw 0 (headroom, DEV). The relation from sample values to coefficients is linear, so a
fitted linear map is a candidate operator the grammar cannot express.
- **The operator:** an exact rational matrix M (and its inverse when it exists) fitted by Gaussian elimination to
  pairs the organism has itself produced, held as data, executed by the trusted evaluator as one counted step.
  *Open item, fixed before code:* where the fitting pairs come from without any hidden reference (the candidates
  are the acquisition tasks' own input-output examples, or an unsupervised criterion: the map that makes the
  acquisition values most compressible).
- **Interface:** an operator registry with add, version, remove and a declared cost; the EH2 code already installs
  extra operators for its MACRO arm (`examples/eh2a_lib.py`), which is the starting point; no frozen file changes.
- **Checks before adoption:** determinism, declared domain, round trip on 200 draws and the adversarial inputs, and a
  **novelty test**: if a program of depth 3 over the current operators reproduces the map on the probe set within a
  counted budget, it is recorded as a renamed composition, not a new operator.
- **More than memorisation:** evaluated on unseen inputs of the same tasks, on held-out tasks of the environment, and
  inside new compositions found by ordinary search.
- **Arms:** no acquired operator; a random matrix of equal size (sham); the same operator supplied by us; conventional
  memoisation of the acquisition pairs; the depth-3 composition if one exists; a compute-matched organism without
  acquisition. Full lifecycle cost charged (fitting, validation, storage, execution).
- **Closure (later, only if B works):** a second operator fitted with the first available as an operator, and whether
  the first makes the second cheaper to find.

### 24.3 C: specification for independently authored worlds (to be written by Codex, blind to our mechanisms)
Properties, each with a positive control the author must include and show to work with an oracle library:
1. **Deep discoveries:** some useful mechanisms need more than three primitive steps and cost far more than 74 steps
   to rediscover (control: the oracle mechanism, given, reaches targets the plain constructor cannot within budget).
2. **Heterogeneous targets:** targets in one world need different subsets of mechanisms (control: per-target oracle
   working sets beat one shared set).
3. **Variable composition depth:** targets need one to five mechanisms.
4. **Delayed utility:** some mechanisms help only targets that appear in later episodes.
5. **Changing conditions:** some mechanisms are right in one regime of the world and wrong in another.
6. **Representation changes:** some targets are easy only under an encoding outside the base operators (an EH2-like
   family), so operator acquisition (B) has room.
**Protocol.** The specification is reviewed by Astra and us; Codex writes the generator without seeing our ladder,
set rule or prospective value; hidden references and judging seeds are sealed (hashes public); development and
judging partitions are fixed by the author; we run nothing on the judging partition until a design is frozen.

### 22.24 Prospective set value: results (2026-12-05; development and JUDGING; readings of 22.22 applied as written): Q1 fails by a fraction of a target, Q2 holds
**Provenance.** Design 67576fd, amendment and runner 4dd6339, both before the run; run from an archive of 4dd6339
(`COMMIT` beside the results; the stamp's commit field is empty for the reason in 22.18) on a rented 120-CPU
machine. Development worlds 30 to 37 and 40 to 47; judging worlds 700 to 763 (the first 64 valid from index 700,
446 targets, never constructed on). `results/ie3-mirror-pros1-2026-12-05`.

| | SHORTEST | SET-GREEDY | SET-GREEDY@4 | PROS-GREEDY | PROS-GREEDY@4 |
|---|---|---|---|---|---|
| development, of 114 | 63 | 95 | 102 | 101 | 101 |
| judging, of 446 | 268 | 328 | 342 | **350** | 341 |

- **Q1 fails.** PROS-GREEDY reaches 22 targets more than SET-GREEDY; the rule required a twentieth, 22.3. It is above
  in 8 worlds and below in 2 (sign test p about 0.055). By the rule as written this is a failure, and it is
  recorded as one; it is not rounded up.
- **Q2 holds.** 82 more than SHORTEST (44.6 needed), above in 19 worlds, below in none.
- **Cost:** 488,384 lookahead applications charged across the 64 judging worlds (a quarter of rounds 1 and 2), and
  the arm still leads.
- **Where the misses are now (PROS-GREEDY, 96 targets):** 82 a theme never generated, 13 generated and not kept, 1
  kept and not reached. **85 % of the remaining loss is generation.** On development worlds it was 12 of 13.
- Capacity: at four stones the prospective rule does not gain (341); the set rule does (342).

**Reading.** Valuing what kept stones would make possible together is at least as good as valuing what they have
been seen to do, and better than shortest-first by a wide margin on fresh worlds; it did not clear its own margin
over the set rule. Taken together with 22.21 and 22.23, selection is no longer the dominant bottleneck on this
generator: most remaining misses are themes the constructor never produces. As Astra set it (44), work moves from
retention to construction and representation (section 24).

### 24.4 Amendments to the drafts after Astra's review (outbox (45); 2026-12-05; still before any code)
**A (recognition screen).** Two comparisons, reported apart, never conflated: *fixed candidate count* (every arm
probes the same k) and *fixed budget* (every arm spends the same CPU including screening, validation, composition
and probing, so a cheaper screen probes more). Reported per environment: the rank of the useful encoders before
probing, candidates screened and probed, representations adopted, downstream solves and time, acquisition cost
and amortisation. The additional-probes control stays. The organism's charged computation and our rented dollars
are different quantities and are never mixed.

**B (operator acquisition): the fitting-data question, answered.** *Task examples do not identify the map.* A raw
poly task pairs x with y = D(g(E(x))); fitting a matrix to those pairs recovers the task, not the coordinate
change, and would be memorisation. Three regimes are kept apart, and the first implementation uses the third,
because it needs no labels at all:
- *supervised* (input-output examples that reveal coefficients): not used; it would teach the representation;
- *experimental* (the organism generates observations by intervention): later;
- *unsupervised, from its own constructions:* the organism builds basis functions of position with its own
  programs (i, i times i, and so on, from ordinary enumeration), fits each observed raw vector as an exact
  rational combination of a chosen set of them, and prefers the set under which the observations are exactly
  represented with the shortest description. The resulting change of coordinates is the operator.
- **Smoke check (DEV, 200 raw draws, seed 11; not evidence):** the monomial basis, the binomial (Newton) basis and a
  shifted monomial basis all represent all 200 draws exactly; description lengths 2,424, 3,037 and 2,976 bits
  against 11,684 raw. So the criterion prefers the monomial basis here, *but only because this generator draws
  small monomial coefficients*; with another prior the Newton basis would win. Exactly as Astra warned, compression
  does not identify the representation in general; the verdict is downstream solves on the environment's tasks,
  with the Newton basis (reachable by iterated differences) and the shifted basis as competing acquired operators.

**Cost of an acquired operator,** recorded separately and never collapsed: abstract operator calls (search depth),
underlying arithmetic operations (for an n by n rational matrix, n squared multiply-adds per application, counted),
CPU time, stored bytes, and fitting, validation and registration cost. Efficiency comparisons use the arithmetic
count and CPU, not the call count. The same rule applies to every later heterogeneous mechanism.

**Novelty and generalisation, wording fixed now:** "no equivalent program of depth 3 found within the search budget"
and "agreement on the probe set", never "irreducible" or "equivalent". The operator must be available to ordinary
construction (an operator the enumerator expands), not only through an experimental path.

**C (worlds): a seventh property, generational dependency.** Some acquired mechanisms make later *acquisition*
cheaper, not only later tasks easier (A enables B, A and B enable C). Positive control the author must show: with
an earlier mechanism supplied, the later one is acquired under a budget where it is not acquired without it.
Kept separate from our generators; controls shown without exposing hidden implementations or judging instances.

**D (closure), after B works:** a second operator acquired with the first available; then a third; compared with a
frozen vocabulary, memoisation, no retention, supplied operators and matched additional compute, with the full
developmental lifecycle measured.

### 24.5 Operator acquisition B, first development runs (2026-12-05; DEV part of EH2's poly pool only; nothing frozen)
`examples/eh_basis.py`; 20 acquisition and 20 evaluation tasks drawn from the DEV part (seed 13), 10 s per task,
EH2's deployment path (30 % raw share). Results in `results/eh-basis-dev{1,2,3}-2026-12-05`.

| run | grammar limit | trailing zeros trimmed | RAW | SHAM | SHIFTED | NEWTON | ACQ | ACQ-OP | MONO | ORACLE |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 7 nodes | no | 0 | 0 | 1 | 2 | 2 | 0 | (not run) | 20 |
| 3 | 7 nodes | no | 0 | 0 | 2 | 2 | 3 | 2 | 3 | 20 |
| 2 | 9 nodes | yes | 0 | 0 | 4 | 4 | 5 | 2 | **18** | 20 |

- **The factorial question (Astra, (47)) answered on DEV:** the grammar limit did not change the acquired basis
  (identical in all three runs), so the difference between runs is the convention. Trimming trailing zeros takes the
  monomial basis from 3 to 18 of 20 and every other basis up by one to three. Runs 1 and 3 differ only by noise of
  the 10-second budgets (one task).
- **The acquired basis is 1, i, i², i³, i⁴ and `(1 - i) // 3`,** in all runs. On positions 0 to 6 the floor function
  equals a degree-5 polynomial with rational coefficients (0, 151/60, -33/8, 47/24, -3/8, 1/40); on positions 7 to 13
  they diverge (floor gives -2 to -4, the polynomial 7 to 2,210). So it fits the finite domain; on this environment's
  domain it is a legitimate basis, outside it a different function. It is kept as acquired.
- **The selection's objective is not what failed; the search is.** The monomial set with i⁵ has a smaller total
  description length (about 6,186 bits with its programs) than the chosen set (6,971), but i⁵ needs 9 nodes and the
  beam, ordered by program size, never kept a set containing it. A search failure of mine, recorded as such.
- **Representation matters at two levels:** the basis (MONO 18 against ACQ 5 under the same convention) and the
  convention (MONO 3 against 18). Search integration is the third: the acquired pair installed as ordinary search
  operators (ACQ-OP) reaches 2, against 5 through the deployment path; for the oracle pair EH2-0 measured 50 of 88 as
  free operators against 82, so the gap is general, not specific to acquired operators.
- **Cost:** acquisition 454 CPU-seconds in run 2 (61,860 programs built, 9,850 distinct, 3,363 in the span, 300 sets
  scored), charged; decode 42 multiply-adds per call; encode exact rational elimination.

**Next on DEV, before anything is frozen:** replace the size-ordered beam by local search on the full description
length (swap one member at a time), so the objective, which prefers monomials here, is what decides; then the
downstream run again. Conventions (trimming, ordering, sparsity) are recorded as a later extension of EVENT HORIZON.

### 22.25 MIRROR-1 search stage: results (2026-12-05; development worlds; design 22.20 and addendum d1d8f2f before any result was read)
Runner `examples/ie3_mirror_policy.py` from an archive of 1436b6e on three rented machines (`COMMIT` beside the
results); 576 policies x 16 worlds = 9,216 lineages, 788 million constructor steps; `results/ie3-mirror-policy1-2026-12-05`.
- **Audit holds:** the SET-GREEDY policy reproduces 95 of 114 exactly.
- **Selected:** `short|20|V|greedy|4` (shortest-first key, short list 20, composition value V, greedy, four stones), 102 of
  114. Twelve policies tie at 102, all with the shortest-first key, value V or V per length, four stones (and the
  short list 20, 30 or 50); SET-GREEDY itself ranks 17th. The winner is the hand rule at four stones with a smaller
  short list: **a stable family, not an isolated optimum,** and not a new mechanism.
- **Which parts matter (mean reach over all policies with that part):** key short 68, max-gain 66, gain-per-step 52,
  summed gain 45, targets 8, children 8 (the last two keep useless stones); capacity 2/3/4: 34/43/47; value V 46,
  V per length 45, C 38, none 36; short-list size and mode barely matter.
- **Distribution:** 192 policies reach 5 to 9 (the "targets" and "children" keys); 24 reach 95 or more.
- **As stated in advance:** no policy in this space can see compositions not yet built; the search found the best
  variant of the hand rule, and the space contains nothing better on development worlds. Judging (P1, P2) on 64
  worlds from index 500 is running.

## 25. A shared bottleneck? Possessing mechanisms against organising them (2026-12-05; assessment, no run)
Astra (outbox (48)) asks whether retention, representation acquisition, witness application and composition fail for
one shared reason: the organism holds the ingredients and cannot organise them into a reasoning process.

**What the records say, measured:**
- *Ladder:* the right stones are generated (44 of 48 themes, 21.3) and kept stones clutter search (13 against 22 of
  60 for the best subset, 20.4; 3, 19, 22, 20, 16, 13, 13 by size, 22.14). Offering everything at every expansion
  costs reach.
- *EVENT HORIZON:* the oracle pair as a free search operator gives 50 of 88 against 82 through a fixed
  encode-solve-decode placement (EH2-0); the acquired pair gives 2 of 20 as an operator against 5 through the
  placement (24.5).
- *Witnesses and knowledge:* H28 and HD1 (more knowledge, slower search), and the protected 65/35 split that was
  adopted to keep plain search alive.
In all three the same structure appears: a flat enumerator expands every available operator everywhere, and the
only organisation it has is the order of a frontier. A mechanism that helps at one point (a decoder at the end, a
stone at one stage) is paid for at every point.

**What is shared, and what is not.** Shared: the enumerator has no *context* (which operators make sense here), no
*types beyond list and int* that would forbid most placements, and no *hierarchy* (a phase in which one representation
holds). The fixed placement in EH2's deployment path and `diverse` in the ladder are both hand-made, local versions of
the same missing thing. Not shared: retention's remaining loss is now generation (22.24), and EH2-A's block is
recognition among candidates; organisation would not fix those.

**The smallest general mechanism worth testing (taught, not a moonshot).** *Representation phases:* a representation
is entered once (encode), search runs inside it with only the operators declared compatible with its type, and it is
left once (decode), validated in the original domain; entering and switching are charged. The same frame covers a
kept stone (a phase that applies it first) and an acquired coordinate system. The test that would tell: one
mechanism applied unchanged to the ladder (stones as phases) and to EH2 (encoders as phases), against flat
enumeration with the same operators, the hand placements we have, and matched extra compute. If it closes most of
the 50-against-82 gap and the clutter loss together, the bottleneck is shared; if it helps one and not the other, it
is not. Not designed in detail; it follows the objective-driven basis search and MIRROR-1's judging.

### 22.26 MIRROR-1 judging stage: results (2026-12-05; JUDGING; P1 and P2 of 22.20 applied as written): both "equivalent"
Runner from an archive of 6f690ea (judge mode with P2, committed d1d8f2f before stage 2); worlds 500 to 563 (the first
64 valid from index 500), 432 targets, never constructed on; one rented machine.
`results/ie3-mirror-policy1-judge-2026-12-05`.

| policy | targets of 432 |
|---|---|
| shortest first (short, 10, none, 3) | 264 |
| SET-GREEDY (short, 30, V, 3) | 318 |
| **selected** (short, 20, V, 4) | 329 |
| SET-GREEDY at four stones (short, 30, V, 4) | 335 |

- **P1, selected against SET-GREEDY: equivalent.** +11 (a twentieth is 21.6), above in 6 worlds, below in 1.
- **P2, capacity-matched: equivalent.** The selected policy reaches 6 fewer than the hand rule at four stones.
- So a search over 576 policies built from parts, scored on 16 development worlds, found nothing better than the hand
  rule at the right capacity. As stated in advance, the space could not see compositions not yet built.
- One new fact about the set rule itself: on these worlds SET-GREEDY is below shortest first in 3 worlds (above in 13).
  Across the four fresh samples so far (16, 64, 64 and 64 worlds) it is below shortest first in 3 of 208 worlds.

**Consequence (Astra, (48)):** no larger policy grid. MIRROR's next step is to widen what can be constructed, not
how many configurations are tried.

**Wording correction (Astra, outbox (50)).** P1 and P2 called a difference within a twentieth of the targets
"equivalent". The band was fixed in advance but carries no interval, so it does not establish equivalence in the
statistical sense. Read 22.26 as: **no demonstrated superiority; the difference lies within the pre-specified margin.**

## 26. The organism's internal language: an audit (2026-12-05; from the code and one profile; no run)
Astra and Frank (outbox (49), (50)) ask whether the language we gave the organism caps its development, separating
Python as the host from the internal language, and sorting failures into **expressiveness** (cannot be written),
**accessibility** (can be written, not found) and **orchestration** (found or given, not used well).

### 26.1 There is not one internal language; there are four
| language | where | operators | what it lacks |
|---|---|---|---|
| Genesis/Cosmos kernel (`exnihilo/cosmos.py`, `search.py`) | Genesis reasoning, EH tasks | 28 base operators (21 unary, 7 binary) on list, number, record, text, bool; no multiplication in the base | literals (constants are operators that ignore input), variables or let-bindings, recursion, loops, general conditionals |
| substrate levels (`exnihilo/substrates.py`) | installed as `d_` operators | A1 list structure; A2 constants 0-9, multiply, modulo, max, min, product; A3 comparisons and `if` on numbers and lists | |
| higher-order (`substrates.HIGHER_OPS`) | installed | `h_map`, `h_filter`, over number elements only | fold or reduce, functions over lists |
| encoder grammar (`examples/eh2a1_build.py`) | EH2-A and the ladder | about ten structural maps with hand-written inverses (`enum`, `nz`, `fst`, `snd`, `swap`, `sortp`, `divmod_k`, `group`, `diff`) | numeric maps beyond integer division and differences |

Plus `exnihilo/dsl.py` (arithmetic expressions for products) and the throwaway basis grammar of 24.5. Kernel bounds:
48 nodes, depth 9, 256 items.

### 26.2 The eight questions
1. **Not expressible at all:** in the kernel, a loop with a data-dependent count beyond map and filter (fold, scan,
   while), a value bound once and used twice, general recursion. In the encoder grammar, any linear map other than
   differences and integer division (poly's monomial coordinates; EH2-A's reachability analysis).
2. **Expressible but practically inaccessible:** i to the fifth (9 nodes, dropped by a size-ordered beam: 24.5); deep
   compositions at fixed budgets (EH2-0: three times the compute bought nothing, 9 of 88); three-stage ladder
   decodings when the stones are not kept (21.3). Each is an order or budget problem, not a language one.
3. **Present:** typed terms (five kinds and a wildcard), map and filter as installed higher-order operators, an eager
   `if` (A3), runtime operator registration (`domains.installed`, `higher_installed`). **Missing:** variables and
   sharing, recursion and iteration beyond map and filter, new types, and program introspection as an operation the
   organism can call (programs are data to us, not to it).
4. **Runtime growth of the grammar:** yes for operators (`installed` adds a typed operator; macros add compositions),
   no for types or construction rules: a new operator must use the existing kinds, and the generation rule is code.
5. **Can an acquired operator introduce a new type or representation?** No. EH2's fixed placement is the only way a
   representation is entered, and it is hand-written.
6. **An extensible intermediate representation:** the closest established design I know is MLIR's dialects: each
   declares its own types and operations, with conversions between dialects and passes within one. That is Astra's
   "specialized computational environment" almost exactly. *Cited from general knowledge, not read for this audit;
   to be checked against the primary source before any design leans on it.*
7. **Which failures are which:**

| failure | category | evidence |
|---|---|---|
| poly monomial coordinates unreachable by the encoder grammar | expressiveness | EH2-A analysis |
| i to the fifth not considered in basis acquisition | accessibility (search order) | 24.5 |
| raw search 9 of 88, unchanged by three times the compute | accessibility (depth) | EH2-0 |
| themes never generated (85 % of the remaining ladder loss) | accessibility (constructor budget and order) | 22.24 |
| oracle encoder as a search operator 50 against 82 by placement; acquired pair 2 against 5 | orchestration | EH2-0, 24.5 |
| clutter: more kept stones, less reach | orchestration | 20.4, 22.14 |
| knowledge slowing search (H28, HD1) | orchestration | registry |
| world 45: a decoy pair valued above the true triple | valuation, not language | 22.17 |

   Most current failures are accessibility and orchestration; one measured failure is pure expressiveness.
8. **A compiled backend, from a profile:** one ladder construction of 4,000 steps takes 6.8 CPU-seconds unprofiled.
   Under the profiler (which inflates small calls; CLAUDE.md lesson) the largest share by far is pure-Python domain
   checking (`_ints` and `is_P` walking every value, about 70 % of internal time), then the description-length coder
   (`bits`, about 8 %). A compiled backend would help, but the cheaper first step is not re-checking values whose
   domain is already known (cache by value, as PULSAR did for outputs). Speed changes steps per second, which rented
   compute already multiplies by fourteen; it does not change what the organism can find.

### 26.3 Is there a ceiling?
Not mainly in expressiveness, on present evidence. The ceilings we hit are which programs get considered and how
available mechanisms get used, and both belong to the enumerator: one flat, context-free generation rule over a few
kinds. The language matters in one way that is easy to miss: because there are so few types, almost every operator
fits almost everywhere, which is why offering a mechanism costs reach everywhere (section 25).

### 26.4 The smallest intervention, and what it needs
The phase mechanism of section 25, made concrete for both domains: a phase declares an entry (encode), a tag on the
existing kinds, the operators valid inside it, an exit (decode) and a validation in the original domain; inside a
phase the enumerator generates only from the phase's operators. The kernel lacks two things for this: (a) tagged
kinds, so operators can be restricted to a phase without a new type system; (b) a generation rule that consults the
current phase. Both are small and can be default-off with a state-hash check. Taught at first. Astra's larger
direction, environments the organism constructs and modifies, needs environments to be data the enumerator reads,
which (a) and (b) would make possible; not designed here.

**Not recommended now:** a rewrite in another language, or letting the organism write arbitrary Python (a far larger
search space and outside the trusted evaluator).

## 27. Small trusted kernel, progressively extensible machinery: first steps (2026-12-05)
Astra (outbox (51)) approves the phase intervention, asks for MLIR-, Racket- and egg-inspired principles without a
heavyweight framework, puts first-class programs at the centre of MIRROR, asks for cached domain validation before
any compiled backend, and an incremental route for language growth. She has checked MLIR's primary documentation
(LangRef, DefiningDialects): dialects define their own operations, types and attributes, with runtime extension.

### 27.1 Domain validation, done (measured unprofiled)
The domain checks of the encoder code (`_ints`, `is_P`) were rewritten with exact type tests instead of `isinstance`
chains (same truth value on every value the engine produces; `tests/test_domain_checks.py` checks 9,000 values
including booleans, floats, tuples and dicts). Three ladder constructions of 4,000 steps, unprofiled, twice each:
40.4 CPU-seconds before, 21.6 after, **1.87 times faster, identical candidates**. Not caching: the cheaper check was
enough, and needs no invalidation. `tests/test_eh2a1.py`'s time-budgeted transfer test fails with and without the
change on this loaded machine; recorded as pre-existing.

### 27.2 Operator acquisition B, run 4 (DEV): my sample hid the better basis
The exchange search kept the decoy basis. Diagnosis: it scored swaps on a fixed sample of 40 of 383 observations, and
none of them needed the fifth power; on that sample the decoy and i⁵ give identical coordinates, so the cheaper decoy
won (66 against 78 program bits). On all observations the monomial basis is 785 bits shorter (6,186 against 6,971).
The search now screens every swap on all observations in floating point and confirms the best with exact rationals
(81d5eb0); run 5 is in progress. A search error of mine, not of the objective.

### 27.3 Phase mechanism: design fixed before code (taught; default off)
- **Kernel change (small, default off, state hash checked):** a kind may carry a *phase tag* (`list@poly`, `list@stone3`).
  An operator declared for a phase accepts and returns tagged kinds only; untagged operators are not offered on
  tagged values unless the phase lists them as compatible. Entry and exit operators convert untagged to tagged and
  back. Off: every kind is untagged and generation is exactly as now.
- **Phase declaration as data** (not code): name, entry (encode), exit (decode), compatible operators, a validation
  in the original domain, and an entry cost in levels. The enumerator reads declarations; nothing per phase is
  hand-coded in the generation rule.
- **Same mechanism, two domains:** EH2: the acquired or oracle encoder as a phase; ladder: a kept stone as a phase
  whose compatible operators are the base ones (so a stone can be entered once rather than offered everywhere).
- **Arms:** flat enumeration with the same operators; the hand placements we have (EH2's deployment path, the
  ladder as frozen); phases; flat enumeration with matched extra compute. DEV first in both domains; a judging
  design follows only if DEV shows something.
- **Readings for DEV (reported):** EH2: the oracle pair as a phase against 50 of 88 as a free operator and 82 by
  placement; ladder: reach with kept stones as phases against the frozen offering. Support for a shared bottleneck
  only if both move; if one moves and not the other, this intervention is the limit, not the hypothesis.

**Amendment to 27.3 before any phase code (2026-12-05).** Reading the enumerator for implementation showed that
phase-tagged kinds touch type inference (`cosmos.infer`) and PULSAR's structural and output caches throughout; not
the small change 27.3 assumed. What the measured gaps need is narrower: a mechanism entered *once* rather than
offered at every expansion. So the first test is at the reasoner level, with no kernel change: **hierarchical
search over declared phases.** Level 1 enumerates sequences of up to three declared phases (for the ladder: the
kept stones, applied as programs; each application charged one step); sequences are ordered by the generic-coder
gain of what they produce (organism-computable, no reference); level 2 runs the frozen constructor with no library
inside each sequence's output, 1,000 steps each, in that order, until the total budget is spent. A candidate is the
sequence followed by what the inner search found. Ladder DEV test: GRAVITY-0's kept stones on worlds 40 to 47 (and
30 to 37), 12,000 steps per target in total, against FLAT (the same stones offered as macros everywhere: 13 of 60 at
12,000, 20.4), the best sub-library (an oracle: 22 of 60) and no stones (3 of 60); reported, development only.
Kernel tags stay on the route (27.4) for when a phase must restrict operators, which this test does not need.

### 27.5 Hierarchical phases on the ladder: development results (2026-12-05; DEV; reported only)
`examples/ie3_phases.py`; GRAVITY-0's kept stones (the frozen rule's six per world, both directions as macros);
level 1 = every sequence of one to three stones (charged), ordered by generic-coder gain; level 2 = 1,000 steps of plain
construction inside each, in that order, to the total budget. FLAT, best sub-library (oracle) and NONE are GRAVITY-0's
own figures at the same budget. `results/ie3-phases-dev{2,3,4}-2026-12-05`. (A first run offered stones in one
direction only; most do not apply that way, so it was effectively plain search; superseded, kept as
`ie3-phases-dev1/summary-forward-only.json`.)

| worlds, budget | NONE | FLAT (stones offered everywhere) | PHASES (entered once) | best sub-library (oracle) |
|---|---|---|---|---|
| 40 to 47, 4,000 steps (60 targets) | 3 | 7 | **15** | 15 |
| 40 to 47, 12,000 steps (60) | 3 | 13 | 15 | 22 |
| 30 to 37, 12,000 steps (54) | 6 | 18 | 17 | 33 |

- **At the tight budget, entering stones once instead of offering them everywhere doubles reach (7 to 15) and equals
  the oracle's best sub-library,** without knowing which stones are useful. At 12,000 steps the flat offering catches up
  (15 against 13; 17 against 18) and both stay well below the best sub-library.
- Reading, development only: clutter costs most when the budget is tight, and phases remove that cost; what remains at
  the larger budget is *which* stones, which phases do not choose. Consistent with section 25's shared-bottleneck
  hypothesis for the ladder half; the EH2 half (the oracle pair entered as a phase against 50 of 88 as an operator)
  is the next test.

### 27.6 Phases on EVENT HORIZON: design (2026-12-05; fixed before its runner; DEV part of EH2's pools; reported only)
The EH2 half of 25's test. EH2's deployment path already *is* a phase entered once (raw share, then each given
representation in order: encode, reason inside, decode, validate), but every arm is told which representation to
enter. Here the organism is not told: every library representation admissible on the task's visible cases is a
declared phase, ordered by the generic-coder gain of the encoded visible values (organism-computable; computing it is
inside the 10-second deadline).
- **Arms:** RAW; MACRO (the oracle pair as free search operators: the "offered everywhere" arm, 50 of 88 in EH2-0);
  ORACLE (the deployment path told the oracle pair: the hand placement, 82 of 88); PHASES-DL (all admissible library
  representations, ordered by gain); PHASES-RANDOM (the same set, seeded random order); PHASES-CID (the same set in
  library order). The A0 library includes five decoys declared on exactly each oracle's domain, so admissibility alone
  cannot identify the oracle.
- **Material:** the DEV part of the enumerated pools, 20 tasks per environment, the six environments, 10 s per task,
  one shuffled pool of jobs; run remotely.
- **Read (reported only):** PHASES-DL against MACRO (does entering once beat offering everywhere, without being told
  which), against ORACLE (how close to the told placement), and against PHASES-RANDOM and PHASES-CID (whether the
  ordering matters or entering once is enough).

### 27.7 Phases on EVENT HORIZON and acquired coordinates: development results (2026-12-05; DEV; reported only)
**EH2 phases** (`examples/eh_phases.py`, design 27.6; DEV part of the pools, 20 tasks per environment, 10 s; rented
machine; `results/eh-phases-dev{1,2,3}-2026-12-05`). Tasks solved of 100 in the five non-null environments:

| arm | solved | what it is |
|---|---|---|
| RAW | 7 | plain search |
| MACRO | 22 | the oracle pair offered as free operators everywhere |
| RANDOM-TOP1 | 7 | one admissible representation, chosen at random, entered once |
| DL-TOP1 | 31 | the representation that compresses the visible values most, entered once |
| DL-TOP2 | 41 | the two best by compression |
| RANDOM-HALVING / DL-HALVING | 42 / 53 | all admissible, time by rank (half to the first, ...) |
| PHASES-DL / -RANDOM / -CID | **59** / 58 / 59 | all admissible, entered once each, equal time |
| ORACLE | 85 | told which representation |

- **Entering once is most of the gain:** with no knowledge of which representation is right, entering every admissible
  one once solves 59, against 22 when the right one is merely offered as an operator. This is the EH2 half of section
  25's test, and it moves strongly, as the ladder half did at the tight budget (27.5). Development evidence for a
  shared orchestration bottleneck.
- **The organism's own ranking carries information** (31 against 7 for one entered representation; 53 against 42 under
  rank-weighted time) but is not reliable enough to bet on: equal time over all of them is best (59). It ranks poly's
  oracle first (18 of 20 from the top pick alone) and misses at the top in bits and grid.
- **What is left (59 against 85) is the price of not knowing:** the time is split over every admissible representation,
  decoys included.
- The arms were added in two steps after reading the first run (top-k, then halving); development exploration, no
  reading was fixed for them.

**Acquired coordinates, run 5 (DEV, `results/eh-basis-dev5-2026-12-05`).** With the exchange search scoring all
observations, the acquired basis is 1, i, i², i³, i⁴ and `i·(i−1)·(i // 3)` (6,769 bits against 6,971 before), and it
solves **17 of 20** poly evaluation tasks, against 5 before, 18 for the monomial basis given by us, 20 for the oracle and
0 for plain search. The sixth function is again not i⁵, but a cheaper function that agrees with a degree-5
polynomial on the seven positions; it works nearly as well.

**Generality of the acquisition procedure (Astra, (46); DEV, acquisition only, synthetic observations; no task).**
300 observations each from small coefficients (-3 to 3, degree up to 5) in three different bases; the same procedure
(grammar to 9 nodes, beam then exchange over all observations). Total bits of the acquired basis against the coordinate
bits of each named basis on the same observations:

| data drawn in | acquired basis | its bits | monomial | Newton | shifted (i-3)^k |
|---|---|---|---|---|---|
| monomial | 1, i, i², i(i-1)(i//3), ... | 7,771 | **5,296** | 11,224 | 14,691 |
| Newton | 1, i, i², (1-i)//3, ... | 7,572 | 12,053 | **5,296** | 13,566 |
| shifted | 1, (3-i), (i-3)(3-i), ... | 8,650 | 14,643 | 16,682 | **5,296** |

- The procedure **adapts to the prior** (under the shifted prior it builds shifted functions, (3-i) and (i-3)(3-i); the
  objective always ranks the generating basis first among the named ones), so it is not simply tuned to monomials.
- But the **search is far from the objective's optimum**: in every case the generating basis is 30 to 40 % shorter than
  what was acquired, and floor-function stand-ins fill the higher degrees. Part of that is expressiveness (Newton's
  C(i,3) needs a division by 6, beyond 9 nodes in this grammar), part is the local search (i⁵ is reachable and was
  not found under the monomial prior here). The next improvement is the search over bases, not the criterion.
- Results and script: `results/eh-basis-prior-2026-12-05`.

## 28. Learning which of its own representations work: a first self-knowledge loop (2026-12-05; fixed before its runner; DEV)
Frank asked for an organism that learns about itself and keeps improving. The smallest honest version on present
machinery: the organism solves a stream of tasks, records which of its own representations produced the first fit on
the visible cases (information it has; the hidden cases are scored by the evaluator only), and orders its phases for
the next task by what it has learned. Taught learning rule (a success-count estimate); what is learned is the
organism's own.
- **Material:** EH2's DEV pools; per environment a stream of 40 tasks (seed 19, disjoint draw from 27.7's seed 11 as
  far as the pool allows), in 8 seeded orders; 10 s per task; rented machine.
- **Arms (streams run sequentially, state carried within a stream only):** STATIC (all admissible representations,
  equal time: the 59-arm of 27.7); STATIC-DL (rank-weighted time by the compression ranking: the 53-arm); LEARNED
  (rank-weighted time, ranked by (successes + 1) / (entries + 2) per representation, ties by compression gain, updated
  after each task from the visible fit).
- **Amendment at launch (before any result):** the DEV pools hold 32 (bits) and 23 (perm) drawable tasks, so every stream has 20 tasks and the second half is tasks 11 to 20 (sizes checked for all six environments before this relaunch).
- **Reading, fixed now:** over the second half of every stream (tasks 21 to 40), LEARNED against STATIC, summed over the
  five non-null environments and the 8 orders: **better** if at least a twentieth more tasks solved and above in more
  (environment, order) streams than below; also reported: the first half, the learning curve, and the null
  environment (where the right lesson is "use raw search").
- What this is not: a change to the organism's search or representations; it learns only which existing
  representation to try first. It is the INSTINCT question ("what to do") in its simplest form.

### 28.1 Results (2026-12-05; DEV; the reading fixed above, applied as written): **better**
Runner `examples/eh_learned_phases.py` from an archive of b3a2add (`COMMIT` beside the results); rented 120-CPU machine,
60 workers (to keep the 10-second deadlines free of contention); streams of 20 tasks, 8 orders, six environments;
`results/eh-learned-phases-dev1-2026-12-05`. Tasks solved in the five non-null environments, of 400 per half:

| arm | first half (tasks 1-10) | second half (tasks 11-20) |
|---|---|---|
| STATIC (all representations, equal time) | 230 | 220 |
| STATIC-DL (compression ranking, rank-weighted time) | 234 | 212 |
| **LEARNED** (ranked by its own record of visible fits) | 283 | **316** |

- **Reading: better.** +96 on the second half (20 needed), above STATIC in 28 of 40 streams and below in none.
- **Learning curve** (non-null, per block of five tasks): STATIC 111, 119, 111, 109; LEARNED 122, 161, 153, 163. The gain
  arrives after the first five tasks of a stream and holds.
- **By environment, second half:** grid 19 to 70, runs 48 to 72, perm 28 to 42, poly 63 to 70, bits 62 to 62. In the
  null environment all three arms equal (74): there the right lesson is raw search, and LEARNED uses raw.
- **What it learned:** in the second half the representation it entered first and that solved was EH2's correct one in
  every environment (bits 60, runs 72, poly 70, perm 31 with raw 10, grid 70); raw search in null. It found which of its
  own mechanisms fit which family of problem from its own successes, with no hidden reference.
- **Limits.** Development material (EH2's DEV pools, the only material available without touching EH2-A's registered
  seeds). The library contains the right representations; the organism learns which to use, not how to build one. It
  learns per environment, where the environment label is given; recognising the family from the task alone is the
  next step. The learning rule (success counts) is taught; the knowledge is acquired.

### 28.3 Make a tool and learn whether to use it: design (2026-12-05; fixed before its runner; DEV, poly only)
The chained test of 28.2 on the one environment where acquisition exists (poly). The organism's library has EH2's
oracle pair for poly **removed**; the acquired coordinate system of 24.5 run 5 (basis 1, i, i², i³, i⁴,
i·(i−1)·(i//3), acquired from 20 DEV acquisition tasks of seed 13, no reference) is **added** as one more declared phase.
The self-knowledge loop of 28 decides, from visible fits only, what to enter first.
- **Arms (LEARNED rule of 28 in every arm):** NO-ORACLE (library without poly's oracle pair), ACQUIRED (the same plus
  the acquired basis), FULL (the library as in 28, oracle included: the ceiling).
- **Material:** poly's DEV pool, streams of 20 tasks (seed 19, as in 28; the acquisition tasks were drawn with seed 13
  and may overlap a few stream tasks, which favours nothing in this comparison since both NO-ORACLE and ACQUIRED see
  the same tasks), 16 orders, 10 s per task, rented machine, 60 workers.
- **Reading, fixed now:** second half of each stream, ACQUIRED against NO-ORACLE: **the acquired tool pays** if at least
  a tenth more tasks are solved and ACQUIRED is above in more streams than below. Reported: how often the acquired basis
  is the representation that solves, the learning curve, and the distance to FULL.

### 28.4 Results (2026-12-05; DEV; the reading of 28.3 applied as written): **the acquired tool pays**
Runner `examples/eh_tool_loop.py` from an archive of add23e6; rented machine, 60 workers; poly's DEV pool, 16 orders of
20 tasks, 10 s each; `results/eh-tool-loop-dev1-2026-12-05`. Tasks solved, of 160 per half:

| arm | first half | second half | solved by |
|---|---|---|---|
| NO-ORACLE (library without poly's oracle) | 8 | 8 | delta coding |
| **ACQUIRED** (the same plus the organism's own coordinate system) | 127 | **129** | the acquired basis, every time |
| FULL (oracle in the library) | 145 | 143 | the oracle pair |

- **The acquired tool pays:** +121 in the second half (16 needed), above in all 16 streams. Without the oracle, the
  library solves almost nothing on poly; with the coordinate system the organism built from its own observations it
  solves 129 of 160, 90 % of what the oracle gives.
- **Honest attribution.** Most of this is the acquisition (24.5): the gain is already there in the first half, so the
  compression ranking puts the acquired basis early and the self-knowledge loop has little left to learn here; this
  design has no static arm to separate the two. The basis was acquired from DEV tasks of the same pool (seed 13) and the
  stream tasks may overlap a few of them; the representation, not any task's answer, is what carries over.
- **What it shows at development level:** an organism that builds a coordinate system it was not given, from raw
  observations, with no reference, adds it to its own vocabulary as a phase, and uses it to solve a family of problems
  that its supplied library could not. Taught pieces: the basis grammar, exact fitting, the description-length
  criterion, the phase mechanism and the learning rule. Acquired: the basis itself and the decision to use it.

### 28.2 Where the day's pieces meet (not a result)
Three parts now each work at development level: the organism can acquire a coordinate system from its own observations
(24.5, 17 of 20); enter representations once instead of drowning in them (27.5, 27.7); and learn from its own record
which representation to use (28.1). Chained: acquire a representation, add it as a phase, and let the self-knowledge
loop decide whether to keep using it. That is the next experiment, and the first one in which the organism would
both make a tool and learn whether it is worth using.

### 27.4 Route for language growth, one capability at a time, each tied to an experiment that needs it
| capability | needed by | search cost to watch | step |
|---|---|---|---|
| phase-tagged kinds (27.3) | orchestration in EH2 and the ladder | none when off; fewer placements when on | next |
| programs as first-class values: `inspect`, `subprogram`, `replace`, `compose`, `infer_kind`, `cost`, `validate` as taught operators over a new kind `program`, executed by the trusted evaluator | MIRROR (a rule that rewrites a rule) | one new kind; operators only valid on it | after 27.3 |
| let-binding (a value computed once, used twice) | any shared subcomputation (the decoy problem, stage reuse) | a binder doubles placements unless typed | when an experiment shows recomputation is the limit |
| bounded fold | aggregations map and filter cannot express | large: a function slot plus an accumulator | when a task family needs it |
| new kinds introduced by acquired operators | operator acquisition generations (24.4 D) | each kind narrows placements | after B works |
| environments as constructible data | Astra's specialised environments | depends on the above | later |
**Boundary kept in every step:** the evaluator, resource accounting, sealed material and the kernel's bounds are not
values the organism can inspect or rewrite; program operators act on programs held as data, and their results are
validated by the trusted evaluator before use. egg's equality saturation (rewrites over equivalent programs) is the
candidate prior art for `replace` and for finding cheaper equivalents; Racket for languages as ordinary programs;
neither is adopted, both to be read before 27.4's second row is designed.

## 29. The whole cycle with no hand in it: acquire, register, deploy, learn, online (2026-12-05; fixed before its runner; DEV, poly)
**Why.** In 28.4 *I* copied the basis acquired in 24.5 run 5 into the runner. The organism did not register it; I did.
The acquisition also used the hidden cases of 20 other DEV tasks, and those tasks may overlap the stream (Astra,
outbox (52)). This design removes both: the organism acquires, checks and registers its coordinate system itself,
during the stream, from what it has seen, and every task is attempted before its own cases can enter acquisition.
- **Observations:** the visible inputs and outputs of the tasks already attempted in this stream (integer lists of
  length NP only). Hidden cases are never read by acquisition. The task being solved is never in the observations.
- **Acquisition schedule (taught):** before tasks 6, 11 and 16 (after 5, 10 and 15 tasks), 24.5's acquisition
  (`eh_basis.select_basis`, grammar of 9 nodes, exchange search, trimming convention) on the distinct observations.
- **Registration checks (taught), all on the observations only:** every observation is encoded and decoded back
  exactly; encoding is deterministic (twice, equal); not a duplicate (the same encoding as an existing library
  representation on every observation is not registered). A passing basis becomes the phase `acq` with family
  `acquired` and no environment label; a later acquisition replaces it (version recorded); the self-knowledge
  statistics for `acq` carry over. A failing basis is counted and not registered.
- **Charged cost:** the CPU of candidate construction and of each acquisition, per stream, recorded apart from the
  per-task time.
- **Arms** (poly's DEV pool without EH2's oracle pair for poly in every arm except FULL; 10 s per task):
  NONE (no acquisition; LEARNED ordering, 28.4's NO-ORACLE); NONE+C (as NONE, each task given 10 s plus LIFE-LEARNED's
  mean acquisition CPU per task, measured in stage 1 of the same run on the same machine: matched additional compute);
  LIFE-STATIC (lifecycle; all admissible phases, equal time, as STATIC in 28: fixed allocation); LIFE-DL (lifecycle;
  compression ranking with rank-weighted time); LIFE-LEARNED (lifecycle; 28's experience ordering); FULL (oracle in the
  library, LEARNED, no acquisition: ceiling and the conventional representation). Null environment: NONE and
  LIFE-LEARNED (does acquisition hurt where there is nothing to acquire?).
- **Material:** as 28.4 (seed 19 draw, 20 tasks, 16 orders) so that 28.4's hand-transferred 129 is the direct
  comparison; rented machine, 60 workers.
- **Readings, fixed now (second half, tasks 11 to 20, n = 160 per arm):**
  R1 *the cycle closes without a hand*: LIFE-LEARNED solves at least 16 more than NONE and is above in more streams
  than below. R2 *more than compute*: the same against NONE+C. R3 *experience adds, given acquisition*: LIFE-LEARNED at
  least 8 more than LIFE-STATIC and above in more streams than below. R4 *no harm*: in null, LIFE-LEARNED within 8 of
  NONE. Reported: first half, learning curve per five tasks, acquisition CPU, every basis acquired and when, how often
  `acq` is the phase that solves, registration failures, and the distance to 28.4's 129 and to FULL.
- **What it still is not:** confirmation (DEV material, the same family, my choices tuned on it); recognition (each
  stream is one environment, so the label is implicit); invention of the grammar, the criterion, the schedule or the
  checks (all taught). It is the first run in which no person stands between what the organism builds and what it uses.

## 30. Developmental closure: does what it acquired change what it can acquire next? (DRAFT, 2026-12-05; not frozen, nothing built)
Astra's next question (outbox (52)): can an acquired mechanism take part in constructing another one? The smallest
form on present machinery, and how it would be judged.
- **Mechanism:** the acquisition grammar of 24.5 gets the organism's registered mechanisms as new leaves. A
  registered basis function is a value vector on positions 0..NP−1 and becomes a leaf `a_k` (one node), so a later
  acquisition can build `a_k * a_j` or `a_k − i` in three nodes where the base grammar would need many. For encoders
  that are not basis functions, the registered encoder becomes a unary operator of the grammar. Each added leaf widens
  every level (the branching cost of CLAUDE.md's lessons), so additions are themselves subject to the self-knowledge
  record: leaves that never appear in an accepted basis lose their place.
- **Material:** pairs of families (A, B) in which B's helpful re-description builds on A's: property 7 of 24.4,
  `prerequisite` in the draft specification `research/world_spec_rep.md` (main). **Not our generators:** a family pair
  I write would be shaped to the mechanism. Development on Codex's development seeds; judging on its judging seeds,
  sealed until frozen.
- **Arms, at matched lifecycle budget** (candidate programs constructed and CPU, counting A's acquisition):
  FROZEN (base grammar for B); GROW (A's acquired functions as leaves for B); BIGGER (base grammar with the node limit
  raised until it constructs as many candidates as GROW); SHUFFLED (leaves acquired on a family that is not B's
  prerequisite: is it the right knowledge or just more leaves?); SUPPLIED (A's reference as leaves: ceiling);
  MEMO (A's observations stored as a lookup table: memorisation, the conventional control).
- **Reading to be fixed before any B run:** downstream solves on B's development tasks and acquisition cost; GROW must
  beat FROZEN, BIGGER and SHUFFLED. A third generation (C built on B) only if the second holds.
- **Prior art to read before freezing:** DreamCoder (library growth makes later search cheaper, already shown there);
  Hydra-style learned combination; the utility problem (9.1). What would be ours is not "a library helps" but the chain
  observation, own acquisition, own checks, own self-knowledge, under lifecycle accounting, on worlds we did not write.

## 31. Recognition without the label: why EH2 cannot test it (2026-12-05; a measurement, not an experiment)
Astra asked whether the organism can find which of its mechanisms fit an unfamiliar task without being told the
family (outbox (52)). Before designing that test on EH2, I measured how much the organism's own view of a task
already gives away. On 20 DEV tasks per environment (seed 19, as in 28): the set of library representations whose
declared domain admits the task identifies the environment in **107 of 120** tasks (eight distinct sets; only runs
and null share one). The two representations with the largest compression gain identify it in 89 of 120.
- **Reading.** In EH2 the value types differ by environment (bit strings, runs, grids, permutations, length-7
  integer vectors), and each representation's domain check accepts only its own type. Removing the label would leave
  the family visible through admissibility, and 28's per-mechanism record would mostly work unchanged. A label-free
  test on EH2 would report recognition that the domain checks did.
- **Consequence for the Codex specification** (`research/world_spec_rep.md`, main): most families must share one
  value type and shape, so that only structure, not type, distinguishes them. Added to the draft before review.
- Script (outside the repo, not evidence): admissibility and top-two compression signatures over R.lib().

### 29.1 Results (2026-12-05; DEV; the readings of 29 applied as written): **all four hold, at a low level**
Runner `examples/eh_lifecycle.py` from an archive of 9c98352 (`COMMIT` beside the results); rented 120-CPU machine,
60 workers, 54 minutes, about $0.60; `results/eh-lifecycle-dev1-2026-12-05`. Tasks solved, of 160 per half:

| arm (poly, oracle removed except FULL) | first half | second half | solved by (second half) |
|---|---|---|---|
| NONE | 8 | 8 | delta coding |
| NONE+C (60.3 s per task: the acquisition CPU given to search) | 8 | 8 | delta coding |
| LIFE-STATIC (own acquisition, equal time) | 18 | 28 | acquired 25, delta 3 |
| LIFE-DL (own acquisition, compression ranking) | 20 | **43** | acquired 43 |
| **LIFE-LEARNED** (own acquisition, experience ordering) | 20 | **41** | acquired 41 |
| FULL (oracle in the library) | 145 | 142 | oracle |
| null: NONE / LIFE-LEARNED | 155 / 155 | 149 / 149 | raw search |

- **R1 holds:** LIFE-LEARNED +33 over NONE (16 needed), above in 14 of 16 streams, below in none. **R2 holds:** the
  same against NONE+C; six times the time for plain search solved nothing more. **R3 holds:** +13 over LIFE-STATIC
  (8 needed), above in 10, below in none. **R4 holds:** null identical (149 and 149).
- **Reported, not readings:** LIFE-LEARNED against LIFE-DL is 41 against 43: experience did not improve on the
  compression ranking here (Astra's question, outbox (53)); R3's gain is over equal allocation only. The unit is the
  stream: 16 orders of the same 20 tasks, not 160 independent tasks. **Computational harm in null:** acquisition
  spent 1,428 CPU s per stream there (maximum 1,836) and registered full-rank bases that nothing used; the margin on
  solves says nothing about that cost.
- **Level: 41 against 129** for the basis I transferred by hand in 28.4 (acquired from 640 values including hidden
  cases) and 142 for the oracle. With no hand, the cycle works and pays, but it keeps a third of what the hand-made
  version kept.

**Why the level is low (measured after the run).**
1. **One value breaks exact spanning.** Of the 320 visible values in the 20 stream tasks, exactly one (a case of task
   L13, `[3, 9, 3, -585, -4677, -20787, -67701]`) lies outside the span of degree-5 polynomials; run 5's 640 values had
   none. Acquisition requires every observation to be represented exactly, so once L13 has been attempted the
   observations span all 7 dimensions and the organism registers a full-rank basis with a spurious `i // 2`; the
   coordinates are no longer the ones that make the tasks simple. Second-half solves by L13's position: 7 of 10 when
   it comes at task 16 or 18, 0 to 4 when it comes by task 9.
2. **Too little data at the first acquisition.** After 5 tasks, 18 of 48 poly acquisitions (3 arms, 16 streams) found rank 5 (no degree-5
   value seen yet).
3. **A selection failure:** 18 poly acquisitions (and 2 in null) failed with a TypeError when none of the five best
   sampled sets represented every observation (`select_basis` has no fallback); counted, nothing registered.
4. The registration check caught 9 bases with non-integer coordinates on poly (and 16 in null), as designed.
- **Known confound (Astra, (53)):** `acq`'s record carried over across versions; replaced versions were deleted.

**Reading.** At development level, the organism acquired, checked, registered and used its own representation with no
person in between, and that beat no acquisition, six times the compute and equal allocation. The fault it exposed is
general, not an instance: *exact* description length lets one anomalous observation destroy a representation that
fits everything else. The principled repair is the two-part code that the criterion already claims to be: an
observation outside the chosen span is charged as an exception at its raw cost, instead of forcing the span to grow.
That is a design for 29.2 (fixed before code, DEV, reported as development) and must not be judged on this pool.

### 29.2 Robust acquisition: design (2026-12-05; fixed before code; DEV, poly and null; development evidence only)
Astra's review of 29.1 (outbox (54), (55)) and my diagnosis. Five changes, each general, none naming L13, degree five or
poly. Taught; what they acquire is the organism's.
1. **Exceptions in the code length.** The criterion becomes a full two-part code over the observations O:
   L = L(model) + L(observations inside the span, as coordinates) + L(exceptions, at their raw cost) + L(which
   observations are exceptions: log2(|O|+1) + log2 C(|O|, e)). Nothing is discarded; O is reconstructed losslessly.
   *Model choice* (which subspace) uses the canonical echelon basis of a candidate subspace as the model (its rows
   charged with the same rational code as coordinates; a vector's coordinates in it are its values at the pivot
   columns). Candidate subspaces: the span of all of O (no exceptions), and for each rank r below it, the subspace
   with the shortest L among 200 seeded draws of r observations (inliers = the observations inside the span of the
   draw). The subspace with the least L wins; the basis *programs* are then chosen by 24.5's search on its inliers
   only. At runtime an observation outside the acquired span is not encodable (`Undecodable`), so a task with such a
   value falls back to other phases or raw search; nothing is projected.
2. **A defined outcome when no basis exists.** If the grammar's candidates in the span cannot form a basis of it,
   acquisition returns "no basis" (an ordinary outcome, counted) instead of raising.
3. **Version-specific records.** Each registered basis gets its own id (`acq1`, `acq2`, ...) and an empty record; a
   replaced version moves to an inactive archive (kept, counted, not offered). No statistics carry over.
4. **A cheap gate before the expensive search (taught).** The grammar search runs only if the model choice of (1)
   picks a proper subspace (rank below the dimension of the values): evidence of recurring linear structure, found
   by elimination alone. It is also skipped when the current version already encodes every observation (nothing new).
   False rejection is measured: ROBUST against ROBUST-NOGATE.
5. **Integer coordinates stay required, and why (Astra's question).** EH2's coded search runs on the kernel's value
   kinds, which have integers and no rationals. A basis whose coordinates are not integers would hand the reasoner
   values it cannot represent. That is a limit of the language (27.4: new kinds), not of exact fitting; the check
   stays until a rational kind exists.
- **Arms** (as 29; 10 s per task; acquisition before tasks 6, 11, 16): poly NONE, EXACT (29's LIFE-LEARNED, unchanged
  code), ROBUST-NOGATE (1 to 3), ROBUST (1 to 4), FULL; null NONE, EXACT, ROBUST. Same tasks and 16 orders as 29.
- **Readings (second half, of 160):** D1 *robust beats exact*: ROBUST at least 16 more than EXACT on poly, above in
  more streams than below. D2 *it learns when not to learn*: in null, ROBUST's acquisition CPU at most a tenth of
  EXACT's, solves within 8. D3 *the gate costs nothing*: on poly ROBUST within 8 of ROBUST-NOGATE. Reported: solves by
  L13's position, every acquired subspace (rank, exceptions) and basis, gate decisions, archived versions, CPU.
- **Diagnostics on acquisition alone (reported only):** run 5's 383 observations with 0, 1, 2, 5 and 10 % of
  observations replaced by out-of-span vectors (and the same with null observations mixed in at 50 %): does the
  robust model choice keep the clean span, how many exceptions, and what does EXACT acquire. Compared with exact-span
  acquisition on the same inputs.
- **Not claimed:** confirmation (the same pool, and L13's failure is what motivated this); distinguishing noise from
  a second process (Astra's further outcomes: two representations, change of regime) is later.
- **Amendment before any result (unit tests, 2026-12-05):** when a candidate subspace is the whole value space (rank
  NP), its echelon basis is the identity and the coordinates are the raw values, so it is charged no model bits: it
  *is* the raw code. As first written, the identity cost 63 bits, which made "one observation as a subspace, the rest
  as exceptions" look cheaper than storing raw values on random data (test `tests/test_eh_robust.py`).
- **Amendment 2 before any lifecycle result (the diagnostics, 2026-12-05): the model choice is replaced.** The first
  version (seeded draws per rank, coordinates charged at the pivot values; kept as `choose_subspace_flat`) chose rank
  4 with 36 exceptions on run 5's *clean* observations, because a code that pays an observation's pivot values for
  every dimension makes each dimension look expensive (an aligned basis codes an unused dimension as a zero). A
  first chain version then kept every outlier, because it charged only the top level's echelon rows (the identity,
  for the whole space) while lower levels used rows it never paid for. **The model choice as run:** a chain of nested
  subspaces S_1 ⊂ S_2 ⊂ ..., each adding the direction (one observation, from at most 200 seeded candidates) that
  brings in the most observations; every observation is coded at its level k (entropy of the level counts, plus k
  values at the pivot columns of S_k); the model is the sequence of chosen directions, each charged at its raw cost;
  the chain is cut at the level m with the shortest total, levels above m being exceptions (raw cost plus their
  identification). m = 0 means no structure. Diagnostics (`examples/eh_robust_diag.py`, run 5's 383 observations):
  clean → rank 6, no exceptions; 1, 2, 5 % and 10 % injected out-of-span vectors (three seeds each) → the clean span,
  exactly the injected vectors as exceptions, where exact spanning gave rank 7 every time; 50 % null values mixed in →
  rank 5 with 77 exceptions (a lower span than the clean half's, reported). On the stream with the anomalous task
  first (10 tasks): rank 6, one exception, registered. The readings D1 to D3 are unchanged.

## 32. REI: one canonical developmental lineage (2026-12-05; design fixed before code; an engineering milestone, not a result)
Frank and Astra (outbox (56)): every experimental organism so far is born, lives 20 tasks and disappears; only our code
accumulates. REI is to be one persistent individual whose acquired knowledge survives sessions, experiments, restarts
and upgrades, while controlled experiments keep starting from identical immutable checkpoints.
- **Built on what exists (checked first):** `exnihilo/genesis.py` already has a JSON state with save/load, a state
  hash, `fork()`, a history log, provenance on consolidated solutions and witnesses with status and snapshots
  (capability `core.genesis-organism`, adopted). REI is a Genesis state plus one new section `state['rei']`;
  `Genesis.state_hash` reads fixed keys only, so existing organisms keep their hash (checked by a test). New module
  `exnihilo/lineage.py`; Genesis itself is not changed.
- **Store:** `lineage/rei/` with `checkpoints/NNNN-<hash>.json` (write-once; a checkpoint hash covers the whole state),
  `HEAD` (the current checkpoint) and `history.jsonl` (append-only events).
- **`state['rei']`:** identity (lineage id, name, birth time); architecture (developer-supplied mechanisms with
  version and commit: *taught*); vocabulary (acquired or taught entries: kind, program texts and provenance, cached
  values, validated domain, costs, status active / provisional / archived, version, origin); self-knowledge
  (`exnihilo/selfknowledge.py` records, one per entry version); experiences (observations with their source and
  partition); hypotheses; resource accounting (CPU by activity); and a list of migrations.
- **Rules the code enforces:** an experience or acquisition must name its partition, and `judging` or `sealed`
  raise, so judging material can never enter the canonical lineage. An entry's provenance is one of `acquired`
  (made by REI from its own experience), `taught` (supplied by us) or `transferred` (acquired by another, e.g.
  experimental, lineage); nothing is silently relabelled. A commit writes a new checkpoint and never edits an old one.
  Forks for experiments are copies with the starting checkpoint hash recorded; nothing returns from a fork except
  through an explicit `consolidate` that states its provenance. Migrations (architecture upgrades) keep the old
  checkpoint and record the change.
- **Birth, honestly:** checkpoint 0 is the Genesis that the EH2 experiments start from (the PROP-1 witness archive,
  taught), plus the mechanisms built today registered as *taught architecture* (basis acquisition, robust
  acquisition, phases, the self-knowledge rule). Its vocabulary of acquired representations is empty: today's
  experimental acquisitions are not imported, and its own history starts at birth (Astra, (56) section 6).
- **Not in this step:** REI's first experiences (a later, separately designed session on development material); the
  EDEN interface (REI is the organism EDEN should host; the EDEN session gets the store format); OBSERVATORY views.

### 29.3 Robust acquisition, results (2026-12-05; DEV; the readings of 29.2 applied as written): **all three hold**
Runner `examples/eh_lifecycle2.py` from an archive of 7a35289 (`COMMIT` beside the results); rented 120-CPU machine,
60 workers, 30 minutes, about $0.40; `results/eh-lifecycle2-dev1-2026-12-05`. Same 20 DEV tasks and 16 orders as 29.

| arm | first half | second half (of 160) | acquisition CPU per stream |
|---|---|---|---|
| NONE | 8 | 8 | 0 |
| EXACT (29's acquisition, unchanged) | 20 | 44 | 922 s |
| ROBUST-NOGATE | 30 | **78** | 277 s |
| **ROBUST** (with the gate) | 30 | **76** | **213 s** |
| FULL (oracle) | 145 | 142 | 0 |
| null: NONE / EXACT / ROBUST | 155 each | 149 each | 0 / 1,197 s / **1.0 s** |

- **D1 holds:** ROBUST +32 over EXACT (16 needed), above in 9 streams, below in 3. **D2 holds:** in null the gate found
  no structure in all 48 attempts and spent 1.0 CPU s per stream against 1,197 for exact acquisition, with identical
  solves: it learned nothing because there was nothing to learn, and paid almost nothing to find that out. **D3 holds:**
  the gate cost 2 solves (76 against 78, within 8) and a further quarter of the acquisition CPU on poly.
- EXACT reached 44 here and 41 in 29.1 with the same code and tasks: run-to-run variation of a few solves at 10 s per
  task. Acquisition on poly is 4.3 times cheaper with exceptions (213 against 922 s), because a 6-dimensional span
  with a few exceptions is cheaper to search than the full 7-dimensional one.
- **Still about 60 % of the hand-transferred 129.** Measured from the acquisitions (per stream, every basis):
  robustness is no longer the limit. Two patterns remain. (a) *Rank too low too early:* after 5 or 10 tasks,
  degree-5 values are rare, and the two-part code prefers storing them as exceptions to adding a dimension (rank 4 or 5
  in most first acquisitions); tasks that need that dimension fail until a later acquisition adds it. (b) *The right
  span, the wrong coordinates:* bases such as `1 + i·i` for `i·i`, or the decoy `i·((i·(i+2))//3)` for i⁵, span the
  same space; under them the tasks are not simple. Compression chooses among equal spans by program and coordinate
  bits, which with few observations does not pick the useful coordinate system. Astra predicted exactly this (24.4).
- **Reading.** Exceptions make acquisition robust and cheap, and the gate teaches it when not to try. What is left is
  *which* coordinate system among equivalent ones, and that is a question of use, not of description length. The
  next design follows Astra's split of registration from adoption: register the few shortest bases of the chosen span
  as provisional versions, and let version-specific self-knowledge (from visible fits) adopt the one that works.

### 32.1 REI's first experiences: design (2026-12-05; fixed before code; an engineering milestone, not an experiment)
Astra (outbox (57)): checkpoint 2 should hold something REI acquired itself, and its knowledge must survive a restart.
- **Session runner** `examples/rei_live.py ENV --tasks N --seed S`: loads HEAD; rebuilds every active or provisional
  vocabulary entry of kind `basis-representation` as an executable phase (from its stored vectors; its programs and
  provenance travel with it); orders phases with REI's stored self-knowledge (one record per entry id); attempts each
  task once at 10 s (raw search plus phases, as in 29); after each attempt records the experience (the task's
  visible values, source, partition `development`, and the *visible* outcome only; hidden scoring goes to the
  session report outside REI, never into its state).
- **Acquisition:** 29.2's robust acquisition with the gate, on REI's whole memory of integer-vector observations
  (all sessions), at the start of a session if it has memory and before tasks 6, 11 and 16. A registered basis
  becomes entry `acqN` (provenance `acquired`, partition `development`, origin session and task, programs, vectors,
  exceptions count, acquisition CPU), status `provisional`; it becomes `active` the first time it produces a visible
  fit; a replaced entry is `archived`. Resources: acquisition and reasoning CPU.
- **Commit:** one checkpoint per session (event `experience-session`), parent checked.
- **Material:** EH2's DEV pools only (never the registered EH2-A seeds, never judging). Session 1: poly, 20 tasks,
  draw seed 23. Session 2, in a new process: poly, 20 different tasks, draw seed 29, to show that what REI acquired in
  session 1 is used from its first task. Reported outside REI: hidden-case validity per task, entries, timings.
- **Restart check:** session 2 begins by rebuilding every entry and checking exact round trip on all stored inlier
  observations, and that the self-knowledge record and observation memory equal checkpoint 2's.

## 33. An isolated evaluator for the sealed families rep2: development-partition controls (2026-12-05; design fixed before code)
Frank authorised controlled execution of rep2 through an evaluator (outbox (58), Astra's safeguards). Nothing here
lets an agent or the organism read the module.
- **Boundary.** `examples/rep_eval.py` is the only code that imports `research/sealed/rep2.py`. It verifies the
  sha256 against `research/sealed_hashes.json` first and refuses on mismatch. It runs as its own process with
  stderr discarded; every exception inside a family is caught and counted as an error of that family's opaque index
  (no message, no traceback). Worker processes for the reasoner receive plain JSON tasks; only the REFERENCE arm
  holds the module's encode and decode, inside the evaluator. Families are reported by index (0 to 8), never by
  name or description. The output file holds only the whitelisted aggregates below; no values, no tasks, no programs.
- **Development partition only** (task seeds 0 to 99,999; observation seeds 2,000,000 and up). Judging seeds are not
  touched by anything in this section.
- **Controls per family** (10 development tasks each, seeds drawn once with a fixed generator; EH2's reasoner and
  the same Genesis REI was born from; 10 s per task): RAW (plain search); RAW-2X (20 s: matched additional compute);
  REFERENCE (the module's own re-description as one phase, EH2's deployment path with its 30 % raw share);
  CONVENTIONAL (EH2's conventional representations, phase-ordered by compression).
- **Integrity aggregates:** duplicated tasks (identical visible cases) among 200 development seeds per family;
  visible/hidden input overlap; observation values reproducing task cases; for the families whose values share one
  type and shape, the accuracy of a nearest-centroid classifier on superficial features (length, minimum, maximum,
  mean, number of distinct entries, sortedness) predicting the family from single observations, against chance.
- **Reading, fixed now:** a family *has headroom* if REFERENCE solves at least 5 of 10 and at least 3 more than the
  better of RAW-2X and CONVENTIONAL. The material is *usable for acquisition research* if at least four non-null
  families have headroom. The leak check *passes* if the superficial classifier is within 1.5 times chance.
- **What this decides:** whether rep2 can carry the robust-acquisition and closure experiments, before any
  mechanism of ours is tuned on it.

### 33.1 Results (2026-12-05; development partition only; readings of 33 applied as written): **rep2 not usable yet; leak check fails**
`examples/rep_eval.py` (runner committed before the run; `results/rep2-eval-dev1-2026-12-05`), local, 12
workers, 6 minutes, REI's sessions running alongside. Solves of 10 development tasks per family (opaque index):

| family | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
|---|---|---|---|---|---|---|---|---|---|
| RAW | 0 | 0 | 0 | 0 | 4 | 0 | 0 | 0 | 0 |
| RAW-2X | 0 | 0 | 0 | 0 | 4 | 0 | 0 | 0 | 0 |
| REFERENCE | 0 | 0 | 0 | 0 | 4 | 0 | 0 | 2 | 2 |
| CONVENTIONAL | 0 | 0 | 0 | 0 | 4 | 0 | 0 | 0 | 0 |

- **No family has headroom** (needed: reference at least 5 of 10 and 3 above the better control); usable needs four.
  With the author's own re-description, EH2's reasoner solves nothing at 10 s in six of nine families, 2 of 10 in
  two, and 4 of 10 in one, where plain search also solves 4 (8 of 90 against 4 of 90 for raw search). *(Count
  corrected after Astra's reading, outbox (59): an earlier version said "seven of nine".)* This is Astra's amendment A made concrete: a re-description that shortens the *text* of a task need not
  make it reachable by *our* search. It says as much about our reasoner as about the material.
- **Integrity passes:** no duplicated tasks among 200 development seeds per family, no hidden input among visible
  inputs, no observation reproducing a task value. Two families declare a prerequisite.
- **The superficial leak check fails:** all nine families share one value type (lists of 12 integers), and a
  nearest-centroid classifier on six superficial features names the family of a single observation 50 % of the time
  against 11 % chance (pass needed 16.7 %). Family identity leaks through value statistics.
- **Reading.** rep2 cannot yet carry the acquisition and closure experiments, and nothing of ours was tuned on it.
  Two next steps, both evaluator-side and aggregate-only: (1) measure *why* the reference arm fails (type of the
  encoded values relative to the kernel's value kinds, and depth of the reference transformation as the author
  reports it), which separates "our reasoner cannot use this representation" from "the task is deep even in its own
  representation"; (2) the leak goes back to the specification: an author instruction to match the value
  statistics across families, and a second blind authoring, since a module cannot be edited after sealing.

### 32.2 REI's first two sessions (2026-12-05; DEV material; an engineering milestone, not an experiment)
Runner `examples/rei_live.py` (committed before the sessions); canonical lineage `lineage/rei/`; reports
`results/rei-session1-2026-12-05`, `results/rei-session2-2026-12-05` (hidden scoring there, never in REI's state).

| | session 1 (checkpoint 1 → 2) | session 2 (new process, checkpoint 2 → 3) |
|---|---|---|
| material | poly DEV, 20 tasks, draw seed 23 | poly DEV, 20 other tasks, draw seed 29 |
| memory at start | none | 234 observations from session 1, restored |
| acquisitions | before task 6: **acq1** (rank 6, no exceptions) registered; then "nothing new" twice | before task 1, from its whole memory: **acq2** (rank 6, one exception) registered, acq1 archived; then "nothing new" three times |
| acquired basis | 1, i, i(i−1), i²(i−1), i(i³−1), i(i−1)(i//3) | 1, i, i², i³, i⁴, i(i−1)(i//3) |
| hidden-case solves | 2 of 20 | **15 of 20**, all with acq2 |
| restart check | | acq1 rebuilt from the checkpoint, exact round trip on all 233 remembered observations it encodes; self-knowledge and memory identical to checkpoint 2 |

- **What is now true.** Checkpoint 2 holds the first representation REI acquired itself (provenance `acquired`,
  origin session s1 task 6). Its knowledge survived a process restart, and in its second session it revised that
  knowledge from its own accumulated memory, to the same coordinate system I transferred by hand in 28.4, and used it.
  Taught: the grammar, the criterion, the gate, the checks, the phases, the learning rule. Acquired: both bases, the
  decision to replace the first, and which to use.
- **What this is not.** A comparison: the sessions saw different tasks, and session 1 ran while the rep2 evaluator
  used 12 workers on the same machine. One lineage, two sessions; no claim of cumulative improvement beyond this record.
- **A fault it exposed:** after acq1 the gate said "nothing new" twice, because every observation was representable,
  though acq1 had produced one visible fit. "Nothing new" must also ask whether the current representation is
  *useful* (its self-knowledge record), not only whether it represents everything. That belongs to the portfolio
  design (registration apart from adoption), next.

### 33.2 Why the reference arm fails on rep2: design (2026-12-05; fixed before code; development partition; aggregates only)
Astra (outbox (59)): diagnose before asking for another authoring, so that independent material challenges the
architecture instead of being replaced until it is easy. Per family (opaque index), 10 development tasks (seed 36),
evaluator process only, reported as counts:
- **Types:** of the visible values' reference encodings, how many are kernel value kinds (an integer list) and how many
  are not (lists of lists, scalars, other).
- **Direct reasoning on the encoded task:** plain search on (E(x), E(y)) of the visible cases, decoded and scored on
  hidden cases, at 10 s and at 60 s (no raw share, no deployment overhead).
- **Deployment:** the reference phase alone with the whole 10 s (no raw share), against 33.1's deployment.
- **Budget:** plain search at 60 s.
- **Author-reported depth:** the length in characters of `reference_task` (the author's text of the transformation
  in the re-described space), as a mean per family; the text itself stays inside the evaluator.
- **Attribution, fixed now:** *type limit* if under half of the encodings are integer lists; *integration limit* if
  direct reasoning at 10 s solves at least 3 more than 33.1's deployment; *budget limit* if direct reasoning at 60 s
  solves at least 3 more than at 10 s; *hard in its own representation* if direct reasoning at 60 s solves 2 or fewer
  with integer-list encodings. A family can carry several labels.

### 29.4 Representation portfolios and a gate that asks about usefulness: design (2026-12-05; fixed before code; DEV)
REI's first session (32.2) and Astra ((57), (59)): the gate conflated "can I represent what I saw" with "does my
representation help". Taught changes, robust single representation (29.3) kept as the control:
1. **Portfolio.** One acquisition registers up to three bases of the chosen subspace as provisional versions, each
   with its own id and self-knowledge record: the best found by 24.5's search and the next two distinct sets by full
   description length on the inliers. At most three acquired versions are live at once; registering more archives
   the live version with the lowest estimate (ties: oldest). Costs (search, validation, deployment share) charged.
2. **Usefulness in the gate.** "Nothing new" no longer stops acquisition when the live acquired versions are not
   useful: if every live version has been entered at least 3 times with an estimate (successes + 1) / (entries + 2)
   below one half, acquisition runs again and excludes the bases already tried (live or archived), asking for the
   next distinct ones. Bounded: at most the three scheduled points per stream, as before.
- **Arms** (29.3's tasks and 16 orders; 10 s): ROBUST (29.3, control); ROBUST-USE (single representation, usefulness
  gate); PORTFOLIO (portfolio and usefulness gate); NONE; FULL. Null: ROBUST, PORTFOLIO (cost of the portfolio where
  nothing should be acquired).
- **Readings (second half, of 160):** P1 PORTFOLIO at least 16 more than ROBUST, above in more streams than below.
  P2 reported: ROBUST-USE against ROBUST (is the gate alone enough?). P3 null: PORTFOLIO's acquisition CPU at most
  twice ROBUST's, solves within 8. Reported: live versions per stream, which version solves, utility-triggered
  acquisitions, archive sizes.

### 33.3 Why the reference arm fails: results (2026-12-05; development partition; aggregates only; labels of 33.2 as written)
`examples/rep_diag.py` (committed before its run), local, 12 workers, 15 minutes; `results/rep2-diag-dev1-2026-12-05`.
Solves of 10 development tasks per family; "deploy" is 33.1's REFERENCE arm.

| family | deploy (33.1) | direct 10 s | direct 60 s | reference only | raw 60 s | encodings: integer lists / other / encode error | labels |
|---|---|---|---|---|---|---|---|
| 0 | 0 | 0 | 0 | 0 | 0 | 160 / 0 / 0 | hard in its own representation |
| 1 | 0 | 0 | 0 | 0 | 0 | 0 / 135 / 25 | type limit |
| 2 | 0 | 2 | 2 | 2 | 0 | 160 / 0 / 0 | hard in its own representation |
| 3 | 0 | 0 | 0 | 0 | 0 | 150 / 0 / 10 | hard in its own representation |
| 4 | 4 | 2 | 2 | 2 | 2 | 160 / 0 / 0 | hard in its own representation |
| 5 | 0 | 0 | 0 | 0 | 0 | 160 / 0 / 0 | hard in its own representation |
| 6 | 0 | 0 | 0 | 0 | 0 | 0 / 136 / 24 | type limit |
| 7 | 2 | 1 | 1 | 1 | 0 | 160 / 0 / 0 | hard in its own representation |
| 8 | 2 | 5 | 5 | 5 | 0 | 122 / 0 / 38 | integration limit |

- **The dominant cause is our reasoner, not the deployment.** In six families the tasks stay out of reach even when the
  reasoner works directly on the author's encoding at six times the budget, and **60 s solves nothing more than 10 s
  anywhere**. A time-insensitive failure points to *expressiveness* (the transformations are not in the vocabulary
  EH2's list-function reasoner searches) more than accessibility; the author's texts of the transformations are short
  (25 to 40 characters on average), so "short to describe" and "reachable by our search" differ, as Astra predicted.
- **Type limit (two families):** the encodings are lists of lists, a value kind the kernel lacks (the 27.4 route:
  new kinds). **Integration (one family):** direct reasoning solves 5, deployment 2, because the deployment's raw share
  and checks cost time and some values do not encode.
- **A fault in the material:** in four families the author's own encoder fails on 6 to 24 % of the values appearing
  in its own tasks (the specification asked for exact round trips on "every value the family generates", which
  leaves task outputs ambiguous). Recorded against the specification, not repaired: the module is sealed.
- **What this says.** rep2 is a challenge set our architecture does not meet: not because the material is easy to
  dismiss, but because our reasoner's vocabulary does not contain what the author's representations make simple.
  Kept as an independent challenge set (Astra, (59)); any further use gets its own registered purpose; judging seeds
  untouched. The next specification (if any) states round trips on task outputs and controls superficial statistics
  without removing structural differences (practical against structural recognition kept apart).

### 33.4 Expressiveness or accessibility on rep2: design (2026-12-05; fixed before code; development partition; aggregates only)
Astra (outbox (60)): "60 s solves nothing more than 10 s" does not by itself prove missing expressiveness; it could be
saturation, structural bounds or depth. The reasoner already records, per call, the candidates it constructed and the
enumeration levels it completed (`Genesis.last_reasoning`: `generated`, `levels_done`). Per family, the same 10
development tasks as 33.3, direct reasoning on the reference encoding (integer-list families only) at 10 s and 60 s:
mean candidates constructed, mean levels completed, and the share of calls whose candidate count did not grow from
10 s to 60 s (the bounded space exhausted).
- **Labels, fixed now:** *bounded space exhausted* if at least half the tasks construct no more candidates at 60 s than
  at 10 s (more time cannot help; the targets lie outside the bounded space: expressiveness within the current
  bounds); *deeper than reached* if 60 s completes at least one more level on average and still solves no more
  (accessibility, or depth); *neither* otherwise. Reported only; no operator is designed from these numbers or from
  any sealed transformation.
- **Amendment before any result (smoke test):** the reasoner stops when a program fits the visible cases, so a task
  solved early shows "no growth" without exhausting anything. Exhaustion is counted only among tasks with no visible
  fit at either budget, and "at least half" refers to those.

### 33.5 Expressiveness or accessibility: results (2026-12-05; development partition; aggregates only; labels of 33.4 as written)
`examples/rep_reach.py` (committed before its run, with the amendment); `results/rep2-reach-dev1-2026-12-05`. Direct
reasoning on the reference encoding, integer-list families only (1 and 6 have none; 3 and 8 five tasks each).

| family | candidates 10 s | candidates 60 s | levels 10 s → 60 s | visible fits 10 s / 60 s | no growth (unsolved) | label |
|---|---|---|---|---|---|---|
| 0 | 67,938 | 481,557 | 3.0 → 4.0 | 0 / 0 | 0 of 10 | deeper than reached |
| 2 | 52,159 | 247,648 | 3.0 → 3.8 | 2 / 2 | 0 of 8 | neither |
| 3 | 76,829 | 375,794 | 3.0 → 4.0 | 0 / 0 | 0 of 5 | deeper than reached |
| 4 | 61,126 | 430,899 | 2.4 → 3.2 | 2 / 2 | 0 of 8 | neither |
| 5 | 69,812 | 457,169 | 3.0 → 4.0 | 0 / 0 | 0 of 10 | deeper than reached |
| 7 | 61,061 | 279,047 | 3.0 → 3.9 | 1 / 1 | 0 of 9 | neither |
| 8 | 28,530 | 122,808 | 3.0 → 3.0 | 5 / 5 | (all unsolved tasks fitted) | neither |

- **No bounded space is exhausted:** in every family six times the time constructs four to eight times as many
  candidates and completes about one more enumeration level, and solves nothing more. Saturation is ruled out.
- **The targets lie deeper than level 4 in our vocabulary** (3 families by the fixed rule; 3 more with 0.8 to 0.9 of a
  level gained, labelled "neither" by the rule but the same picture). Whether they are *expressible at all* in the
  current operators is not decided by this measurement: depth and absence look alike from here. What is decided: more
  search time is the wrong lever (one level per six-fold compute); a language in which such programs are *shallower*
  (bindings, bounded higher-order operations, nested types, acquired operators as single steps) is the right one.
  This supports Astra's ordering of 27.4 (outbox (60)); no operator is designed from these numbers.

### 33.6 Correction to 33.2/33.3: the "type limit" label was mine and wrong (2026-12-05)
33.2's rule called any encoding that is not a flat integer list "a value kind the kernel lacks". Reading the kernel
(`exnihilo/cosmos.py`): `kind()` has one coarse kind `list` for flat and nested lists alike, and operators such as
`zip`, `pair` and `flatten` already make or take lists of lists. A check on public toy data (eight 4×3 integer
grids, Genesis at 10 s; script outside the repository, not evidence about rep2): "reverse the outer list" and
"flatten" are solved at once (level 0); "reverse each row" and "row sums" are not found (level 4, 100,000 to 120,000
candidates). So families 1 and 6 are not blocked by a missing *kind*. What the kernel lacks is typing that knows a
list's *element* kind, so that a function on rows can be mapped over a list of rows: the compositional types of
Astra's outbox (60) (List<Integer>, List<List<Integer>>), not a new value kind. 33.3's table stands; its "type
limit" label for families 1 and 6 should read "element-wise operations on nested values not reached".

### 29.5 Portfolios and the usefulness gate: results (2026-12-05; DEV; readings of 29.4 as written): **P1 holds**
Runner `examples/eh_lifecycle3.py` from an archive of b5bac0c (code as f74c0ef; `COMMIT` beside the results);
rented machine, 60 workers, 13 minutes; `results/eh-lifecycle3-dev1-2026-12-05`. (A first launch was deleted at
once by my watchdog's time comparison, fixed; the preflight then refused a stale archive, as designed.)

| arm (poly) | first half | second half (of 160) | acquisition CPU per stream | versions per stream |
|---|---|---|---|---|
| NONE | 8 | 8 | 0 | 0 |
| ROBUST (29.3's control; reproduced 76 exactly) | 30 | 76 | 217 s | 2.0 |
| ROBUST-USE (usefulness gate alone) | 30 | 83 | 355 s | 2.3 |
| **PORTFOLIO** (three provisional bases, usefulness gate) | 52 | **109** | 361 s | 5.8 |
| FULL (oracle) | 143 | 142 | 0 | 0 |
| null: ROBUST / PORTFOLIO | 155 / 155 | 149 / 149 | 0.8 / 0.8 s | 0 / 0 |

- **P1 holds:** PORTFOLIO +33 over ROBUST (16 needed), above in 10 streams, below in 4. **P2 (reported):** the
  usefulness gate alone gives +7, so most of the gain is letting use choose among several candidates, not
  re-acquiring. **P3 holds:** in null the portfolio costs the same 0.8 CPU s per stream, solves identical.
- **Cost:** acquisition 1.7 times ROBUST's CPU per stream (361 against 217 s); 21 portfolio candidates were refused at
  registration (an inlier not encodable with integer coordinates); 2.8 versions per stream were archived for capacity.
- **Level:** 109 of 160, against 129 for the basis I once transferred by hand and 142 for the oracle. The cycle with no
  hand now keeps 85 % of the hand-made level and 77 % of the oracle's.
- **A logging fault of mine (Astra asked for these numbers):** the runner gave every acquired version the same name in
  its per-task rows, so *which* of the three candidates solved each task, how often each was entered before it was
  archived (premature eviction), and whether the candidates differed in use cannot be recovered from this run. Known
  only: three versions were live throughout every second half, 2.8 per stream were archived, and usefulness triggered
  one re-acquisition in PORTFOLIO (nine in ROBUST-USE). The next portfolio run logs each version's id, entries and
  successes at eviction.
- **Reading.** Compression proposes and use decides, and that pays: a third more solves than the single shortest
  description, at 1.7 times the acquisition cost, with no cost where there is nothing to learn. Development evidence
  on our own generator; the candidates' computational diversity (Astra's suggestion) is untested.

### 32.3 REI learns the portfolio (a taught upgrade), and meets other material: design (2026-12-05; fixed before code)
Astra (outbox (61)): teach the portfolio to REI as a recorded, reversible upgrade; keep everything it has; fix
per-version logging first; make its experiences heterogeneous.
- **Upgrade:** one `migrate` of the lineage (checkpoint 3 stays as it is): architecture entries for
  "representation portfolio (29.4): up to three provisional bases per acquisition, at most three live" and
  "usefulness-aware gate (29.4)", with the commit; REI's vocabulary, archive, observations and self-knowledge are
  carried unchanged. Nothing from the experimental portfolio streams is imported.
- **Behaviour follows the lineage:** `rei_live.py` reads REI's architecture record and uses the portfolio only if the
  lineage has been taught it, so sessions 1 and 2 remain reproducible from their checkpoints.
- **Per-version logging:** every acquired entry carries in REI's state, and the session report repeats: its id in
  every task row, entries and successes (its own record), activation (first visible fit), the acquisition trigger
  (scheduled, memory at session start, or usefulness), and at eviction its entries, successes and estimate.
- **Material (DEV pools only):** session 3, grid, 20 tasks (draw seed 23): structure the basis acquisition does not
  apply to (values are not length-7 integer vectors), so the gate should stay cheap and REI should rely on its taught
  representations; session 4, poly, 20 new tasks (draw seed 31), with the portfolio. Reported outside REI: hidden
  scoring, per-version table. An engineering record, not a comparison.

## 34. Element-kind typing and a general map (DRAFT, 2026-12-05; to be fixed before code after reading the enumerator)
Why (33.6, Astra (60), (61)): the kernel's kinds are structural JSON categories, and `list` does not say what its
elements are. The only higher-order map (`exnihilo/substrates.py`, `h_map`) is typed number → number and `h_filter`
number → bool, so map(reverse) or map(sum) over a list of rows cannot even be typed, whatever the search budget.
- **Kind terms, bounded:** the existing kinds plus `list<K>` for a kind term K, nesting at most 3; `list` (unknown or
  mixed elements) stays as today. A value's fine kind: `list<K>` when all elements share fine kind K, else `list`.
- **Subsumption:** `list<K>` is accepted wherever `list` is, so every existing operator, program and result keeps
  its meaning; outputs stay coarse unless an operator declares otherwise.
- **One general map:** function input = the element kind of its list argument (inferred first), function output =
  whatever the body infers, result `list<output>`; the same for filter (body → bool). Number-only `h_map` stays as is.
  No grid- or matrix-specific operator.
- **Enumerator:** function bodies for the general map are built for the element kind (e.g. bodies over `list<number>`
  for rows), from the same operators and library; to be designed after reading `exnihilo/search.py` and the
  `pulsar.py` fast paths (their kind checks at lines ~200 to 210 read the function slot's kind from `HIGHER`).
- **Default off, hash-checked, PULSAR-compatible;** the coarse path is the control. Measured on public toy problems
  only (map of reverse, sum, sort, delta over rows; nested maps; combinations with existing operators): solves, and
  candidates constructed with and without fine kinds (does finer typing also prune irrelevant constructions?).
  Nothing derived from sealed material.

### 32.4 REI after the upgrade: sessions 3 and 4 (2026-12-05; DEV material; an engineering record, not an experiment)
Checkpoint 4: the portfolio and usefulness-aware gate taught by migration (checkpoint 3 kept). Reports
`results/rei-session3-2026-12-05`, `results/rei-session4-2026-12-05`; HEAD is checkpoint 6.
- **Session 3, grid (20 DEV tasks, seed 23): 0 of 20** hidden-case solves (2 visible fits that did not hold). REI's
  acquisition applies only to length-7 integer vectors, so its gate stayed cheap ("nothing new" four times, 0.1 s), and
  its taught representations (conventional ones and identity; no oracles) do not make grid tasks simple. It met a family
  its machinery cannot yet understand; the grid experiences are in its memory.
- **Session 4, poly (20 new DEV tasks, seed 31), with the portfolio: 16 of 20**, all with acq2. Before tasks 11 and 16
  new observations triggered acquisition and the portfolio proposed three bases each time; all six were refused at
  registration (an inlier without integer coordinates), so acq2 stayed. acq2's own record: 33 visible fits in 39 entries.
- Per-version logging works in REI's state: every entry's trigger, entries, successes and status history are stored and
  reported. No eviction happened (no candidate passed registration).
- Not a comparison; one lineage; different tasks per session. What it shows: knowledge persists through a taught
  upgrade, the gate stays cheap on unfamiliar material, and REI's acquisition is narrow: the grid session is the case
  the language route (34) and broader acquisition must address.

## 35. A heterogeneous reasoning architecture, step by step (2026-12-05; direction agreed with Astra, outbox (62))
The argument (Claude's answers, claude_outbox 23:05): every gain so far made targets shallower for one enumerator;
the missing levers are partial progress, decomposition, alternative reasoning procedures (enumerate, solve,
decompose, infer as peers) and endogenous guidance. Agreed order: memory integrity; attempt traces and graded
evaluation; decomposition by cases and inverse-semantics subgoals; public benchmarks with baselines (Rule et al.'s
list functions first, then SyGuS with cvc5, then ARC); then element-kind typing, first-class programs, retrospective
learning and closure. Cosmos's purpose-free invention stays a goal in its own right, not a task source.

### 35.1 Memory integrity: design (fixed before code)
`Mind.experience` kept at most 5,000 observations and silently dropped the rest (my design). Replacement:
- **Nothing is dropped.** Every experience goes to an append-only episodic store `lineage/rei/episodes.jsonl`, written
  at commit; `state['rei']['episodes']` holds its count and a hash chain over the records, so `Lineage.load` can
  verify the store against the checkpoint (`verify_episodes`).
- **Active memory stays bounded, by an explicit rule:** the observations used for acquisition remain a capped list;
  when it is full the retention rule (`keep-first-v0`, the present behaviour) is recorded, and every overflow is counted
  and logged once per commit ("memory full: N observations kept only in the episodic store"). Retention policies
  become replaceable later (recency, reservoir, per-family summaries).
- Episodes carry source, partition, values and the visible outcome; the partition rules are unchanged (judging,
  sealed and hidden refused). Existing checkpoints load unchanged; REI's first commit under the new code starts its
  store with the experiences it has from then on, and records that the earlier ones live only in the checkpoints.

### 35.2 Attempt traces and graded evaluation: design (2026-12-05; fixed before code)
Facts it rests on: `schedule.ResumableEnumerator._observe` receives, for every candidate, the key of its outputs on the
task's distinct visible inputs; acceptance is exact fit only; REI remembers problems, not attempts (32.4).
- **Tracing enumerator** (new module `exnihilo/traces.py`; `search.py` and `schedule.py` unchanged): a subclass
  whose `_observe` also compares each output with the target output case by case and records a **fit mask** (which
  visible cases this candidate gets right). Kept, bounded: for each distinct mask, the first program reaching it (so
  the smallest by enumeration order), up to 64 masks; the histogram of candidates by number of cases fitted; levels
  completed; candidates generated; outputs that raised (counted). Exact fit on every visible case remains the only
  acceptance; a mask is evidence for construction, never a substitute for correctness (Astra, (62)).
- **Off by default:** used only through `traces.reason_traced(...)`; `Genesis.reason` is unchanged, so every state
  hash and result stands. Overhead measured: candidates per second traced against untraced on the same tasks and
  seeds (same candidate sequence, so the comparison is exact).
- **Attempt record** (what REI will store per task, bounded): phases entered, levels and candidates, the mask
  histogram, the best partial programs (by number of cases fitted, ties by order), and a failure type: *no admissible
  representation*, *nothing fitted any case*, *partial fits only*, *depth budget exhausted*.
- **First measurement (reported, development only):** on EH2's DEV tasks and the public toy grid tasks of 33.6, how
  often an unsolved task has two recorded programs whose masks together cover every visible case: the size of the
  opening for explanation by cases (35.3, next), before anything is built on it.
- Tests: a toy family whose answer is one operator on some cases and another on the rest must yield complementary
  masks; masks must equal a direct per-case check; untraced and traced searches must visit the same candidates.

### 35.3 The first trace census (2026-12-05; DEV and public toy tasks; reported, no readings were fixed)
`exnihilo/traces.py` (tests first), `examples/trace_census.py` (committed before its run); local, 12 workers;
`results/trace-census-dev1-2026-12-05`. Plain forward search at 10 s on EH2's DEV tasks (20 per environment, the
streams of 28) and six public toy grid tasks (33.6). Masks over the distinct visible cases.

| environment | unsolved | partial fits only | nothing fitted | unsolved with two programs covering every case | best partial program (mean share of cases) |
|---|---|---|---|---|---|
| bits | 20 | 17 | 3 | 0 | 0.31 |
| grid | 20 | 16 | 4 | 0 | 0.35 |
| perm | 17 | 15 | 2 | **5** | 0.35 |
| poly | 20 | 11 | 9 | 0 | 0.12 |
| runs | 20 | 19 | 1 | **1** | 0.41 |
| null | 3 | 0 | 3 | 0 | 0 |
| toy grid | 4 | 0 | 4 | 0 | 0 |

- **Partial fits are common, complementary pairs are not.** 78 of the 97 unsolved non-null EH2 tasks leave pieces
  that fit some cases; only **6** have two kept programs that together cover every visible case (perm 5, runs 1). On
  this material, explanation by cases from *pairs of whole programs* has a small opening; Astra's hope that Genesis
  "has been constructing useful pieces for weeks" is true of pieces, not (mostly) of complementary pairs. Covers by
  three or more programs, and pieces that are *parts* of a solution rather than cases of it, are not measured yet.
- **Coverage is not solvability:** the six pairs still need a predicate that separates the cases from the input alone;
  35.3's next step (decomposition by cases) must find one or report that none exists in the budget.
- **The row operations on toy grids fit no case at all** (reverse each row, row sums, sort rows, first of each row):
  pieces do not even appear without element-kind typing; it is the type barrier of 33.6, not a depth one.
- **Overhead:** the traced search visits the identical candidate sequence on all 30 overhead tasks; 1.145 times the
  wall time at matched candidates (median); the median candidate ratio at matched 10 s is 1.0 (many of these tasks end
  early). The 64-mask cap was reached on one task (perm).
- **What it changes.** EH2's dominant failure is still representation (poly: 9 of 20 tasks fit nothing raw), which
  acquisition already addresses. Before building decomposition by cases on EH2, the same census on Rule et al.'s
  public list functions (the next agreed step) tells whether the opening is larger on material made for rule
  induction; pieces-as-parts (compositional decomposition, inverse subgoals) may be the larger opening.

### 35.4 Three forms of partial progress, and what comes next (2026-12-05; plan, not yet a frozen design)
Astra (outbox (64)): fit masks measure partial correctness *across examples* (A). Two other forms are unmeasured:
(B) a useful *intermediate computation* on the way to the output, which fits no example itself; (C) partial
correctness *within* a structured output. B is where forward construction and inverse reasoning could meet.
- **Next diagnostic (B), to be designed after reading the witness machinery** (`Genesis._backward`, the PROP
  witnesses): from the target outputs, apply the available inverse steps (witnesses) once or twice to get *subgoal
  behaviours* (what the value must be one or two steps before the output); then ask whether forward search has
  already produced a candidate with exactly that behaviour on the visible inputs. A hit is a meet-in-the-middle
  decomposition: forward program, then known steps to the output; exact validation of the composed program stays the
  only acceptance. This needs a bounded *semantic* trace (behaviours of candidates, indexed for lookup), not the
  one-program-per-mask trace: two programs with one mask can compute very different intermediate values. Costs of
  storing, retrieving and matching are charged; compared with forward search, existing backward search, and matched
  additional compute.
- **A on Rule et al.'s list functions** (public; frozen subsets before any adaptation; covers by three programs
  included where cheap) decides whether explanation by cases has practical headroom anywhere. Downloading the
  benchmark needs Frank's OK.
- **C** (within-output agreement) only where a domain gives it a natural meaning; no arbitrary distances.
- **Element-kind typing (34) proceeds in parallel**, not after decomposition: the toy row operations fit no case at
  all, so component operations cannot appear as pieces until it exists.
- **Not yet claimed:** that partial fits are useful knowledge (some are coincidences); whether pieces contribute to
  later solutions must be tested causally.
- **EDEN:** the interface contract was requested from the EDEN session (2026-12-05 23:45).

## 36. Rule et al.'s 250 list functions: acquired and frozen (2026-12-05; before any use)
- **Source:** Google's BIG-bench repository, `bigbench/benchmark_tasks/list_functions` (credited to Rule,
  Piantadosi and Tenenbaum; Apache-2.0), pinned at commit ead529883f0c5ae137d30132d491ebf0a7d17d70, fetched with
  Frank's OK. Stored in `data/rule-list-functions/` (git-ignored); every file's sha256 in
  `results/rule-list-functions-manifest-2026-12-05/manifest.json`.
- **Content:** 250 tasks, each with 32 input–target examples (lists of natural numbers written as strings). By the
  values present, 81 tasks use only 0 to 9 (the paper says 84; an IJCAI 2025 paper says 80; ours is measured).
- **Leak guard:** each `task.json` has a `description` that states the target function in words. No runner reads it;
  only the examples are parsed. The canary string asks that the data never appear in training corpora; it is not
  committed to git.
- **Frozen before any use** (`split.json`, seed 20261205): 50 development tasks, 200 evaluation tasks untouched until
  a design is frozen; per task, visible cases = examples 1 to 8, hidden = examples 9 to 32. Published reference
  points to compare against later: the paper's models and human data, and a 2026 preprint (42.3 % against a 33.0 %
  baseline on these tasks; its protocol must be matched before any comparison is claimed).

### 36.1 Trace census on Rule et al.'s development subset (2026-12-05; 50 tasks; reported, no readings were fixed)
`examples/rule_census.py` (committed before its run); local, 12 workers, plain forward search at 10 s from the
experiments' starting Genesis; `results/rule-census-dev1-2026-12-05`. Examples only, never the description.
- **14 of 50 solved** on the 8 visible cases, and all 14 also fit the 24 hidden cases. **35 unsolved:** 24 with
  partial fits only, 11 with nothing fitted. **1 error:** c242 ran out of memory during search (a value-size blow-up;
  recorded, not retried).
- **Covers:** 3 unsolved tasks have two kept programs covering every visible case, 2 more need three: **5 of 35
  (14 %)**, against 6 of 97 (6 %) on EH2. The best partial program fits on average 24 % of the visible cases.
  The mask cap was reached once.
- **Reading.** On material made for rule induction, explanation by cases has more room than on EH2, but it is still a
  minority of the failures; the majority (24 + 11) need something else: compositional decomposition (35.4 B), or
  vocabulary. 14 of 50 is our first number on a public benchmark, and it is *not* comparable to published figures
  until their protocol (examples shown, time, grammar) is matched. No evaluation task has been touched.

### 36.2 Benchmark integrity, and the memory error traced to a type-soundness bug (2026-12-05)
- **Sanitized inputs:** `examples/rule_sanitize.py` writes examples-only copies (parsed integer lists; no description,
  canary or name text) to `data/rule-sanitized/development/` and `.../evaluation/` (git-ignored; hashes in the
  manifest folder). Development runners read only the development folder from now on.
- **Resource exhaustion is an ordinary outcome:** `traces.search` catches MemoryError and records "resource exhausted
  (memory)"; the census denominator keeps such tasks (36.1 counts c242 among the 50).
- **The cause, found:** c242 fails deterministically at candidate 116,966, the program
  `d_mul(d_product(input), d_head(adjacent(input)))`. `d_head` is declared to return a number, but on a list of
  pairs it returns a pair; `d_mul` then computes (a large product) × (a list), which in Python repeats the list that
  many times: billions of elements. Not cumulative memory: profiled alone, c242 holds 21 MB after 25,000 candidates.
- **A type-soundness bug in the kernel's taught operators** (`exnihilo/substrates.py`: `d_head`, `d_last`, `d_nth`
  return elements of any kind under a `number` declaration; `d_mul`, `d_mod` and others accept whatever arrives).
  Correctness of accepted programs is not affected (every final program is checked on the cases and its output
  kind), but search wastes work on ill-typed programs and can crash. **The file is pinned by PREREG_PROP1A and
  PROP1A_EXT, so it is not edited.** Repair route: a new, versioned operator set (runtime-checked numeric operands,
  element operators that refuse non-numbers), default off, used only by new runners, with its effect on candidate
  counts measured. It joins element-kind typing (34), which addresses the same unsoundness from the type side.

### 36.3 Prior art read before designing decomposition: Hocquette and Cropper, IJCAI 2025 (read 2026-12-05)
"Relational Decomposition for Program Synthesis" (doi 10.24963/ijcai.2025/504; long version arXiv 2408.12212; code and
data github.com/celinehocquette/ijcai25-relational-decomposition), found by Astra (outbox (65)); read from the IJCAI
page, not reproduced.
- **Method:** each example is split into facts about single elements (input elements as background facts
  `in(id, index, value)`, output elements as positive examples `out(id, index, value)`, other values as negatives under
  a closed world); the ILP system Popper induces rules that explain each *output element* from input elements, with a
  small bias (addition, comparison). A prediction counts only if every output element is right.
- **List functions:** decomposed 27 % (1 min), 46 % (10 min), 52 % (60 min); undecomposed list representation 14 %
  (60 min); Rule's Hacker-Like 35 % (60 min). Protocol: leave-one-out cross-validation over a task's examples, 1 to
  60 minutes per task, three runs; sampled negatives for tasks 81 to 250.
- **What it means for us.** Their decomposition is *within the output* (Astra's form C), per element, and it roughly
  quadruples an undecomposed learner. Our Genesis searches whole-list to whole-list functions, the representation
  they found weakest. Element-level decomposition also connects directly to element-kind typing (34): rules over
  positions and values are what a typed map over elements would express.
- **Comparability:** our 14 of 50 (8 visible examples, 10 s, no cross-validation) is not comparable to their numbers.
  A fair comparison needs their protocol (or ours run on their system), the same tasks and disclosed budgets; their
  code requires Popper (SWI-Prolog); fetching and running it needs Frank's OK.
- **Design consequence (before any code):** the decomposition intervention should offer *element-wise*
  explanation (each output position explained from input positions and values) as one peer, beside the
  meet-in-the-middle composition of 35.4, not only explanation by cases.

## 37. A strict, versioned operator set: runtime type checks and preallocation bounds (2026-12-06; design fixed before code)
Why (36.2, Astra (66)): the taught operators can return values of a kind other than the one they declare, and an
ill-typed program can request billions of elements before any bound is checked. The files that define them are pinned
by preregistrations, so the repair is a new module, default off, used only by new runners.
- **`exnihilo/strict.py`, `installed('strict-v1')`:** a context entered after the substrate's operators are installed;
  it wraps entries of `cosmos.OPS` (the dictionary both the reference evaluator and PULSAR's fast path read at call
  time) and the number-only higher-order operators, keeping names and declared kinds, so programs are unchanged as data.
- **Runtime type checks:** every argument declared `number` must be a number (not a bool); every result declared
  `number` must be a number (so `d_head`, `d_last`, `d_nth` refuse non-numbers); `h_map`/`h_filter` bodies must return
  their declared kinds. A violation raises `TypeRejected` (a ValueError: an undefined output, as now).
- **Preallocation bounds,** checked *before* allocating: products and sums whose magnitude would pass the kernel's
  numeric bound (1e12); list results (concat, flatten, cons, snoc, zip) whose length would pass the kernel's item
  bound. A violation raises `ResourceRejected`.
- **Semantics preserved for well-typed programs:** every value a strict check refuses would have been refused by the
  kernel's own bounds after allocation, or was ill-typed; tests check identical outputs on well-typed programs.
- **Counted separately:** type rejections, resource rejections and ordinary budget exhaustion.
- **Measured (reported, development only):** Rule et al.'s 50 development tasks and EH2's DEV census tasks, strict
  against default: solves, candidates per second, rejections, and whether c242 still crashes. If some solves relied on
  ill-typed programs, that is reported, not hidden.

### 37.1 Strict operators on Rule et al.'s development tasks: results (2026-12-06; reported)
`exnihilo/strict.py` (5 tests), `examples/strict_compare.py` (committed before its run); local, 12 workers, both arms
on the same 50 tasks in one shuffled run, 10 s; `results/strict-compare-rule-dev1-2026-12-06`.

| arm | solved (visible) | valid on hidden | median candidates | type rejections | resource rejections | crashes |
|---|---|---|---|---|---|---|
| DEFAULT | 15 | 15 | 93,887 | (unchecked) | (unchecked) | 0 |
| STRICT (strict-v1) | 14 | 14 | 90,052 | 789,210 | 32,997 | 0 |

- **The one difference is speed, not types:** c004 was solved only by DEFAULT. Its program
  `d_drop(d_take(input, 7), 6)` is well-typed; given 20 s, STRICT finds the same program at the same candidate
  (94,605). In the 10 s run STRICT ran about 4 % slower (median candidates) and stopped just short. So no solve on this
  material relied on an ill-typed program.
- **What strict mode refuses is large:** about 790,000 evaluations with values of the wrong kind and 33,000 that would
  have exceeded the bounds, over 50 tasks. These are wasted work today; under strict mode they become cheap refusals,
  but they are still *generated*: the enumerator's declared types let them through. Pruning them at construction is
  what element-kind typing (34) and corrected declarations would do.
- c242 did not reach its crashing candidate this time (both arms stopped before candidate 116,966 under load); the
  strict test reproduces its program and shows the refusal before allocation.
- **Status:** strict-v1 is a safe default for new runners (no lost solve, about 4 % slower at matched time, no crash
  possible from that bug class). Registered as an experimental capability; EH2 and the ladder keep their pinned
  behaviour.

### 37.2 Review of Hocquette and Cropper's repository before asking to run it (2026-12-06; metadata and README only)
github.com/celinehocquette/ijcai25-relational-decomposition (last pushed 2025-05-15; about 35 MB; Prolog):
- **No licence** at the repository level (GitHub reports none; no LICENSE file). The bundled `popper/` directory carries
  its own LICENSE; Popper upstream (logic-and-learning-lab/Popper) is MIT. Their experiment scripts, encodings and
  data therefore come without reuse permission; Popper itself may be used.
- **Requirements:** SWI-Prolog 9.2 or later, Clingo 5.6.2 or later, janus-swi, pysat, bitarray; shell and Python
  drivers (`do_train.sh`, `do_test.sh`, `train.py`, `results.py`); their learned programs per task are in
  `programs/{domain}/{task}`.
- **Options, for Frank:** (a) install SWI-Prolog and Clingo and run upstream Popper (MIT) as a *taught, external*
  reasoning peer with our own element-wise encoding of the sanitized tasks, never their unlicensed scripts or data;
  (b) ask the authors about a licence before using their encodings; (c) compare only against their published numbers
  under a matched protocol. Nothing is fetched or run until Frank decides; any external solver runs in its own process,
  is resource-accounted, and is recorded as taught (not acquired).

### 37.3 Verifying strict-v1 further (2026-12-06; Astra's checks, outbox (67))
- **A semantic fault found and fixed:** strict `d_product` refused early on [10⁷, 10⁷, 0] (true product 0) and
  returned 0 itself on [0, 10⁹, 10⁹], where the original operator refuses (it accepts numbers below 10⁹ only). Strict
  mode is now a pure filter: it refuses early only where that is sound (non-zero integer factors, so magnitudes never
  decrease), and otherwise the original operator computes the result. Test: four product cases identical with and
  without strict mode (zero last, zero first, a factor below 1, small values).
- **Re-entrant:** an inner strict context is a no-op (operators are never wrapped twice; test). Not thread-safe by
  design (per-process operator table; runners use processes). An enumerator's caches must not span a change of mode;
  `traces.search` enters the context before creating the enumerator.
- **Library programs go through the checked operators** (test with c242's program as a library entry). Acquired
  *representations* (EH2 encoders, acquired bases) are Python functions outside the operator table and are not
  covered; their domain checks and the kernel's value bounds remain their guards.
- The 37.1 measurement used the earlier `d_product`; no solve in it involved a product with a zero factor (the one
  difference, c004, is take and drop), so its numbers stand.

### 37.4 Setting up upstream Popper as an external peer (2026-12-06; Frank authorised installing and running it)
- **Pinned:** Popper v4.4.0 (commit 860cd0deabf20f02934b3dbe147444e5f1207214; MIT; its setup file still says 4.2.0),
  chosen over v5.0.1 because v5 needs Python 3.14 and a C compiler, and v4.4 has the same requirements as Hocquette
  and Cropper's repository (SWI-Prolog 9.2 or later, Clingo, janus-swi, python-sat, bitarray).
- **Windows:** SWI-Prolog 11.0.1 installed with winget (it replaced an older SWI-Prolog that was installed but not on
  PATH); an isolated environment outside the repository (`%LOCALAPPDATA%/gravital/popper-env`, Python 3.12, clingo
  5.8.3, janus-swi 1.5.3, python-sat, bitarray, setuptools 75.8.0 for Popper's `pkg_resources`). **Popper cannot run
  natively on Windows:** it uses `signal.SIGALRM`, which Windows lacks. Not patched (third-party code stays as
  published).
- **Route:** WSL Ubuntu 26.04 (present, Python 3.14). Installing SWI-Prolog there needs sudo, which needs Frank's
  password; after that, the environment and pinned Popper install without sudo. Popper runs in its own process,
  reads only sanitized development tasks with our own element-wise encoding, never sealed material or REI's state, and
  is recorded as taught and external.

### 37.5 Popper runs (2026-12-06)
- **WSL Ubuntu 26.04:** Frank installed, as root, `swi-prolog-nox` (SWI-Prolog 9.2.9), `python3.14-venv` and
  `python3-dev`. Environment `~/gravital/popper-env` (Python 3.14): popper-ilp at commit 860cd0d (v4.4.0), clingo 5.8.3,
  janus-swi 1.5.3, python-sat 1.9.dev25, bitarray 3.12.5, setuptools 75.8.0. Script: `tools/popper_wsl_setup.sh`.
- **One build workaround:** janus-swi 1.5.3 does not compile with GCC's C23 default against SWI-Prolog 9.2's header
  (`(*pl_function_t)()` means "no arguments" in C23); built with `CFLAGS=-std=gnu17`. No third-party source changed.
- **Smoke test:** Popper's standard grandparent problem learned in 0.6 s (precision and recall 1.0 on its examples).
- **Next, designed before code:** our own element-wise relational encoding of the sanitized development tasks
  (never Hocquette and Cropper's unlicensed encodings), after checking from their paper how output length and
  negatives are handled at test time, so that the protocol difference is known before any number is compared.
- **Protocol detail, read in their `test.pl` (to understand the protocol only; nothing copied, the repository has no
  licence):** a test example counts as correct when every positive fact `out(id, position, value)` of that example is
  entailed and no negative fact is. The output *positions* come from the test example, so their learner is told each
  output's length and fills the positions; Genesis must produce the whole output list, length included, a stricter
  test. For tasks 81 to 250 the negatives are sampled (10,000 per task), so a program that also derives an unsampled
  wrong value could still pass. The paper does not state the number of training examples per list task beyond
  leave-one-out cross-validation. Any comparison must either give Genesis the output length or score Popper on whole
  outputs; both will be reported.

## 38. Popper as a standalone external baseline on Rule et al.'s development tasks: design (2026-12-06; fixed before code)
Our own element-wise encoding (after Hocquette and Cropper's idea, none of their encodings or scripts), upstream
Popper v4.4.0 in WSL (37.5), sanitized development tasks only. Popper is taught and external, never REI's acquisition.
- **Learning data per task:** the 8 visible examples. Background facts `in(E,I,V)` (example E, input position I,
  value V) and `inlen(E,N)`; positives `out(E,I,V)` for every output element; negatives `out(E,I,W)` for every other
  value W in the task's value range (0 to 9 if every visible value is a digit, else 0 to 99). Output lengths of the
  training examples are visible to the learner only through the positives.
- **Bias (taught, fixed for all tasks):** head `out/3`; body `in/3`, `inlen/2`, `succ/2`, `add/3`, `lt/2`,
  `eq/2` over integers 0 to 99 (arithmetic defined in the background with input-only directions so every call is
  ground); Popper's default limits otherwise. One bias for all tasks, written before any result.
- **Budgets:** 10 s per task (Genesis's budget in 36.1 and 37.1) and 60 s, each task in its own process.
- **Scoring on the 24 hidden examples, two ways, both reported:** *positions given* (their protocol: for each output
  position of the hidden example, the program must derive exactly the right value and no other) and *whole output*
  (Genesis's standard: the derived positions must be exactly 0 to length − 1, with the right values; deriving a value
  beyond the length or missing one fails). A task counts as solved if all 24 hidden examples pass.
- **Comparison, reported not judged:** Genesis's 15 (default) and 14 (strict) of 50 at 10 s on whole outputs (37.1).
  Nothing about the evaluation subset; no tuning of the bias on these results before a frozen design.
- **Amendment before any result (smoke test):** Popper 4.4 raises a KeyError on its internal `neg_fact` literal when the
  bias declares argument directions and the negatives are plain facts. Directions are dropped from the bias; the
  arithmetic background predicates already fail on unbound arguments (`integer/1` guards), so every call stays safe.

### 38.1 Popper standalone baseline: results (2026-12-06; development tasks; reported)
`examples/popper_baseline.py` (committed before its run, with the amendment); WSL, 8 workers;
`results/popper-baseline-rule-dev-{10s,60s}-2026-12-06`.

| | learned a program | solved, positions given | solved, whole output |
|---|---|---|---|
| Popper 10 s | 41 of 50 | 3 | 0 |
| Popper 60 s | 45 of 50 | 3 | 0 |
| Genesis 10 s (37.1, default) | (15 found) | (n/a) | **15** |

- **With our encoding, Popper is far behind Genesis.** It finds *some* program for most tasks, but those programs fit the
  8 visible examples without generalising to the 24 hidden ones; the 3 tasks it solves (positions given) are all
  solved by Genesis too; on whole outputs it solves none (e.g. `out(E,I,V) :- in(E,I,V)` is right element by element
  but derives positions beyond the output's length).
- **This measures our encoding and bias at least as much as Popper.** Hocquette and Cropper's 52 % (60 min) uses an
  engineered encoding and bias, leave-one-out over more examples, and up to an hour per task; ours is one generic bias,
  8 examples, 10 to 60 s. Their encodings are unlicensed; asking the authors for a licence remains open (Frank).
- **Consequence for the plan.** A Popper peer is not worth integrating with this encoding. Relational decomposition
  stays a candidate *idea* (output length plus per-position rules, learned by cooperating peers), but the next gains
  for REI should come from the changes measured to matter on this material: element-kind typing and a general map
  (34), pruning ill-typed construction (37), compositional decomposition (35.4), and orchestration by REI's own
  self-knowledge, each judged on the 50 development tasks, then once on the 200 evaluation tasks when frozen.

## 39. Sprint: make REI smarter and more efficient, measured (2026-12-06; plan)
Frank: "make REI / Cosmos SMART (and efficient) soon". One instrument, one baseline, steps that each must earn their
place. **Instrument:** Rule et al.'s 50 development tasks (sanitized), whole outputs, 10 s per task, both arms in one
shuffled run. **Baseline:** Genesis 15 of 50 (37.1). **Final judgement:** once, on the 200 frozen evaluation tasks,
after the sprint's design is frozen; EH2 and REI's lineage as secondary checks.
| step | change | why it should help (evidence) | kept if |
|---|---|---|---|
| S1 | element-kind typing and a general map/filter (34) | row and element operations fit no case today (35.3, 33.6) | +2 tasks or more, no loss |
| S2 | refuse ill-typed construction, not only execution (37) | ~790,000 wasted evaluations on 50 tasks (37.1) | candidates/s up, no loss |
| S3 | meet in the middle: forward behaviours × inverse subgoals (35.4 B) | depth is the limit (33.5); pieces are common (35.3) | +2 tasks or more |
| S4 | REI's orchestration: self-knowledge chooses among peers (enumerate, phases, decomposition) per task features | experience ordering paid on EH2 (28.1) | beats the best single peer at matched time |
| S5 | REI lives the development tasks as sessions (traces, failures kept), then retrospective passes on its failures | 35.2, 32.x | later sessions solve more of its own unsolved memories |
Each step: design fixed before code, default off, state hash checked where the kernel is touched, results recorded
whether they help or not. Efficiency is measured alongside: candidates per second, memory, acquisition cost.

### 39.1 Revised acceptance (Astra, outbox (68); before any sprint step)
- A step is **kept** if it does any of: raises solves; keeps solves while cutting computation or memory; expands what
  can be expressed (public toy examples); enables a later step; improves a developmental or architectural capability
  the benchmark does not capture. *Engineering acceptance* and *demonstrated scientific improvement* are reported
  apart.
- Controls: strict-v1 (14) beside the historical default (15); run-to-run variation at 10 s (the 14 versus 15
  difference) is reported, not read as an effect.
- Five dimensions tracked: capability, efficiency (CPU and memory per solution), generalisation, development
  (benefit of accumulated experience) and cooperation (problems solved only by combining mechanisms).
- S4 compares, at a matched total budget per task: the best single mechanism, fixed allocation, allocation by task
  features, experience-based allocation, and cooperative use; REI may decline to invoke a mechanism. A sixth step,
  S6, is the single frozen evaluation on the 200 held-back tasks.
- Popper: kept as a recorded negative result for our encoding; at most an inexpensive complementarity check, no
  integration without evidence it contributes something Genesis lacks.

### 34.1 S1 and S2, design fixed before code (2026-12-06; replaces the draft of 34 where they differ)
Read first (`exnihilo/search.py`, pinned): higher-order bodies come from per-(input kind, output kind) pools built
only for number elements (`if fin != 'number': pools = []`), so no body can act on a row; `run()` uses `self.pools`
if already set. Nothing pinned is edited.
- **New module `exnihilo/typed.py`**, default off:
  - `installed()`: a context adding three higher-order operators whose element is a *list*: `e_map` (row → row),
    `e_mapn` (row → number), `e_filter` (row → bool), each with a runtime element check (an element that is not a list
    raises, as strict-v1 does).
  - Their body pools: the same count-capped, deterministic enumeration `search.make_pools_count` uses, run over a fixed
    sample of 40 small integer rows (seeded; lengths 0 to 8, values 0 to 9), bodies of at most 3 operators, no
    higher-order inside bodies. Built once per process; build cost reported.
  - `TypedEnumerator` (a `traces.TracingEnumerator`): supplies number pools (as today) plus the row pools, and records
    each new behaviour's **observed fine kind** from its outputs on the visible inputs (`number`, `bool`, `list<number>`,
    `list<list<number>>`, `list` mixed or empty). **S2:** when building a candidate it skips argument combinations whose
    observed fine kind cannot fit the operator (a numeric argument that is never a number, a row operator over a list
    whose elements are not lists, a numeric list operator over a nested list), and counts the skips.
- **Not changed:** the coarse kinds, the operator table, Genesis. Strict-v1 stays on as the runtime guard.
- **Measures:** the six public toy grid tasks (33.6) first (do row operations become reachable?), then Rule et al.'s
  50 development tasks, arms in one shuffled run: STRICT (control), TYPED (S1 + S2, strict on), TYPED-NOPRUNE (S1
  only). Reported: solves on whole outputs, candidates per second, construction skips, runtime type rejections avoided,
  memory. Kept by the rule of 39.1.

### 34.2 S1 and S2 results (2026-12-06; development tasks; acceptance by 39.1)
`exnihilo/typed.py` (4 tests), `examples/typed_compare.py` (committed before its run); local, 12 workers, three arms
in one shuffled run, 10 s; `results/typed-compare-rule-dev1-2026-12-06`.
- **Public toy grids (S1's expressiveness check):** all four row operations, unreachable in about 100,000 candidates
  before, are found in under 500: `e_map(reverse)`, `e_mapn(sum)`, `e_map(sort)`, `e_mapn(d_head)`. Row body pools
  cost about 0.3 s once per process.

| arm | solved (all valid on hidden) | median candidates | construction skips | runtime type rejections |
|---|---|---|---|---|
| STRICT (control) | 14 | 87,560 | 0 | 778,113 |
| TYPED (S1 + S2) | 15 | 89,381 | 90,864 | 771,045 |
| TYPED-NOPRUNE (S1 only) | 16 | 93,373 | 0 | 891,155 |

- **S1 kept (engineering acceptance and one real new solve):** c176 is solved only with the row operators,
  `e_mapn(sum, adjacent(input))` ("sum each adjacent pair"), valid on all 24 hidden examples. TYPED-NOPRUNE's other
  extra solve (c004) is the known timing case (37.1), not an effect. Rule's development tasks are mostly flat lists, so
  the gain on this instrument is small; the expressiveness gain on nested data is large.
- **S2 as built is not effective:** it skips 91,000 constructions, but runtime type rejections fall by under 1 %
  (778,113 to 771,045). The bulk of the wasted evaluations comes from candidates the observed-kind rule cannot see in
  advance (arguments whose observed kind is mixed or partly undefined, and operators whose own result is ill-typed,
  such as `d_head` on a list of pairs). S2 is not kept as a default; finding where the rejections arise is the next
  diagnostic before any other pruning rule.
- Solves on the instrument: 14 (control), 15 and 16, within run-to-run variation except c176.
- **Scope, stated precisely (Astra, (69)):** S1 implements *row-specialised* higher-order construction (higher-order
  operators whose element is a list, with body pools built over sample integer rows). It is **not** the general,
  compositional `List<T>` type system of 34: there are no kind terms in the kernel, no arbitrary element kinds or
  nesting depths, and no programs as values. That system remains to be built.

### 34.3 Where the wasted evaluations come from, and S2-v2 (2026-12-06; design fixed before the run)
Refusal histogram (strict-v1 with per-refusal detail; 20 development tasks, 10 s; plain search;
`results/strict-rejections-rule-dev-2026-12-06/histogram.json`): 236,422 refusals, **97 % from three operator
contracts**: `d_product` over lists whose elements are not numbers (38 %), `d_head` (28 %) and `d_last` (27 %) returning a
list where a number is declared; the rest under 3 % each. These operators are declared over any list but are valid
only on lists of numbers.
- **Why S2 missed them:** its rule did not count `d_head`, `d_last`, `d_nth` as numeric-list operators, and a candidate
  that returns an empty list on one visible input and a list of pairs on another was observed as "mixed", which the
  rule lets through.
- **S2-v2 (versioned; v1 kept):** those three join the numeric-list operators, and an empty-list output fits any
  `list<...>` kind when the other outputs agree. Measured as TYPED-v2 against STRICT and TYPED-NOPRUNE (S1) in one
  run on the 50 development tasks; kept if it keeps solves and cuts refusals or raises candidates per second.

### 34.4 S2-v2 results (2026-12-06; development tasks; acceptance by 39.1): kept
`examples/typed_compare.py --arms STRICT,TYPED-NOPRUNE,TYPED-V2` (committed before its run); local, 12 workers, one
shuffled run, 10 s; `results/typed-compare-rule-dev2-2026-12-06`.

| arm | solved (all valid on hidden) | median candidates | construction skips | runtime type rejections |
|---|---|---|---|---|
| STRICT (control) | 14 | 86,527 | 0 | 779,496 |
| TYPED-NOPRUNE (S1) | 15 | 91,807 | 0 | 908,381 |
| **TYPED-V2 (S1 + S2-v2)** | **16** | 87,637 | 148,136 | **425,063** |

- **Kept (efficiency, no loss):** the corrected contracts halve the wasted evaluations (−53 % against S1 alone, −45 %
  against the control) and lose no solve. Extra solves against the control: c176 (row operators, S1) and c004 (the known
  timing case). The diagnosis was the point: one histogram found that three contracts caused 97 % of the waste.
- **Current best configuration for new runners:** strict-v1 + S1 row operators + S2-v2 pruning, forward search with
  traces. 16 of 50 development tasks on whole outputs at 10 s (baseline 15; run variation about ±1).
- **REI does not have it yet.** REI reasons through Genesis's scheduled search (forward plus backward witnesses), while
  this configuration is forward-only in `typed.search_typed`. Teaching it to REI needs the typed enumerator inside the
  scheduled search (a new reasoning path, recorded as a taught migration), checked to reproduce REI's earlier sessions
  when switched off.
- **REI's grid memories (Astra's retrospective idea):** REI's memory before 35.1 kept deduplicated *values*, not
  input–output pairs; only 2 of its 20 grid tasks were stored complete enough to recover the pairs without guessing,
  and EH2's grid values are flat lists of 16, so row operators would not apply directly. A retrospective pass on those
  memories would rest on reconstruction, which is not done. The episodic store (35.1) keeps pairs in order from now on,
  so a new grid session now makes a real retrospective possible later.

## 40. One reasoning interface for the experiments and for REI (2026-12-06; design fixed before code)
Astra (outbox (70)): mechanisms land in separate runners while REI keeps reasoning the old way. A small shared
interface, used by both, before S3.
- **`exnihilo/reasoning.py`:** a registry of *peers*, each a taught, versioned mechanism with one call
  `run(genesis, task, seconds) -> Attempt`. An Attempt holds: peer and version, provenance (`taught`), the program found
  (or none), whether it fits every visible case (checked by the interface itself in the peer's execution context),
  the partial-progress record when the peer has traces (35.2), and costs: wall, CPU (process time) and peak memory
  (tracemalloc, optional). First peers, wrapping what exists without changing it: `scheduled-v1` (Genesis's scheduled
  forward and backward search, as REI uses today) and `typed-v1` (S1 + S2-v2 + strict, forward with traces).
- **`solve(genesis, task, seconds, plan)`:** runs peers in the order and time shares of a plan (a fixed split now; S4
  will let REI choose), stops at the first program that fits the visible cases, and returns the program, an executor
  for it (with the right operator context), and every Attempt. Unused time flows to the next peer.
- **REI:** a taught migration records the interface and its peers; `rei_live.py` uses `solve` for its raw-search
  share only if the lineage was taught it (so sessions 1 to 4 stay reproducible: without the migration the old path
  runs unchanged). Representation phases keep their coded search.
- **Structured episodes (first step of Astra's memory components):** each experience may carry `objective`
  (what was asked: produce outputs for visible inputs), `actions` (the peers and phases tried, in order, with their
  costs) and `outcome` (visible fit), besides the visible input–output pairs in order. Expectations and reflections
  are not yet recorded; not claimed.
- **Efficiency, measured before claiming it:** the typed peer against the strict scheduled peer on the 50 development
  tasks: CPU per task, candidates per CPU second, peak memory, solves.
- Then REI is taught (checkpoint 8) and lives a fresh grid session (DEV, new draw) whose episodes store pairs and
  attempts, so a retrospective pass becomes possible later.

### 40.1 The interface measured, and a correction to the sprint's baseline (2026-12-06)
`exnihilo/reasoning.py` (4 tests), `examples/reasoning_compare.py` (committed before its run); local, 12 workers, one
shuffled run, 10 s per task, warm-up per worker; `results/reasoning-compare-rule-dev1-2026-12-06`.

| plan | valid on hidden | fit visible | CPU per task | candidates per CPU second | median peak memory (10-task subset) |
|---|---|---|---|---|---|
| SCHEDULED (scheduled-v1: Genesis's forward and backward search) | **17** | 20 | 6.5 s | 8,631 | 3.5 MB |
| TYPED (typed-v1: S1 + S2-v2, forward) | 15 | 15 | 7.6 s | 9,096 | 4.4 MB |
| SPLIT (scheduled 0.5, then typed 0.5) | 17 | 20 | 6.4 s | 10,325 | – |

- **Correction:** the sprint's baseline (15, 39) was *forward-only* enumeration. Genesis's own reasoner, which REI
  uses, adds backward search with acquired witnesses and solves **17** of 50; it also has **3 overfits** (programs that
  fit the 8 visible examples and fail on hidden ones), which the forward-only runs did not show. The sprint's
  baseline is now 17 (scheduled-v1), and overfitting is tracked from here on.
- **The peers are complementary:** scheduled alone solves 4 that typed does not (c067, c084, c132, c243); typed alone
  solves 2 (c072, c176); **the union is 19**. A fixed half-and-half split reaches only 17 (typed won one task, but
  scheduled lost its share of time). That gap, 17 against 19 at the same budget, is S4's opening: an allocation that
  knows which peer fits which task.
- **Efficiency, measured rather than inferred from rejections:** typed's candidates per CPU second are 5 % higher than
  scheduled's despite its strict checks (the S2-v2 pruning pays for them); memory stays small (median peaks of 3.5 to
  4.4 MB). Halving runtime rejections did not halve CPU, as Astra cautioned; the gain is modest.

## 41. S3, revised after reading the witness machinery: typed forward search feeding the existing backward search (2026-12-06; design fixed before code)
Read first (`Genesis._reason_scheduled`, `_backward_in`, `exnihilo/backward.py`): the scheduled reasoner *already* meets
in the middle. Forward search builds a table of reached behaviours (`backward.build_table(e)`); acquired witnesses
invert the target outputs into subgoals up to depth 3 and look them up in that table (PROP-1A, SEL-1). That is why
scheduled-v1 solves 17 against 15 for forward-only search (40.1). So S3 needs no new decomposition mechanism yet; the
gap is that S1 and S2-v2 live only in the forward-only peer.
- **New peer `scheduled-typed-v1`** in `exnihilo/reasoning.py`: Genesis's scheduled plan (P20-50-30, selector sel1gi,
  the same witnesses), but its forward enumerator is the TypedEnumerator (row operators, S2-v2 pruning, strict-v1,
  traces), so the backward search can meet behaviours built with row operators. A copy of the scheduled loop in the
  new module; Genesis is not changed.
- **Arms (Rule et al.'s 50 development tasks, 10 s, one shuffled run):** SCHEDULED, TYPED, SCHEDULED-TYPED. Reported:
  solves on hidden examples, overfits (fit visible, fail hidden), solves found by the backward phase, candidates per CPU
  second, and the union of SCHEDULED and TYPED (19 in 40.1) as the reference a cooperative peer should approach.
- **Kept if** it reaches at least the better single peer with no new overfits, or adds solves neither peer finds alone
  (cooperation, by 39.1).

### 41.1 S3 results (2026-12-06; development tasks; acceptance by 41 and 39.1)
`examples/reasoning_compare.py --arms SCHEDULED,TYPED,SCHEDULED-TYPED --no-memory` (committed before its run); local,
12 workers, one shuffled run, 10 s; `results/reasoning-compare-rule-dev2-2026-12-06`.

| peer | valid on hidden | overfits | solved by the backward phase | candidates per CPU second |
|---|---|---|---|---|
| scheduled-v1 | 18 | 3 | 8 | 9,213 |
| typed-v1 | 16 | 0 | 0 | 9,666 |
| **scheduled-typed-v1** | **18** | 3 | 8 | 7,090 |

- **Engineering acceptance, no cooperative gain yet.** The combined peer equals the better single peer (18) with no new
  overfits; it gains c176 (row operators through the scheduled plan) and loses c004 (the known timing case, now
  costlier because the typed enumerator inside the scheduled loop runs 23 % fewer candidates per CPU second). It
  solves nothing that neither peer solves alone, so the backward search did not yet meet any row-operator behaviour
  it could not meet before.
- **Two facts that point to S4:** scheduled-v1 solved 18 here and 17 in 40.1 (run variation); the **union of
  scheduled-v1 and typed-v1 is 20** in this run. c072 is solved only by typed-v1 alone, because it needs the whole 10 s
  of forward search, which the scheduled plan splits; c067, c084, c132 and c243 only by scheduled-v1, 8 tasks of its 18
  by the backward phase. The best single peer leaves 2 of 20 on the table: choosing the right peer per task is worth
  more now than combining them.
- **Overfitting appears with backward search:** 3 programs fit all 8 visible examples and fail on hidden ones, both
  scheduled peers, none for forward-only typed. A guard (preferring simpler programs, or checking on held-out visible
  cases) belongs to S4's validation, not to more search.

## 42. Competing explanations, and a small S4 (2026-12-06; design fixed before code)
**Overfitting diagnostic (development tasks, programs read from re-runs):** all three overfits come from the backward
phase (c028, c072, c124), and the programs are long (13, 11 and 9 nodes), assembled from witness subgoals. On c072 the
forward-only typed peer finds a correct program of 7 nodes, `flatten(zip(input, concat(input, adjacent(input))))`;
stopping at the first fit (the backward one) loses it. On c028 and c124 no peer finds a correct program in 10 s.
- **Competing explanations (Astra, (71)), smallest form:** `solve(..., mode='compete')` runs every peer of the plan in
  its share even after a fit, keeps every program that fits the visible cases, and returns the *simplest* (fewest
  nodes; ties: forward before backward, then plan order). It also reports whether the kept explanations *disagree*
  on a fixed set of 20 probe inputs derived from the visible inputs alone (each visible input reversed, rotated and
  with its last element dropped; no hidden case is used), as a signal of uncertainty. Cost: the whole budget is spent
  on every task; charged.
- **Small S4 (Astra: keep it small):** one unlearned heuristic plan, typed first then scheduled (forward-only search
  cannot overfit by the backward route and is cheap to try first), against the strongest single peer and the fixed
  split. No learned selector in this step: the measured headroom is two tasks.
- **Arms (50 development tasks, 10 s, one shuffled run):** SCHEDULED (first fit; the strongest peer), SPLIT
  (scheduled 0.5 then typed 0.5, first fit), HEUR (typed 0.5 then scheduled 0.5, first fit), COMPETE (scheduled 0.5 and
  typed 0.5, both always run, simplest fit kept). Reported: valid on hidden, overfits, disagreement flags and whether
  they mark the overfits, CPU per task.
- **Kept if** COMPETE removes overfits without losing valid solves, or HEUR beats SCHEDULED; recorded either way.

### 42.1 Results (2026-12-06; development tasks; acceptance by 42)
`examples/reasoning_compare.py --arms SCHEDULED,SPLIT,HEUR,COMPETE --no-memory` (committed before its run); local, 12
workers, one shuffled run, 10 s; `results/reasoning-compare-rule-dev3-2026-12-06`.

| arm | valid on hidden | overfits | disagreement flags | CPU per task |
|---|---|---|---|---|
| SCHEDULED (best single peer, first fit) | 18 | 3 | – | 6.5 s |
| SPLIT (scheduled 0.5, typed 0.5, first fit) | 17 | 3 | – | 6.4 s |
| HEUR (typed 0.5, scheduled 0.5, first fit) | 18 | 2 | – | 7.0 s |
| COMPETE (both always, simplest fit) | 18 | **2** | 1 (on no overfit) | 7.7 s |

- **Simplicity guards where an alternative exists:** COMPETE gains c072 (the 7-node forward program beats the 11-node
  backward overfit, as diagnosed) and c176, and loses c084 and c004, which need the scheduled peer's whole budget. Net:
  equal solves, one overfit fewer, 19 % more CPU per task (the whole budget is always spent).
- **The disagreement signal did not catch any overfit**: on the overfit tasks only one explanation was ever found, so
  there was nothing to disagree with. Competing explanations need *more than one* explanation; with these peers they
  rarely coexist.
- **Allocation (small S4):** the unlearned heuristic equals the strongest peer (18) with one overfit fewer; the fixed split
  is a task below. As Astra expected, selection among these two peers has little to give; the general mechanism (plans,
  compete mode, costs) stays in the interface for more diverse peers.
- **Recorded and closed for now.** Not kept as defaults: neither arm beats the strongest peer on solves. Kept as
  interface capabilities: `mode='compete'`, probe-based disagreement. The sprint turns to making REI a better learner
  (first-class programs, general types, acquired control structures), per Astra (71).

## 43. First-class programs, minimal and general (2026-12-06; design fixed before code)
Astra (outbox (72)): programs that operate on programs, available to *ordinary construction inside Genesis*, not only
to developers. `cosmos.py` is pinned (PROP1A, PROP1A_EXT), so no new kernel kind is added.
- **Program values:** a tagged record `{"__program__": P}`, P being the existing JSON program representation (the same
  one the enumerator builds). Kind `record` to the kernel; every program operator checks the tag and that P is a
  well-formed, size-bounded program (`cosmos.size`).
- **`exnihilo/programs.py`, `installed()`** (a context like the row operators; default off), operators the enumerator
  can compose like any other:
  - inspect and extract: `p_size` (record → number: nodes, the cost estimate), `p_head` (record → text: the operator
    at the root), `p_args` (record → list of program records), `p_arg0` (record → record: first argument);
  - construct and compose: `p_wrap` (text, record → record: apply a named unary operator of the table to P),
    `p_compose` (record, record → record: F after G, G substituted for F's input), `p_subst` (record, record, record →
    record: replace every occurrence of one subprogram by another);
  - check and run: `p_typeok` (record → bool: P is well-typed on a list input), `p_eval` (record, list → list: run P on
    a value through the trusted evaluator), `p_agree` (record, record, list → bool: equal outputs on a list of inputs:
    finite-domain agreement, never called equivalence).
- **Boundaries:** programs are data run only by `cosmos.execute`; no Python evaluation, host access or change to the
  operator table; operator names in `p_wrap` must already be in the table. **Transitive bounds:** evaluation inside
  evaluation is limited to depth 2, and a shared budget of 4,096 evaluated nodes spans all nested evaluations of one
  top-level execution (counted with the kernel's own work meter); exhaustion refuses, like any bound.
- **Registration** of a constructed program is not an operator (it is a side effect): the organism's runner registers a
  program only after validation, with provenance, through the lineage (32).
- **Tests:** tag and size checks; `p_compose` and `p_subst` semantics against direct substitution; `p_eval` equals
  `cosmos.execute`; depth and transitive budget refusals; the table restored after the context; the enumerator can
  build and run programs over program-valued inputs (a toy task: "given a program, return its argument").
- **Next (43.1, designed after this works):** a first acquisition of a *program transformation* by the organism, with
  targets the organism did not receive from us. Candidate source: Cosmos's own mined behaviour-preserving laws (OB2)
  as training pairs, judged on held-out laws and on unfamiliar programs.

### 43.1 First acquisition of program transformations: design (2026-12-06; fixed before code; development)
The material is acquired, not supplied by us: Cosmos's own 5,231 certified behaviour-preserving laws (OB2,
`results/ob2-factorial-2026-12-02/laws.json`), each a pair (longer program, shorter program with the same behaviour on
Cosmos's certification domain), all chains of unary operators; 1,927 drop one operator, 3,304 drop two.
- **Task for Genesis:** inputs are quoted longer programs, outputs the quoted shorter ones (program values, 43). A
  transformation is a Genesis program over the `pg_` operators, found by ordinary search; nothing about law shapes
  is given.
- **Explanation by cases (35.3) does the grouping:** one search on a training sample is not expected to find a single
  program for all laws; its trace keeps the programs that fit subsets of the laws (fit masks). Each kept program that
  fits at least 5 % of the training sample becomes a *candidate transformation*; no family labels are supplied.
- **Validation per application (sound by test, not by proof):** a transformation T is applied to a program P only if
  `pg_agree(T(P), P, probes)` on 16 probe lists (seeded, fixed) and T(P) is smaller; otherwise P is left unchanged.
- **Splits (seeded):** 400 training laws, 2,000 held-out laws; unfamiliar programs: 500 random unary chains of 3 to 6
  operators drawn from the same operator table (programs Cosmos never certified).
- **Measures:** on held-out laws, the share whose shorter side is reproduced exactly; on unfamiliar programs, how often a
  transformation fires, size reduction, and *finite-domain* agreement on 32 fresh lists (never called equivalence);
  costs of acquisition (search), validation and application. Controls: the identity (no transformation) and
  OB2's own root-level law matcher (a lookup of the mined laws, the conventional method).
- **What would count:** transformations the organism built itself from acquired laws, which generalise to held-out laws
  and simplify unfamiliar programs at a cost below what they save. Not claimed: mathematical equivalence, or a
  methodological improvement of reasoning (a later step: using such transformations inside search).
- **Amendments before any code (Astra, outbox (73)):**
  - *Controls:* identity; LOOKUP-400 (the same 400 training laws, applied as OB2 applies laws: a program whose operator
    chain begins with a law's longer side gets that prefix replaced by the shorter side); ACQUIRED (Genesis's
    transformations, from the same 400 laws); LOOKUP-ALL (all 5,231 laws: a full-library reference, not a matched arm).
  - *Validation:* an application counts only if T(P) is smaller and agrees with P on the 16 *validation* probes, with
    both defined on at least 8 of them (two failures do not count as agreement). *Final evaluation* uses 32 different
    probe lists (another seed). Validation CPU is charged, nested evaluation included.
  - *Reported apart:* the laws (Cosmos's discoveries), the `pg_` operators and the validation procedure (taught by us),
    and the transformations (constructed by Genesis). Storage: JSON bytes of each arm's knowledge. Structural overlap:
    the share of held-out laws whose outer two operators also open some training law. This first test is instance
    generalisation only; structural, operator, compositional and methodological generalisation come later.
  - *Search budget:* 120 s of plain forward search (traced) on the 400 training laws as cases; candidate
    transformations = kept programs fitting at least 20 of the 400 (5 %).

### 43.2 Results (2026-12-06; development; reported as designed): **no transformation acquired; the cause is depth**
`examples/transform_acquire.py` (committed before its run); local, one process, 120 s search;
`results/transform-acquire-dev1-2026-12-06`.

| arm | held-out laws simplified (of 2,000) | shorter side reproduced exactly | unfamiliar programs simplified (of 500) | of those, agree on 32 final probes | knowledge stored |
|---|---|---|---|---|---|
| IDENTITY | 0 | 0 | 0 | – | 0 |
| LOOKUP-400 (same 400 laws) | 97 | 16 | 13 | 7 | 28 KB |
| ACQUIRED | 0 | 0 | 0 | – | none |
| LOOKUP-ALL (5,231 laws, reference) | 2,000 | 2,000 | 153 | **53** | 368 KB |

- **No transformation was acquired.** 40,387 candidates, 3 levels; only 4 distinct fit patterns, none covering 5 % of the
  training laws. Diagnostic afterwards (my analysis, not the organism's): "keep the outer operator, drop the next two",
  `pg_wrap(pg_head(x), pg_arg0(pg_arg0(pg_arg0(x))))`, fits **247 of the 400** training laws, and "keep the outer
  operator, drop the next one" fits 73; they need 5 and 4 operators, and search reached 3 (each candidate is checked
  on 400 laws, about 340 candidates per second). The transformation is expressible but too deep: depth again, as in
  33.5, not vocabulary.
- **Cosmos's laws are not sound under substitution.** Certified on the input itself, a law applied by prefix to an
  arbitrary program (OB2's way) gives the same behaviour on the final probes in only 53 of 153 rewrites (35 %), and
  7 of 13 for the 400-law lookup. A validated application step, as ACQUIRED has, is necessary for any use of these laws.
- **Structural overlap:** 77 % of held-out laws share their outer two operators with some training law; this would have
  been instance generalisation only.
- **Next, design first:** reach depth 5 without brute force. Candidates: search on a small sample of laws (cost per
  candidate falls with the number of cases), then grow; meet in the middle with witnesses for the `pg_` operators;
  and the scheduled peer, whose backward phase is how Genesis already reaches deeper programs. Comparing those is the
  next experiment; the 400/2,000 split and the controls stay.

### 43.3 Correction to 43.2: Cosmos's laws are sound where they apply; my measure mixed three things (2026-12-06)
Audit (Astra, outbox (75)) of the 153 rewrites LOOKUP-ALL made on unfamiliar programs, judged on the 32 final probes:
**0** gave different outputs where both programs were defined; **53** agreed with good evidence (both defined on 16 or
more probes); **73** agreed but on too little evidence (most random operator chains are undefined on plain integer
lists); **27** changed *definedness*: the law's variable is declared a list (OB2: "X of kind list"), but the prefix
matcher instantiated it with a non-list (e.g. `d_k3(reverse(d_min(…)))` → `d_k3(d_min(…))`: `reverse` of a number fails,
the rewritten program does not).
- **Corrected reading:** the laws are sound on their stated domain; what failed is applying them where the variable is
  not a list. 43.2's "35 % agree" counted insufficient evidence and domain violations as failures; it is withdrawn.
  Kept from 43.2: validation must check the law's domain (here the kind of the matched subprogram) before use.
- **Earlier experiments:** OB2's own audit already counted this effect: 60 false skips among 36,519 law matches (0.16 %)
  on its development tasks (`results/ob2-0-2026-12-02.json`, coverage), consistent with domain violations. Its
  conclusion (sound, about 11 % of executions skipped, no solve gain) stands.
- Three grades are kept apart from now on (Astra): observed regularity, empirically validated on a stated domain, and
  proven. Laws used to *prune* need the domain check; laws used to *propose* do not.

### 43.4 Progressive evaluation for transformation acquisition: design (2026-12-06; fixed before code)
- **PROG-k:** the search's cases are a seeded sample of k of the 400 training laws (k = 32 or 64), so each candidate
  costs about 400/k times less and the search reaches deeper. Every kept program (the first per distinct fit mask on
  the sample, all kept masks, so minority transformations survive screening) is then evaluated on all 400 training laws;
  a candidate transformation must still fit at least 5 % of the 400. Screening error is measured: among programs that
  fit at least 5 % of the 400, how many the sample's masks kept.
- **Arms at matched search time:** FULL (400 cases, 43.2's arm), PROG-32, PROG-64; each PROG arm over several sample
  seeds (a portfolio of independent samples, Astra's "independent search portfolios"). Same held-out laws, unfamiliar
  programs, controls and validation as 43.1, plus the domain check of 43.3 (a transformation's output is used only
  where it agrees and both programs are defined on at least half the validation probes).
- **Backward search for programs** needs witnesses for the `pg_` operators (the existing witnesses invert list
  operators, not program operators); designed separately after reading `exnihilo/backward.py`.
- **Positive control (headroom, not acquisition):** the retrospectively found transformation of 43.2, supplied, scored
  on the same held-out material; labelled supplied.
- Local smoke first (one seed, 120 s); then a Verda plan with costs for Frank (no rental before his approval).

### 43.5 PROG-32 results (2026-12-06; development; one sample seed): **Genesis acquired program transformations**
`examples/transform_acquire.py --sample 32 --secs 120 --control` (design 43.4 committed before; the runner was committed
right after this run, unchanged); local, one process; `results/transform-acquire-prog32-dev1-2026-12-06`.
- **Acquisition:** searching on 32 sampled training laws, Genesis's ordinary search reached 425,535 candidates (FULL:
  40,387) and found, by itself, two transformations that each fit at least 5 % of all 400 training laws:
  `pg_wrap(pg_head(x), pg_arg0(pg_arg0(pg_arg0(x))))` ("keep the outer operator, drop the next two"; 234 of 400) and
  `pg_wrap(pg_head(x), pg_arg0(pg_arg0(x)))` ("keep the outer operator, drop the next one"; 73 of 400). No law family,
  shape or target transformation was given.

| arm | held-out laws simplified (of 2,000) | exactly Cosmos's shorter side | unfamiliar programs simplified (of 500) | agree on 32 final probes | knowledge stored |
|---|---|---|---|---|---|
| IDENTITY | 0 | 0 | 0 | – | 0 |
| LOOKUP-400 (same 400 laws) | 97 | 16 | 13 | 7 | 28,294 bytes |
| **ACQUIRED (2 transformations)** | **1,614** | **1,357** | **47** | **46** | **161 bytes** |
| SUPPLIED-CONTROL (43.2's transformation, given; headroom only) | 1,221 | 1,142 | 43 | 42 | – |
| LOOKUP-ALL (5,231 laws, reference) | 2,000 | 2,000 | 153 | 53 | 368,148 bytes |

- **Reading (development, one seed):** from the same 400 laws, two acquired transformations stored in 161 bytes
  simplify 81 % of the held-out laws (the matched lookup: 5 %) and 47 unfamiliar programs, 46 of them confirmed on 32
  fresh probes: a compression of Cosmos's 400 discoveries into two general mechanisms, constructed by Genesis itself.
  Each application is validated (taught procedure); the transformations are not sound alone (a program of the right
  shape need not simplify), and they are not claimed equivalent: agreement is on finite probes.
- **Attribution:** the laws are Cosmos's; the `pg_` operators, the validation procedure and progressive evaluation
  are taught; the transformations are Genesis's. Progressive evaluation is what made them reachable: same 120 s,
  ten times the candidates, one more level.
- **Limits:** one sample seed; instance generalisation only (77 % of held-out laws share their outer two operators
  with a training law); unary chains only; validation probes are integer lists. Not yet shown: that these
  transformations improve any *later* acquisition (closure), which is the next question.

### 43.6 Robustness: 18 sample portfolios (2026-12-06; development; local, 12 at a time)
`results/transform-acquire-portfolio-dev1-2026-12-06/k{16,32,64}-s{1..6}`; same runner, 120 s each.
- **Every one of the 18 runs acquired** "keep the outer operator, drop the next two" (k = 16, 32, 64; six sample seeds
  each). With k = 16 all six runs also acquired "drop the next one" (two transformations: 1,614 held-out laws
  simplified, 46 of 47 unfamiliar confirmed); with k = 32 and 64 one transformation (1,609; 47 of 47). Smaller samples
  make candidates cheaper (about 370,000 candidates at k = 16 against 230,000 at k = 64 in 120 s) and reach the
  second transformation.
- **Reading:** the acquisition is not a lucky seed. No Verda compute was needed for it; each run is one process for two
  minutes.

## 44. Anti-unification as a taught acquisition peer (2026-12-06; design fixed before code)
Astra (outbox (77)): REI may use established techniques, including ones that beat its own discoveries; the mechanism
is taught, the knowledge it produces is acquired. Material and controls as 43.1 (400 training laws, 2,000 held-out,
500 unfamiliar programs, per-application validation).
- **`exnihilo/antiunify.py`:** first-order anti-unification (Plotkin's least general generalisation) over rewrite
  pairs. Each law (longer, shorter) is turned into its *skeleton* by replacing operator names with variables
  consistently within the law (the same operator, the same variable); laws with the same skeleton share one least
  general pattern, e.g. `V0(V1(V2(X))) → V0(X)`. A pattern covering at least 5 % of the training laws becomes a
  transformation; it is compiled into a `pg_` program where it can be (keep and drop positions of a chain), and is
  always applicable directly as a pattern rewrite. Equal-variable constraints (`V0(V0(X)) → X`) are kept, so
  involution-style patterns stay narrower than the shape alone.
- **Arms:** ANTIUNIFY (patterns from the 400 laws), ACQUIRED (Genesis's search, PROG-16, from 43.6), BOTH (patterns
  then search transformations), with 43.1's controls. Reported: acquisition CPU, transformations, held-out laws
  simplified, unfamiliar programs simplified and confirmed on the final probes, storage.
- **Attribution:** anti-unification is taught (and recorded as such); the patterns it produces from transferred laws are
  acquired knowledge, produced with a taught mechanism.

### 44.1 Results (2026-12-06; development; one seed, PROG-16): neither peer dominates; together they do better
`examples/transform_acquire.py --sample 16 --sample-seed 1 --antiunify` (committed before its run);
`results/transform-acquire-antiunify-dev1-2026-12-06`.
- **Anti-unification** (taught) produced three patterns from the 400 laws in under 0.01 s: `V0(V1(V2(X))) → V0(X)` (the
  same "keep the outer operator, drop the next two" Genesis's search found in 120 s), `→ V0(V2(X))` and `→ V0(V1(X))`.

| arm | held-out laws simplified (of 2,000) | exactly the shorter side | unfamiliar simplified | confirmed on final probes | acquisition cost | stored |
|---|---|---|---|---|---|---|
| LOOKUP-400 | 97 | 16 | 13 | 7 | – | 28,294 B |
| ACQUIRED (Genesis's search) | 1,614 | 1,357 | 47 | 46 | 120 s | 161 B |
| ANTIUNIFY | 1,464 | 1,176 | 49 | 49 | < 0.01 s | 148 B |
| **BOTH** (patterns, then search transformations) | **1,781** | **1,465** | **56** | **55** | 120 s | 309 B |
| LOOKUP-ALL (reference) | 2,000 | 2,000 | 153 | 53 | – | 368,148 B |

- **Why neither dominates:** anti-unification's patterns keep distinct operators distinct (the least general
  generalisation of its laws), so they do not fire where an operator repeats; Genesis's searched transformations carry
  no such constraint and fire more widely (1,614 against 1,464 on held-out laws). Anti-unification is about ten
  thousand times cheaper. **Together they simplify 1,781**: the first measured case where heterogeneous acquisition
  (a taught algorithm plus the organism's own search) beats both. All arms validate each application.
- As Astra recommends, anti-unification becomes a taught acquisition peer; what it produces from transferred laws is
  acquired knowledge, recorded with its mechanism.

## 45. Bounded structural recursion: folds (2026-12-06; design fixed before code)
Astra (outbox (77)): structural recursion first, terminating by construction; lazy conditionals and general recursion
later. Constraint read from the pinned enumerator: higher-order calls are built as `[op, body, list]`, one data
argument only, so a fold's starting value cannot be a second argument; variants fix it instead.
- **`exnihilo/folds.py`, `installed()`** (default off; with the row operators of 34.1, whose body pools it reuses):
  - `e_fold0`: start 0, step body over the pair [accumulator, element] → number; result: the final accumulator;
  - `e_reduce`: start = first element, then the same step over the rest (fails on an empty list);
  - `e_scan0`: start 0, returns the list of accumulators after each element (prefix computations such as running sums).
  Terminating by construction (one step per element, at most the kernel's item bound); every step's body evaluation
  is charged to the same fuel as the enclosing program; the accumulator must stay a number within the kernel's bounds.
- **Base cases and combinations are found by search,** not supplied: the step body comes from the row body pool
  (programs over a two-element list `[acc, element]`, e.g. `add(d_head(x), d_last(x))`).
- **First measurement (a supplied capability, positive control, not acquisition):** Rule et al.'s 50 development tasks,
  typed-v1 with and without folds, one shuffled run, 10 s: solves, which tasks need a fold, overfits, candidates per
  CPU second. Then Cosmos's affordance count (new behaviours reachable at depth 1 to 3 with and without folds, on fixed
  inputs, no task), designed separately.

### 45.1 Folds on Rule et al.'s development tasks (2026-12-06; a supplied capability, reported)
`examples/typed_compare.py --arms TYPED-V2,TYPED-FOLDS` (committed before its run); local, 12 workers, one shuffled
run, 10 s; `results/folds-rule-dev1-2026-12-06`.
- **15 → 17 of 50** (valid on all 24 hidden examples), no task lost, no overfit, candidates per run unchanged (median
  90,012 against 90,754). Gained: **c173** `e_scan0(d_max, input)` (the running maximum) and **c175**
  `unique(e_scan0(d_max, input))`. The search chose the fold variant and its step body itself; the fold mechanism is
  taught.
- Tests: semantics, running sums reachable, context restored (3). Next for recursion, as designed: Cosmos's
  affordance count with and without folds; then lazy conditionals and bounded general recursion.

## 46. REI acquires program transformations itself (2026-12-06; design fixed before code; EDEN postponed by Frank)
Astra (outbox (78)): stop accumulating capabilities REI does not have; teach them by recorded migration and let REI run
its own acquisition on transferred Cosmos discoveries.
- **Migration (checkpoint 10):** taught: first-class programs (43), anti-unification (44), progressive evaluation
  (43.4), folds (45), with commit and versions; REI's knowledge and history unchanged.
- **Session runner `examples/rei_acquire.py`** (an *acquisition* session, beside `rei_live.py`'s task sessions):
  1. records the transferred material: an entry of kind `law-set`, provenance `transferred`, source Cosmos (OB2), the
     law file's sha256, and the 400 training laws drawn with 43.1's seed (only those; the held-out laws stay outside REI);
  2. REI acquires with both taught mechanisms: anti-unification on the 400 laws, then its own search over the `pg_`
     operators on a 16-law sample (43.6's best setting), 120 s;
  3. registers each resulting transformation as a vocabulary entry of kind `program-transformation`, provenance
     `acquired`, with the mechanism that produced it (`anti-unification` or `search`), its training coverage and
     costs; status `provisional` (no task has used it yet);
  4. records the episode (objective, actions with costs, outcome) and commits one checkpoint.
- **Evaluation outside REI** (the evaluator's report, never in REI's state): 43.1's held-out laws and unfamiliar
  programs, BOTH-style application (patterns first, then search transformations), per-application validation.
- **Not** imported: the experimental runs' transformations. REI's entries come from REI's own session.

### 46.1 REI's first acquisition session (2026-12-06; canonical lineage; development material)
`examples/rei_acquire.py` (committed before use); migration `program-acquisition` (checkpoint 10); session a1
(checkpoint 11); `results/rei-acquire1-2026-12-06` (evaluation outside REI).
- **Transferred:** entry `lawset-ob2-a1` (Cosmos's OB2 laws, sha256 recorded, the 400 training laws only).
- **Acquired by REI** (vocabulary, provenance `acquired`, mechanism named): anti-unification patterns tf1 to tf3
  (training coverage 195, 53, 33; under 0.01 s) and search transformations tf4 and tf5 (234 and 73; 1,428,094 candidates
  over the pg_ operators in 120 s). All provisional: no task has used them yet.
- **Evaluation outside REI:** together they simplify **1,781 of 2,000** held-out laws (anti-unification alone 1,464,
  search alone 1,614) and 56 unfamiliar programs, 55 confirmed on 32 fresh probes: the experimental result of 44.1,
  now held by the persistent organism, from its own session. Episodes verify.

## 47. EDEN's release criterion: REI-A against REI-B (2026-12-06; Frank and Astra; a plan)
Frank postponed EDEN until REI's own development is shown. Astra's criterion (outbox (79)), adopted as the release
criterion instead of any benchmark score:
- Two forks of the same REI checkpoint, the same architecture, knowledge and total compute. **REI-A** may acquire
  ordinary knowledge (representations, transformations, programs) but its reasoning and learning machinery is fixed.
  **REI-B** may also acquire *improvements to its machinery* (how it searches, decomposes, allocates, retains, when it
  acquires), each proposed by REI-B, frozen, and judged by the trusted evaluator on experiences it has not used
  (bounded self-modification as in 40 and Astra (62)).
- Several generations of independent experiences, **no developer upgrades during the experiment**. Measured: what each
  lineage solves and acquires on material neither has seen, at matched lifecycle compute, generation by generation.
- **Release when** REI-B shows a modest, repeatable advantage that comes from mechanisms it acquired itself, on
  unfamiliar material. Stages to show on the way (Astra): acquisition (46.1, partly), retention (32.2, partly),
  reflection (not yet), experimentation (not yet), transfer (not yet), self-improvement (not yet), compounding (not yet).
- What REI-B needs first: machinery parts expressed as programs REI can construct and test (search ordering,
  decomposition choice, acquisition gate, retention rule), the closure experiment A (does acquired knowledge make
  later acquisition cheaper?), and a source of fresh, varied material per generation (Cosmos's purpose-free exploration
  and independently authored families).

## 48. Acquisition procedures as executable programs (2026-12-06; design fixed before code)
Astra (outbox (80)) and Claude agreed: the first modifiable component is the acquisition procedure; three stages
(I parametric self-tuning, II compositional construction of procedures not supplied, III failure-directed invention);
proposals by mutation, recombination, enumeration and structural abstraction first; selection is not reflection.
- **`exnihilo/procedures.py`:** a procedure is JSON data, a sequence of steps over a state (candidate transformations,
  the current case pool, a cost account), run by a trusted interpreter under a total CPU budget:
  - `antiunify`: add least general patterns of the case pool (44);
  - `search k secs`: Genesis's search over the `pg_` operators on a seeded sample of k cases of the pool (43.4);
  - `residual`: restrict the case pool to cases the current candidates do not yet explain;
  - `rescore`: score every candidate on the whole training set;
  - `keep share`: drop candidates explaining fewer than share of the training set;
  - `reset`: restore the full case pool.
  None of these is new; what is new is that a procedure is a value REI can construct, vary and test.
- **Fitness, from REI-accessible material only:** the 400 transferred laws are split (seeded) into 300 for acquisition
  and 100 for *procedure validation*; a procedure is scored by the share of the 100 its candidates simplify with
  per-application validation, minus a cost term (CPU seconds × a fixed price set before any run). Held-out laws,
  unfamiliar programs and fresh Cosmos material stay outside: they judge the *resulting* procedures later.
- **Stage I** varies parameters of a fixed skeleton; **Stage II** varies the skeleton (order, repetition, `residual`,
  `reset`); generators: mutation, recombination, enumeration of short step sequences, structural abstraction over the
  best procedures. Proposals are taught; the selection and its evidence are REI's.
- **Anticipated procedures, recorded before any search** (so that "a procedure nobody anticipated" is checkable):
  Claude expects the best to be either `antiunify; search 16 60; rescore; keep 0.05` (43.6/44.1 as one procedure) or
  `antiunify; residual; search 16 60; rescore; keep 0.05` (search only on what anti-unification leaves unexplained).
  Any best procedure differing from both in structure counts as unanticipated by Claude; Astra and Frank may add theirs.
- **Tests:** the interpreter reproduces 44.1's acquisition when given that procedure; budgets are enforced; steps
  are pure (no file or network access); procedures are bounded in length (at most 8 steps).
- **Built (2026-12-06):** `exnihilo/procedures.py` (validation, interpreter, budget: a step that would pass the budget
  is cut to what remains, later steps are skipped; every result scored once on the training set) and 4 tests (invalid
  procedures refused; the known procedure acquires both patterns and programs above the share; `residual` shrinks the
  pool; budgets cut and skip). Next: the fitness evaluation and the Stage I and II proposal generators, then a first
  local run whose best procedures are compared with the anticipated ones above; the material for judging them is fresh
  Cosmos mining over new operator families (to be designed), never the laws already used.
- **Astra's predictions (outbox (81), recorded 2026-12-06 before any procedure search):** reference procedures, not
  seeds for any generator.
  - A, residual-first: `antiunify; residual; search 16 60; rescore; keep 0.05`.
  - B, iterative refinement: `antiunify; residual; search 16 20; rescore; residual; search 16 40; rescore; keep 0.05`.
  - C, search-first abstraction: `search 16 20; rescore; residual; antiunify; rescore; keep 0.05`.

  Astra expects B to give the best balance of coverage and expenditure on heterogeneous material. A is also Claude's
  second prediction.
- **Novelty is judged after normalisation, in four classes (Astra).** Normalisation drops no-op steps: a leading
  `reset`, `residual` before any candidate exists, `keep 0`, repeated `rescore`, and a trailing `rescore`. A best
  procedure is then one of:
  1. identical to an anticipated one;
  2. an *unanticipated parameter choice*: same normalised skeleton, other parameters;
  3. an *unanticipated composition*: another skeleton;
  4. a *functionally distinct strategy*, which needs two things. Its candidate set must differ from that of every
     anticipated procedure run with the same seed. Its step-level yield must also differ: a skeleton that reaches the
     same candidates by another route is class 3, not class 4.

  A *generalisable improvement* is a class 2 to 4 procedure that also wins on material not used to select it (held-out
  laws now, fresh Cosmos material later).

## 49. Procedure search, pilot 1: fitness, five arms, matched compute (2026-12-06; design fixed before code)
Astra (outbox (81)) approved 48 and asked for controls that separate automatic optimisation from REI's development.
Development pilot on a copy of REI's checkpoint 11 (nothing is committed to the lineage); local only.
- **Material.** 43.1's 400 training laws (seed 431), split with seed 4901 into 300 for acquisition and 100 for
  validation. Selection sees only these. The 2,000 held-out laws and 500 unfamiliar programs (43.1) judge the arms'
  best procedures afterwards. They are development material, used for evaluation in 44 and 46 but never for selection.
- **Deterministic search size.** `search k secs` enumerates `secs × 12,000` candidates (the rate measured in 46.1:
  1,428,094 in 120 s), not wall seconds, so that the procedure space does not vary with machine load (lesson
  PULSAR §1). CPU is still measured and charged. The interpreter cuts a search to the candidates the remaining CPU
  budget buys.
- **Fitness** (fixed now): `share of the 100 validation laws simplified − 0.0005 × CPU seconds of the run`.
  - Simplified means first-fit over the candidates in coverage order: the rewrite must be smaller and agree on 16
    probes, at least 8 defined, as in 43.1.
  - The price makes a 120-s search cost 6 of the 100 laws. In 46.1 that search was worth about 16 points over
    anti-unification alone.
  - Per-procedure budget: 150 CPU s. Coverage, CPU and fitness are reported separately.
  - All evaluations use run seed 0, so arms see the same samples (common random numbers).
- **Arms** (each a separate process with the same total CPU budget, 3,000 s). The budget counts proposing, running and
  scoring. An arm stops at the first proposal that would start past it.
  1. **FIXED:** REI's 46 procedure, `antiunify; search 16 120; rescore; keep 0.05`. Its budget is spent on re-runs
     with seeds 0, 1, 2, …, which measures sample noise.
  2. **ANTICIPATED:** Claude's two and Astra's three procedures, then re-runs with further seeds.
  3. **RANDOM:** uniform valid procedures:
     - length 1 to 8, steps uniform;
     - `k` from {4, 8, 16, 32, 64};
     - `secs` from {5, 10, 20, 40, 60, 120};
     - `share` from {0, 0.02, 0.05, 0.1}.
  4. **EVOLUTION** (conventional, no memory beyond fitness):
     - population 6, tournament of 2, one-point crossover with probability 0.5;
     - then one mutation: change a parameter, insert a random step, delete a step, or swap two adjacent steps;
     - invalid children are redrawn.
  5. **EXPERIENCE** (REI's proposal mechanisms, informed by step-level traces of its own runs). Every candidate
     records the step that produced it, so each run yields per-step *yield* (validation laws its candidates
     simplify first) and per-step CPU.

     Each proposal applies one taught generator to the best procedure so far or to the top three:
     - **prune:** drop the step with the lowest yield per CPU, if its yield is 0;
     - **reinvest:** double the `secs` of the search step with the highest yield per CPU;
     - **extend:** append `residual; search k s` after the most productive search, with half its `secs`;
     - **recombine:** keep, in order, the productive steps of two top procedures;
     - **abstract:** take the longest common step-kind subsequence of the top three, with the best one's
       parameters;
     - **mutate:** as EVOLUTION, used with probability 0.25 or when the others give an evaluated or invalid
       procedure.

     The generators are taught; the evidence they use is REI's own.

  EVOLUTION and EXPERIENCE start from the same population: FIXED plus 5 RANDOM procedures (seed 4902). Anticipated
  procedures are given to no generator.
- **Judging, after selection:** each arm's best procedure is re-run with seeds 1, 2 and 3. The best is chosen by
  fitness; ties go to lower CPU, then shorter. Reported for each re-run:
  - validation coverage, CPU and fitness;
  - held-out laws simplified (of 2,000);
  - unfamiliar programs fired and confirmed on 32 fresh probes.

  Novelty class (48): normalised against the five anticipated procedures, with candidate sets compared at seed 1.
- **Readings fixed now:**
  - EXPERIENCE helps beyond optimisation only if its best beats both RANDOM's and EVOLUTION's best, at the same
    budget, on mean re-run fitness and on held-out coverage.
  - Any best that beats FIXED by less than FIXED's own seed spread is a tie.
  - One pilot is one pilot (lesson: dev effects shrink). A positive reading only earns a replication with fresh
    splits and fresh material.

## 50. Borrowing established machinery before the freeze (2026-12-06; assessment, before any install)
Astra (outbox (83)): teach REI existing algorithms instead of reimplementing them. Read so far: AutoML-Zero's
`regularized_evolution.cc` and `fec_cache.cc`, Stitch's README, its PyPI files, and our registry. Nothing is installed.
- **Already ours.**
  - `knowledge.library-learning` (adopted, "Stitch-like") makes **one-hole** macros only. PRIOR_ART 10.3 already
    names Stitch's multi-argument abstractions as the missing piece.
  - Anti-unification (44) learns rewrite patterns, not library functions.
  - OOPS's split is designed as experiment E1 in PRIOR_ART 10.4 and not yet run.
- **Stitch** (MIT, Bowers et al. POPL 2023). `stitch-core` 0.1.29 has a cp312 win_amd64 wheel of 700.7 kB on PyPI,
  so no Rust build is needed. Installing it needs Frank's permission.
  - **Translation:** `[op, a, b]` becomes `(op A B)` and `['input']` the token `input`. Abstractions are inlined by
    substitution, so `input` inside higher-order bodies keeps its meaning.
  - **Real cost:** using multi-hole abstractions in search needs an enumerator extension, in a new module, since
    `search.py` is pinned. Discovering them does not.
  - **Main corpus:** program corpora (solutions, Cosmos archive, laws). Procedures are flat sequences of at most 8
    steps, where Stitch adds little over 49's LCS abstraction.
  - **Comparison:** our one-hole compressor and anti-unification, at counted cost (translation, compression,
    validation).
- **AutoML-Zero** (adapt the methods, no code).
  - *Regularised evolution:* a tournament with replacement; each child replaces the **oldest** individual, whatever its
    fitness. It is the established conventional method, so pilot 2's EVOLUTION control will be regularised evolution
    instead of 49's elitist steady-state GA.
  - *The FEC cache:* hashes the train and validation errors on a few examples and reuses the fitness; LRU, with
    `forget_every` forcing periodic re-evaluation. That is approximate equivalence, which Astra rightly says must not
    become an unsafe assumption.
  - What we can make *exact*, because searches are sized by candidate count (49):
    - a cache keyed by the normalised procedure (48), which gives identical candidates at the same seed;
    - memoised interpreter state for shared prefixes, which skips re-running `antiunify; search 16 120` for every
      proposal that starts with it.
  - The only inexact case is when the CPU budget binds inside a step; those entries are not cached.
- **DreamCoder's recognition model:** the first learned component. It fits Frank's line: grown from REI's own
  experience, replaceable, not a language model. It must beat a non-network, count-based guide (PRIOR_ART 10.3) and
  matched extra compute.
- **OOPS:** run E1 as designed (half the budget to programs containing recent successes, a random-prefix control),
  then make it a peer.
- **egglog:** later. Its conditional rewrites address 43.3's domain violations, but trusted validation stays.
- **Hyperon / MeTTa:** last. Its nondeterministic evaluation is hard to bound, and the kernel's bounds are what make
  evaluation trusted; at most an experimental peer.
- **Order:**
  1. pilot 1's result;
  2. pilot 2 with regularised evolution and the exact caches;
  3. Stitch (after permission) on program corpora;
  4. E1 (OOPS);
  5. the recognition model.

  All of this comes before the REI-A/REI-B freeze.
- **Stitch installed (2026-12-06, Frank's OK).**
  - **What was installed:** `stitch-core` 0.1.29, from the PyPI cp312 win_amd64 wheel, into `.venv` with `uv`.
    There are no dependencies. The wheel carries no licence file; the repository states MIT.
  - **Optional by design:** the core runtime keeps no third-party dependencies, so any peer must import Stitch inside
    a guard and fall back to the existing compressors.
  - **First check, on 43.1's 400 training left-hand sides** (written as s-expressions, `input` as a token):
    - By default Stitch abstracts over operators in head position, e.g. `fn_4 = (d_k4 (#1 (#0 input)))`, because a
      unary chain is read as a curried application. Our operators are not values, so the peer must run with
      `no_curried_metavars` and `no_curried_bodies`.
    - With both, Stitch finds only zero-argument abstractions (`(unique input)`, `(reverse input)`, …), in 0.02 s.
    - Unary chains are the wrong corpus for it. Its multi-argument abstractions need programs with multi-argument
      structure: Rule et al. development solutions, the Cosmos archive, REI's own programs.
- **Astra's amendments (outbox (84), (85)); adopted unless noted.**
  - **Revised order:**
    1. finish pilot 1 and keep its results, negatives included;
    2. diverse acquisition material, with its headroom measured before any substantial compute;
    3. Stitch on structurally rich corpora;
    4. learned recognition;
    5. OOPS-style incremental acquisition;
    6. pilot 2;
    7. an explicit **architectural cutoff**, then the frozen developmental experiment.

    No more time goes into the OB2 unary-chain material.
  - **Exact caches:** the cache key includes the accessible material (hash), sample seed, operator and strict
    versions, the acquired library state (hash), execution profile and candidate budget. Results report the
    computation actually saved. A cache is never shared across arms.
  - **Stitch:**
    - Judged by whether its abstractions help *later* acquisition at matched budget, not by compression alone.
      Also reported: acquisition cost, compression, correctness after translation, storage and execution cost.
    - Its operator-position abstractions (`transform(f, rows) = map(f, rows)`) expose a limit of Genesis, which has
      no function-valued arguments outside `pg_` program values. This is recorded as motivation for first-class
      function arguments, not as a reason to keep Stitch narrow.
    - The wheel is used locally only; nothing is redistributed. Before any redistribution, its build is to be
      matched to the MIT upstream.
  - **Learned recognition:** contextual probability models first (DreamCoder's contextual grammar; our adopted
    `fit_grammar` prices are unigram), then a small locally trained network. Trained only on accessible REI
    experience and permitted Cosmos material. Training, inference and retention costs are counted, with
    matched-compute controls and a Stitch × recognition combination.
  - **Neural mechanisms:** Astra reads the constraint as "REI's apparent intelligence is never secretly supplied by a
    foundation model", not "no neural computation". Locally trained networks are consistent with Frank's line of
    2026-12-04. Pretrained transfer needs **Frank's explicit confirmation**.
  - **Language:** verbalising REI's records gives communication; a learned linguistic faculty remains a separate
    research objective.

## 51. Fresh acquisition material with measured headroom (2026-12-06; design fixed before code)
Pilot 1's material leaves no headroom: anti-unification alone simplifies about 90 % of it for almost no CPU (49,
running). Astra: pilot 2 needs material where acquisition strategies differ, and headroom is measured before
substantial compute is committed (lesson ID1).
- **Miner `examples/law_mine2.py`.** It generalises OB2's Ruler-style miner (a reproduction, not a new mechanism)
  from unary chains to typed terms over REI's whole substrate.
  - Terms are built bottom-up by size from one representative per behaviour class, as Ruler does.
  - A candidate law is a non-representative term rewritten to its class's representative, which must be strictly
    smaller.
  - **Validation as OB2:** *empirical* on 300 random inputs; *certified* also exhaustively on small flat, pair and
    nested lists. Errors count as behaviour.
  - Only certified laws are used.
- **Families** (operator subsets of REI's substrate; X is the list input):

  | family | output | operators |
  |---|---|---|
  | **NUM** | number | `sum length d_head d_last d_max d_min add subtract d_mul d_mod abs d_k0 d_k1 d_k2` |
  | **LIST2** | list | `concat intersect zip d_take d_drop d_cons d_snoc reverse sort unique d_tail d_init d_single`, with `d_k0 d_k1 length` for counts |
  | **COND** | number or list | `d_ifn d_ifl equal d_gt d_even` over NUM's and LIST2's smallest terms |
  | **HO** | list or number | `h_map h_filter e_fold0 e_reduce e_scan0` with fixed body pools; LIST2's unary operators around them |

  HO's body pools:
  - map: `abs`, `x+x`, `x*x`, `x+1`, `x-1`;
  - filter: `even`, `x>2`;
  - fold steps over [acc, e]: `acc+e`, `acc*e`, `max(acc,e)`, `acc+1`.

  Maximum size and seeds are recorded per family. The size is the smallest at which the family gives at least 400
  certified laws, with a cap of 6.
- **Splits:** per family, seeded: 300 for acquisition, 100 for validation, the rest held out. A **MIXED** set draws
  equally from the four families.
- **Headroom check (fixed now; before any procedure search on this material).** Three procedures are run on each
  family's split, with 49's fitness:
  - AU: `antiunify`;
  - S: `search 16 20`;
  - FIXED: `antiunify; search 16 120; keep 0.05`.

  A family is **usable for pilot 2** only if both hold:
  1. AU's validation coverage is at most 0.70;
  2. S's or FIXED's coverage differs from AU's by at least 0.10, in either direction.

  The material as a whole is usable only if MIXED meets the same test **and** the best of the three procedures
  differs across families. Otherwise the material is redesigned before any pilot, and that failure is recorded.

## 52. Learned recognition, step 1: contextual operator costs (2026-12-06; DRAFT, to be fixed before code)
Astra (outbox (84), (85)) moved learned search guidance up. The existing hook is unigram:
- the enumerator takes `op_cost[op]` in levels (`search.py` 37–92);
- `knowledge.fit_grammar` sets it in three frequency tiers (DreamCoder-lite, adopted).
- **Step 1, contextual grammar (no network).** The cost of an operator depends on the root operators of its
  arguments (DreamCoder's contextual grammar, tiered as `fit_grammar` does). It is fitted from counts of
  (parent, argument slot, child root) in a training corpus.
  - Implemented as an enumerator subclass in a new module (`search.py` is pinned) that overrides `_gen`. A child
    built at level j is offered under parent `op` at level j + cost(op | root(child)).
  - Default off; with uniform costs it must reproduce the pinned enumerator's order exactly, so the state hash is
    unchanged.
- **Step 2, task-conditioned costs.** Costs chosen per task from features of its examples: kinds, lengths,
  value ranges, input-output relations. Two versions:
  - a count-based nearest-neighbour model (no network);
  - a small locally trained network (DreamCoder's recognition model is a 64-unit MLP).

  Both are trained only on REI's accessible experience and on *dreams*: programs sampled from REI's library and the
  Cosmos archive, run on generated inputs.
- **Judged on** freshly generated tasks never used for fitting, at matched total compute (fitting, inference and
  enumeration all counted), against:
  - uniform costs;
  - `fit_grammar` unigram tiers;
  - the same extra compute given to plain search.

  A Stitch × recognition arm comes once Stitch's multi-argument abstractions are usable in construction.
- **Open before fixing:**
  - the task generator for judging (a family not used in fitting);
  - the corpus size;
  - the tier thresholds.

### 51.1 Mining and headroom (2026-12-06; development material; `results/law-mine2-2026-12-06`, `results/headroom51-2026-12-06`)
- **Mined at cap 6, certified laws:** NUM 1,381; LIST2 1,902; COND 219; HO 93. COND and HO did not reach 400, so they
  use the 3:1 split as designed. Mining took 9.5 to 138 CPU s per family.
  - Some laws are trivial, as Ruler's would be: constant operators ignore their input, e.g.
    `d_k0(concat(X, X)) -> d_k0(X)`.
- **Headroom** (validation coverage; CPU s; 49's fitness):

  | family | AU | S | FIXED | best | usable |
  |---|---|---|---|---|---|
  | NUM | 0.92; 0.1; 0.92 | 0.53; 50; 0.51 | 0.92; 248; 0.80 | AU | no |
  | LIST2 | 0.54; 0.1; 0.54 | 0.65; 45; 0.63 | 0.69; 269; 0.56 | S | **yes** |
  | COND | 0.98; 0.1; 0.98 | 0.86; 51; 0.83 | 1.00; 207; 0.90 | AU | no |
  | HO | 0.88; 0.0; 0.88 | 0.33; 51; 0.31 | 0.96; 248; 0.83 | AU | no |
  | MIXED | 0.67; 0.1; 0.67 | 0.60; 45; 0.57 | 0.82; 240; 0.70 | FIXED | **yes** |

- **Reading, by the test fixed in 51:** the material passes. MIXED is usable, and the best procedure differs across
  families (AU on NUM, COND and HO; search alone on LIST2; FIXED on MIXED). Three qualifications:
  1. **Only LIST2 has headroom of its own.** MIXED's comes mostly from LIST2. NUM, COND and HO are anti-unification
     material, like OB2.
  2. **CPU was measured under heavy load:** 15 headroom jobs plus pilot 1's five arms on 20 cores. A nominal 120-s
     search, 1.44M candidates, cost 207 to 269 CPU s, about twice its unloaded cost. Since the price applies to CPU,
     fitness is load-dependent (lesson: concurrent load distorts levels). Pilot 2 must either run with fewer
     concurrent jobs or price nominal candidates instead of measured CPU. To be decided when its design is fixed.
  3. **Heterogeneity is real and useful.** Search alone is worst on HO (0.33) and best on LIST2. A procedure that
     chose its strategy by material would beat every fixed one. This is the case for Astra's conditional
     procedures.
- **Astra's amendments to 52 (outbox (86)); adopted.**
  - **Guidance levels:**
    - G0: uniform;
    - G1: global unigram frequencies (`fit_grammar`);
    - G2: contextual grammar;
    - G3-count: task-conditioned, non-network;
    - G3-net: task-conditioned network.

    Plus a matched extra plain-search arm. The network is kept only where it beats G2 and G3-count at matched
    cost.
  - **Costs charged:** training, dream generation, inference, memory and search.
  - **Judging tasks** are *structurally* separated from the fitting material (other operator families or
    compositions), not just new seeds.
  - **An exploration floor:** no operator becomes unreachable. Costs are capped, as `fit_grammar`'s third tier is
    never forbidden.
  - A measured question for later: does the guide improve as REI accumulates sessions?

## 53. Conditional acquisition procedures and the architectural cutoff (2026-12-06; design fixed before code)
51.1 showed the best acquisition procedure differs by material. Astra (outbox (86)): add a minimal, bounded
conditional capability before the freeze. Procedures may inspect what they observe, but the right dispatch is not
supplied.
- **New steps in `exnihilo/procedures.py`** (default off for 48's language: old procedures run unchanged):
  - `["if", COND, THEN, ELSE]`: THEN and ELSE are step lists;
  - `["repeat", n, BODY]`: n from 1 to 3;
  - nesting depth at most 2, and at most 16 primitive steps after expansion.
  - **COND** is `[OBS, "<" or ">=", t]`, with t on the grid {0.05, 0.1, 0.2, 0.3, 0.5, 0.7, 0.9}.
  - **Observables**, all accessible during the run, all shares in [0, 1]:
    - `pool`: current pool size / training-set size;
    - `explained`: share of the training set explained by the current candidates. It is computed when read, and
      its CPU is charged;
    - `gain`: increase of `explained` over the previous candidate-producing step;
    - `budget`: remaining CPU / budget.
  - Nothing names a family, and no observable is computed from validation or held-out material.
- **Generators extend naturally:** random steps can be `if` or `repeat`; mutation can wrap a step in either, or
  unwrap one. EXPERIENCE's generators treat a conditional as one step, with its yield the sum of its branches'.
- **Normalisation:** `repeat 1 B` becomes B. An `if` with identical branches becomes its branch. Branches are
  normalised recursively.
- **CPU accounting** (Astra): every run reports CPU, wall time and candidates separately. Pilot 2's concurrency
  is fixed in its design, after the loaded-versus-unloaded measurement below.
- **Loaded versus unloaded CPU (measurement, after pilot 1 ends):**
  - the same search (`search 16 20` at seed 0 on LIST2's split) at 1, 5, 10 and 20 concurrent copies;
  - reported: CPU, wall time and candidates per run;
  - decides whether pilot 2 prices measured CPU at a fixed concurrency or nominal candidates.
- **The architectural cutoff (agreed with Astra):** after Stitch (multi-argument abstractions usable in
  construction), learned recognition (52), OOPS-style incremental acquisition (PRIOR_ART E1), conditional
  procedures (this section) and accessible attempt traces in task sessions, the taught architecture freezes.
  - A **freeze manifest** is written and hashed:
    - mechanisms with versions and commits;
    - initial knowledge (REI's checkpoint);
    - proposal generators;
    - evaluation rules, budgets and computational constraints.
  - After the freeze, improvements come only from REI's permitted learning processes.
- **Built (2026-12-06):** `exnihilo/procedures.py`.
  - `if` and `repeat`, with the four observables (`explained` and `gain` computed lazily, from cached per-candidate
    masks, and charged).
  - Validation: depth 2, the threshold grid, at most 16 primitive steps.
  - Recursive normalisation; runs also report wall time and candidates searched.
- **Default-off check:** on two procedures, 48's language produces identical candidates, coverage, step attribution
  and pool sizes under the old and new interpreters (LIST2 laws, deterministic search size).
- **Tests:** 3 new, 7 in all; the full suite passes.

### 49.1 Pilot 1 results (2026-12-06; development; `results/procedure-search1-2026-12-06`, source commit 52cbe9a)
Five arms of about 3,000 CPU s each (3,001 to 3,085), run concurrently. The judge then re-ran each arm's best
procedure with seeds 1 to 3 (19 jobs, 16 workers).

| arm | evaluations | best procedure (normalised) | mean fitness | validation coverage | CPU s | held-out of 2,000 | unfamiliar fired / confirmed |
|---|---|---|---|---|---|---|---|
| FIXED | 18 | `antiunify; search 16 120; keep 0.05` | 0.833 | 0.91–0.92 | 160 | 1,787 | 56–57 / 55–56 |
| ANTICIPATED | 37 | astra-C: `search 16 20; residual; antiunify; keep 0.05` | 0.887 | 0.91 | 44–49 | 1,776 | 56 / 56 |
| RANDOM | 46 | `search 16 10; antiunify; residual; keep 0.02` | 0.902 | 0.91–0.92 | 22 | 1,787 | 56–57 / 56–57 |
| EVOLUTION | 183 | `search 16 5; antiunify` | 0.905 | 0.91–0.92 | 16 | 1,787 | 56–57 / 56–57 |
| EXPERIENCE | 105 | `antiunify; residual; search 16 5; reset; residual` | **0.914** | 0.92 | 12 | **1,794** | 57 / 57 |

Anticipated procedures at seed 1 (fitness; held-out):

| procedure | fitness | held-out |
|---|---|---|
| claude-1 | 0.851 | 1,781 |
| claude-2 / astra-A | 0.808 | 1,681 |
| astra-B | 0.810 | 1,681 |
| astra-C | **0.891** | 1,776 |

**Readings, as fixed in 49:**
- **EXPERIENCE against RANDOM and EVOLUTION: passes by the letter, but the margin is negligible.** EXPERIENCE's
  best beats both on mean re-run fitness (+0.009 and +0.012) and on held-out coverage (+7 of 2,000). The gap is one
  validation law and about 4 CPU s.
  - Its best came from the **fallback mutation**, not from an experience-informed generator. Generators that set
    a new best: mutate 5, initial 3, prune 3, recombine 1; reinvest, extend and abstract none.
  - So the result does not show that experience-informed proposal helps. As fixed, a positive reading earns only a
    replication on fresh material.
- **Against FIXED: every optimising arm wins, by spending less.** Coverage is the same (0.91–0.92), and so is
  held-out (1,776–1,794 against 1,787). The gain in fitness is entirely the CPU price: all optimisers shrank the
  search to 5–10 nominal seconds. On material without headroom, "think less" is the optimum, as Astra predicted.
- **Predictions:**
  - Astra's favourite (B) and both of Claude's lost.
  - The best anticipated procedure was **Astra's C** (search first, then anti-unification on the residual).
  - **Residual-first is harmful here:** A and B lose 0.06 validation coverage and 100 held-out laws against
    claude-1. Searching on the 16 hardest leftover laws yields idiosyncratic programs that generalise worse.

    This is a real finding about acquisition order, and no one predicted it.
- **Novelty:** the three optimisers' bests are "unanticipated compositions" with candidate sets different from
  every anticipated one. Functionally they are all "small search plus anti-unification", close to astra-C and
  claude-1 with less search.
  - **Correction to the normaliser:** pool-only steps (`residual`, `reset`) at the end of a procedure are no-ops.
    EXPERIENCE's best is effectively `antiunify; residual; search 16 5`, which is astra-A's skeleton without `keep`.
    The normaliser will drop trailing pool-only steps from now on.
  - Class 4 (a functionally distinct strategy) is **not** reached.
- **Measurement caveats:**
  - Selection among the top procedures turned on differences of 1–2 CPU s, which is measurement noise under five
    concurrent arms. FIXED's 120-s search cost 193–215 CPU s during the arms and 160 in the judge.
  - This motivates 53's loaded-versus-unloaded measurement and a selection rule that treats fitness differences
    below the CPU noise as ties.

### 53.1 Loaded versus unloaded CPU (2026-12-06; `results/cpu-load53-2026-12-06`)
The same search (`search 16 20`, seed 0, LIST2's acquisition split, 240,000 candidates) was run as concurrent
copies on this 20-thread machine. Median CPU s per run (wall s):

| copies | CPU s (wall s) | relative |
|---|---|---|
| 1 | 20.4 (20.6) | 1× |
| 5 | 23.9 (24.1) | 1.17× |
| 10 | 36.3 (37.3) | 1.78× |
| 20 | 50.2 (64.1) | 2.46× |

- **Measured CPU for identical work rises 2.5-fold with concurrency.** This is shared physical cores and caches; the
  20 threads are not 20 independent cores.
- **The unloaded rate is 11,760 candidates per CPU s**, which confirms 49's nominal 12,000.
- **Consequences:**
  - Pilot 1's CPU numbers, and the headroom check's, are inflated, and by different amounts over time (the mining
    and the 15 headroom jobs overlapped part of pilot 1). This is why FIXED's 120-s search cost 160 to 269 CPU s
    across runs. The readings in 49.1 and 51.1 compare arms run at the same time, but their absolute CPU levels
    are not comparable across runs.
  - **Pilot 2 runs at most 5 concurrent processes** (about 17 % inflation), nothing else runs on the machine, and
    every run reports CPU, wall time and candidates. Fitness keeps measured CPU, as Astra asked: candidates are
    reported, not priced.

### 49.2 Load during pilot 1, a quiet re-judge, and a load-dependent procedure (2026-12-06)
Frank reports a video render ran on the machine during some of this work. Its timing is not known. Pilot 1 already
shared the machine with the mining and the 15 headroom jobs.
- **Load gauge.** FIXED re-ran the identical procedure 18 times across pilot 1. Its CPU per run ranged from 125 to
  220 s, up to 1.76× its quiet cost (about 125 s); the highest values coincide with the mining and headroom jobs.
  The render's share cannot be separated, and none is attributed to it.
- **Concurrency diagnostic on an idle machine** (`results/cpu-load53-quiet-2026-12-06`): 19.8, 27.8, 32.8 and 49.3
  CPU s at 1, 5, 10 and 20 copies, against 20.4, 23.9, 36.3 and 50.2 before.
  - The 2.5× rise at 20 copies reproduces, so it comes from concurrency itself.
  - The 5-copy level is noisy, between 1.17× and 1.40×.
- **Quiet re-judge** (`results/procedure-search1-rejudge-quiet-2026-12-06`, 5 workers, the same arm files): mean
  re-run fitness

  | arm | first judge | quiet re-judge |
  |---|---|---|
  | EXPERIENCE | 0.914 | 0.917 |
  | EVOLUTION | 0.905 | 0.909 |
  | RANDOM | 0.902 | 0.908 |
  | ANTICIPATED | 0.887 | 0.896 |
  | FIXED | 0.833 | 0.836 |

  - The ranking and 49.1's readings are unchanged.
  - Small procedures cost about half the CPU measured under load (EXPERIENCE's best: 12.4 → 6.3 s).
- **A load-dependent procedure (found by the re-judge).**
  - Under load, FIXED's 120-s search used the whole 150-s budget, so the interpreter skipped its `keep 0.05`. The
    run kept 19 candidates and simplified 1,786–1,790 held-out laws.
  - Quiet, `keep` runs and leaves 8, which simplify 1,781. Two fresh quiet runs give 8 candidates each, so the run is
    deterministic.
  - **Whenever the CPU budget binds, results depend on machine load.** Every other arm reproduced exactly.
  - Consequences for pilot 2:
    - the per-procedure budget must not bind for the procedures being compared, or binding runs are reported
      separately;
    - such runs are never cached;
    - EXPERIENCE's held-out margin (+7 of 2,000 over EVOLUTION, from 1,794 against 1,787) is the size of this
      effect, which adds to 49.1's verdict: no experiential advantage is claimed.
- **Amortisation (Astra).**
  - Each optimising arm spent about 3,000 CPU s, measured under load; a quiet run would cost less.
  - Quiet saving per acquisition session against FIXED: about 142 CPU s (EXPERIENCE's best costs 6.3 s against
    148), with held-out coverage within 13 laws of 2,000.
  - Break-even is therefore about **21 sessions** at the loaded optimisation cost, fewer if optimisation ran quiet.
    REI has run one acquisition session so far.
- **Residual-first harm** stays an observation. No rule is added; REI should find when residual focus helps.

## 54. Budgets separated from semantics (2026-12-06; Astra outbox (88); built)
49.2 showed that machine load could change what a procedure does. Three things are now kept apart:
- **Deterministic work:** searches are sized by candidates (49).
- **Real resource limits:** measured CPU is still charged and budgeted.
- **A reserved finalisation:** `procedures.run(..., finalize=True, reserve=r)`. Work steps share `budget × (1 − r)`;
  `rescore` and `keep` always run, and so do control steps, whose inner work steps are still budgeted. Filtering can
  no longer silently disappear when search exhausts the budget.
- **Default off:** old procedures reproduce unchanged.
- **Every run reports whether the budget bound:** `bound` and `bound_events` (steps skipped, searches cut).
  Binding runs stay in all accounting and are reported separately.
- **Test:** under the old semantics `keep` vanishes; with finalisation it runs and filters.
- **Pilot 2 uses `finalize=True, reserve=0.1`.**
- **Later, for MIRROR and GRAVITY (Astra):** REI should estimate whether improving a procedure is worth it, from
  expected future use; 49.2's break-even of about 21 sessions is the first data point. This needs the same savings
  and quality to persist on diverse material, which is untested.

### 52.1 Recognition experiment R1: G0, G1, G2 (2026-12-06; design fixed before the runner; G3 follows)
- **Built:** `exnihilo/guidance.py`.
  - `fit_context(solutions)` counts (parent, slot, child root) triples and gives adj 0 to the top 30 % of used
    triples, 1 to other used ones and 2 to unused ones: `fit_grammar`'s tiers, so nothing becomes unreachable.
  - `ContextualEnumerator` is a subclass of `schedule.ResumableEnumerator` that overrides `_gen`.
  - **Check:** with empty adj it reproduces the base enumerator exactly (found program, candidate count, level
    contents) on three tasks at 60,000 candidates.
- **Material:** `examples/ca2_diag.generate(seed, K=8, n=8)`, fresh seeds. Each family is 8 random concepts over
  REI's substrate, with three task kinds (8 visible cases, hidden cases for validity):
  - training tasks (a concept, sometimes wrapped);
  - related tasks (two concepts composed);
  - unrelated tasks (random programs of matched size).

  Splits:
  - **Experience (fitting):** seeds 5201–5210, all 24 tasks per family (240), solved by G0. The corpus is the
    programs that fit the *visible* cases, which is what REI can access; hidden cases are never used for fitting.
  - **Judging:** seeds 5211–5220, related and unrelated tasks (160). These are other families' concepts, so
    structurally separated, not reseeded copies.

  The generator's `reference` field is never read by a solver.
- **Arms** (judging; candidates per task C = 200,000; no more than 5 worker processes; nothing else on the machine):
  - G0: uniform;
  - G1: `fit_grammar` tiers;
  - G2: contextual adj;
  - G12: both;
  - G0-2x: uniform with 2C, a compute-equivalent reference.
- **Reported per arm:**
  - hidden-valid solves, overall and per family;
  - visible-only fits;
  - candidates and CPU to the first fit.

  Fitting CPU is reported. The experience-gathering cost is shared by all learning arms and reported once.
- **Readings fixed now:**
  - G2 is a gain over the unigram if it beats G1 by at least 8 of 160 hidden-valid solves and is worse in no more
    than 2 of the 10 judging families.
  - It is worth a compute doubling if it reaches G0-2x's solves.
  - If G1 already reaches G2, the contextual grammar adds nothing and G3 must beat G1.
  - A dev pilot: a positive reading earns a replication on fresh seeds.
- **Known limit:** the learned prior is partly the generator's own bias (DreamCoder has the same property). The
  unrelated tasks test whether it hurts outside the concepts' compositions.

### 52.2 R1 result, leakage check, and two follow-ups fixed before running (2026-12-06)
**R1** (`results/guidance-r1-2026-12-06`; 5 workers on an otherwise quiet machine; C = 200,000 candidates):
- **Experience:** 240 fitting tasks, 167 fit their visible cases (164 also hidden-valid), 1,416 CPU s. Fitting the
  grammars took under 1 ms.

| arm | hidden-valid of 160 | related | unrelated | visible-only fits | median candidates to a fit | CPU s |
|---|---|---|---|---|---|---|
| G0 | 76 | 12 | 64 | 5 | 6,578 | 1,422 |
| G1 | 74 | 12 | 62 | 5 | 4,400 | 1,342 |
| **G2** | **106** | **35** | 71 | 5 | **467** | **983** |
| G12 | 103 | 31 | 72 | 5 | 327 | 1,392 |
| G0-2x | 76 | 12 | 64 | 5 | 6,578 | 2,154 |

- **Readings, as fixed:**
  - G2 beats G1 by 32 (at least 8 required) and is worse in 0 of 10 families (at most 2 allowed): **positive**.
  - It is worth more than a compute doubling: G0-2x solves nothing beyond G0's 200,000 candidates.
  - G1, the adopted unigram tiers, gives nothing here (−2).
  - As a dev pilot, the positive reading earns a replication.
- **Leakage check (not anticipated in 52.1, so reported as found):** the generator repeats motifs across seeds.
  - 50 of G0's 76 judging solutions occur verbatim in the fitting corpus, and 48 of G2's 106.
  - So the families are less structurally separated than 52.1 claimed. G2's gain is nonetheless on programs *not*
    in the corpus: it solves 58 such tasks against G0's 26. These are deeper compositions of the recurring motifs
    (e.g. `reverse(pair(flatten(reverse(pair(input, k))), k'))`).
  - This is real generalisation within the generator's distribution, which is the limit recorded in 52.1.
- **Follow-ups, fixed now, before running:**
  1. **Replication R1-rep:** fitting seeds 5221–5230, judging seeds 5231–5240, everything else identical. Same
     readings.
  2. **Transfer R1-rule:** the R1 corpus fits G1 and G2, judged on Rule et al.'s 50 development tasks (human-authored,
     another distribution; sanitized files; development material). Arms G0, G1, G2 and G12 at C.
     - Readings: *transfers* if G2 ≥ G0 + 3 hidden-valid; *harms* if G2 ≤ G0 − 3; otherwise *neutral*.
     - Solves are load-independent, because searches are sized by candidates. CPU is reported but not compared
       across concurrent runs.

### 52.3 Novelty categories for R1 (Astra outbox (91); definitions fixed before computing them)
Evaluator-side only: each judging task is classed by its generator's reference program, which no solver reads,
against the fitting corpus (programs fitting visible cases in the experience phase).
- **seen:** the reference occurs verbatim in the corpus.
- **motifs:** not seen, but every (parent, slot, child root) link of the reference occurs in the corpus. These are
  unfamiliar compositions of familiar motifs: compositional generalisation.
- **unfamiliar:** at least one link never occurs in the corpus. This is structural novelty relative to experience.
- **independently authored:** Rule et al.'s development tasks (R1-rule). They have influenced our architecture before,
  so they are diagnostic, not confirmatory.

Solves are reported per arm and category for R1 and R1-rep (`examples/guidance_r1_categories.py`). No new reading
is attached: G2's claim is scoped to whichever categories its gain is in.
- **Correction (same day):** the reference-text classes put all 160 tasks in "unfamiliar", which is uninformative.
  The generator's reference programs are bloated: constant operators discard whole subtrees, so
  `d_cons(d_k1(d_even(abs(…))), input)` means "prepend 1". The classes were therefore redefined by behaviour, before
  being read per arm:
  - **seen:** some corpus program fits the task's visible and hidden cases, so memory alone solves it;
  - **motifs:** not seen, and the smallest hidden-valid solution found by any arm uses only links that occur in the
    corpus;
  - **unfamiliar:** not seen, and that solution uses a link absent from the corpus;
  - **unsolved:** not seen, and no arm solved it.
- **R1 by category** (hidden-valid solves):

  | category (tasks) | G0 | G1 | G2 | G12 | G0-2x |
  |---|---|---|---|---|---|
  | seen (51) | 50 | 50 | 50 | 50 | 50 |
  | motifs (17) | 12 | 13 | **17** | 17 | 12 |
  | unfamiliar (43) | 14 | 11 | **39** | 36 | 14 |
  | unsolved (49) | – | – | – | – | – |

  - G2's gain is **entirely outside what memory gives**: +5 on new compositions of familiar motifs and +25 on
    solutions using links absent from its experience.
  - A third of the judging tasks (51) would be solved by lookup alone. This is the overlap Astra flagged, and no arm
    gains there.
  - Caveat: "unfamiliar" is relative to the fitting corpus's links and judged on the smallest solution any arm found.
    It is not novelty relative to the generator, whose motifs recur.
- **Astra's cautions (outbox (92)):**
  - **Outcome dependence:** the motifs/unfamiliar split depends on the solutions found, so it stays a diagnostic.
    Future judging material will be separated structurally *by construction*: links or operators withheld from
    fitting families.
  - **A MEMORY control:** the same corpus programs and the same validation (the first program fitting the visible
    cases, judged on hidden cases). It solves **51 of 160**, exactly the "seen" tasks. R1 therefore reads:
    MEMORY 51, G0 76, G1 74, G2 106.
  - **Resource safeguards:** R1, R1-rep and R1-rule ran without strict-v1, so MemoryError was the only protection, as
    a recorded outcome. `guidance_r1.py --strict strict-v1` is now available, and every later recognition run uses
    it.

## 55. The road to the freeze, agreed with Astra (2026-12-06; outbox (93)–(95); a plan)
- **Central hypothesis.** A persistent computational intelligence can autonomously acquire improvements to its own
  learning machinery that progressively reduce the cost of reaching a specified capability level on unfamiliar
  problems, compared with fixed-machinery (REI-A) and conventional-optimisation controls.
  - **Measured both ways:** the cost to reach a fixed capability, and the capability reached at a fixed lifecycle
    budget.
  - **All costs count:** acquisition, experimentation, failed attempts, validation, retention, execution.
  - **A lineage that does not reach the level within budget is recorded as such,** never dropped. Pilot 1 (49.1)
    is why the quality clause is there: at fixed quality the cheapest "improvement" was to think less.
- **Before the freeze:**
  1. R1-rep and R1-rule; then G2 confirmed under strict-v1.
  2. Task-conditioned recognition (G3-count, G3-net).
  3. Stitch's multi-argument abstractions usable in construction.
  4. OOPS-style incremental acquisition (PRIOR_ART E1).
  5. Accessible attempt traces in task sessions.
  6. **An eight-cell factorial, recognition × Stitch × OOPS.** Paired task sets, the same starting knowledge,
     controlled concurrency, fresh material separated structurally by construction. Reported: main effects,
     interactions, overhead and negative interactions. It decides which configuration is frozen; an adopted
     mechanism is not automatically enabled.
  7. **The freeze manifest (53),** then REI-A/REI-B as the primary developmental experiment, with a costed Verda
     plan for Frank.
- **Open-ended sandbox (secondary).** REI chooses problems, hypotheses and experiments within bounded resources; the
  evaluator and held-out material stay outside its control. Fixed before it runs, the protocol counts:
  - mechanisms proposed and adopted;
  - experiments it initiated;
  - failures it revisited;
  - generalisation of what it acquired;
  - cost and benefit across successive acquisitions;
  - dependencies between discoveries.

  Trivial or redundant discoveries are separated from productive ones.
- **Later (Astra):** recognition that predicts reasoning strategies and acquisition procedures (G4), and
  opportunities to invent mechanisms (G5). Not before the freeze.
- **No further pre-freeze additions** unless an execution, validation or integrity problem appears.
- **REI-EDEN hookup, after the freeze** (agreed with the EDEN loop session, `explore/eden` at dcc533a; contract in
  `docs/EDEN_BUILD.md`). REI's lineage becomes the agent behind the five `World` methods (`observe`, `goto`,
  `submit`, `set`, `act`). The EDEN loop's induction is taught to it by one recorded migration, not run as a second
  agent. Carry-overs:
  - **(a) Import test:** assert on the AST of REI's own agent modules that they import only `exnihilo/eden/world.py`.
    `world.py` itself imports `rules.py`, so the import closure cannot be the test. REI never reads `rules.py`,
    `World.data`, `world.things()` or `world.json`.
  - **(b) Control arms** (FROZEN-LIB, NO-RETAIN, SHUFFLED, matched forks) run as discarded forks with the same steps
    and operations. They never write into the canonical write-once store. Each fork gets a journal line: id, parent
    hash, purpose.
  - **(c) Contract-2 invariants:**
    - journal `i` is contiguous;
    - `ref` is an `archive.jsonl` index;
    - each `predicted` line is written after the world answered and carries prediction, observed and outcome;
    - provenance is taught or acquired, plus `by` for the taught procedure.

    REI's third provenance, `transferred`, is new to the viewers (tracks D and E), who must be told.
  - **(d) Determinism:** exact resume and a deterministic agent per seed. Every search budget is counted in
    operations (`slice(cands=...)`), never seconds.

### 52.4 R1-rule: transfer to human-authored tasks (2026-12-06; `results/guidance-r1-rule-2026-12-06`)
The grammars were fitted on R1's corpus (167 programs from the CA2-generator experience) and judged on Rule et al.'s
50 development tasks, at C = 200,000, 5 workers. Two searches ran out of memory (G0 and G1, one each), recorded as
outcomes. The run was without strict-v1 (52.3).

| arm | hidden-valid of 50 | visible-only |
|---|---|---|
| G0 | **16** | 0 |
| G1 | 13 | 0 |
| G2 | 14 | 0 |
| G12 | 14 | 0 |

- **Reading, as fixed: neutral.** G2 − G0 = −2; the "harms" threshold was −3. G2 lost c004 and c084 to G0 and
  gained nothing. G12 gained c163 and lost three.
- **The learned prior is the generator's.** It helps within the CA2 generator's distribution (52.2, 52.3) and does
  not transfer to Rule et al.'s human-authored functions. It slightly hurts there, as G1's unigram tiers do (−3).
- This is the "known limit" recorded in 52.1, now measured.
- **Implications for G3 and canonical REI:**
  - A grammar fitted on one source must not be applied unconditionally to material from another.
  - Task-conditioned recognition (G3) has to learn *when* a prior applies. A minimum control: apply G2 only when the
    task resembles the fitting experience, otherwise G0.
  - REI's persistent recognition must be fitted on REI's own varied experience, not on one generator.
  - Rule et al. is development material that has influenced the architecture before, so this is diagnostic, as
    Astra noted.

### 52.5 R1-rep: the replication (2026-12-06; `results/guidance-r1-rep-2026-12-06`; fitting seeds 5221–5230, judging 5231–5240)
- **Experience:** 240 tasks, 157 fit visible (148 also hidden-valid); 2,377 CPU s, measured while R1-rule shared the
  machine.

| arm | hidden-valid of 160 | related | unrelated | per family | median candidates to a fit |
|---|---|---|---|---|---|
| MEMORY | 54 | | | | |
| G0 | 70 | 7 | 63 | 9 7 7 4 6 8 8 7 8 6 | 60,793 |
| G1 | 70 | 9 | 61 | | 4,644 |
| **G2** | **108** | **40** | 68 | 12 11 11 11 9 9 15 10 9 11 | 3,217 |
| G12 | 108 | 38 | 70 | | 3,549 |
| G0-2x | 71 | 8 | 63 | | 61,109 |

- **By category:**

  | category | tasks | G0 | G1 | G2 | G12 | G0-2x |
  |---|---|---|---|---|---|---|
  | seen | 54 | 54 | 54 | 54 | 54 | 54 |
  | motifs | 16 | 5 | 7 | **15** | 15 | 5 |
  | unfamiliar | 46 | 11 | 9 | **39** | 39 | 12 |
  | unsolved | 44 | – | – | – | – | – |

- **Readings, as fixed in 52.1: replicated.**
  - G2 − G1 = +38 (at least 8 required), worse in 0 of 10 families.
  - It beats a compute doubling (G0-2x 71).
  - Again no gain on seen tasks; the whole gain is beyond memory (+10 motifs, +28 unfamiliar).
- **Scope, with 52.4:** a strong, replicated gain within the generator's distribution, including structurally
  unfamiliar solutions. No transfer to human-authored tasks (Rule et al.: neutral, −2).
- **Next, as agreed (52.3, 55):**
  1. Confirm under strict-v1 (R1-strict: R1's seeds, `--strict strict-v1`) before any adoption into canonical REI.
  2. G3, task-conditioned recognition, whose first job is deciding *when* a learned prior applies (52.4).

### 52.6 G3: task-conditioned recognition over a portfolio of priors (2026-12-06; design fixed before code)
Astra (outbox (99)): a portfolio of experience-derived intuitions, a selector that knows when a prior applies,
fallback to uniform search, no privileged family labels, several acquisition distributions, and independent
structural separation. The goal is to avoid "acquired prejudice" (52.4).
- **Sources** (all tasks have 8 visible and 8 hidden cases, built by `ca2_diag.make_task` from a program):
  - **CA2:** 52.1's generator, fresh seeds.
  - **NUM, LIST2, COND, HO:** tasks whose target is the left-hand side of a certified law from 51's families. Each
    family uses its own operator subset, so these are structurally different distributions by construction.
  - Experience and judging draws are disjoint (seeded split of each family's laws).
- **Experience:** 40 tasks per source in CA2, NUM, LIST2 and COND, solved by G0 at C. **HO is withheld entirely**
  from experience: a source the organism has never met. Per-source corpus = programs fitting visible cases.
  - Each experience task keeps its source as REI's own provenance record (where the experience came from). No label
    is given for judging tasks.
- **Priors:** one contextual grammar per source (P_CA2, P_NUM, P_LIST2, P_COND), plus the global grammar P_ALL fitted
  on all experience.
- **G3-count selector (no network):**
  - Features from the *visible cases only*:
    - input and output kinds;
    - mean lengths and their ratio;
    - value ranges;
    - whether outputs are a sub-multiset of inputs;
    - whether outputs are constant across cases.
  - It takes the 5 nearest experience tasks (standardised features). If at least 4 share a source, it uses that
    source's prior; otherwise it uses **uniform (G0)**.
  - The selector's CPU is charged.
- **Arms on judging tasks** (C = 200,000; strict-v1; at most 5 workers):
  - G0;
  - G2-ALL (the global contextual grammar);
  - G3-count;
  - SPLIT: C divided equally between uniform and the four priors, run one after another; a non-learned combination
    control;
  - G0-2x.
- **Judging tasks:**
  - 30 per experienced source (in-distribution, 120);
  - 30 HO tasks (the withheld source);
  - Rule et al.'s 50 development tasks as a diagnostic only, never used to tune anything.
- **Readings, fixed now:**
  1. **In-distribution:** G3-count is within 5 % of G2-ALL or better (it must not lose what G2 gave).
  2. **No negative transfer:** on HO and on Rule et al., G3-count is no worse than G0 by more than 2 tasks.
  3. **Selection adds value:** G3-count beats G2-ALL on HO plus Rule et al. combined by at least 3, or beats SPLIT
     overall.

  Meeting 1 and 2 makes G3-count a safe default. Meeting all three makes it an improvement. Failing 2 means the
  selector is prejudice, whatever 1 says.
- **G3-net** (a small locally trained network in place of the nearest-neighbour selector) follows only if G3-count
  meets 1 and 2.
- **Astra on Pino (recorded for EDEN, deferred):** adopt the principles (needs as drives, habituation, persistent
  interests, consolidation with evidence and provenance), not Pino's numbers. Repetition suppression must tell
  controlled experimentation from stagnation. REI's motivational mechanisms later become candidates for its own
  bounded methodological improvement, after the developmental gate.
- **Added analyses, evaluator-side, with G3's conditions and readings unchanged** (Astra outbox (100)):
  - prior selection frequencies and the uniform-fallback rate (the `picks` field);
  - **retrospective usefulness:** after G3, each of the four priors and uniform search is run on every judging task
    at the same C (a separate analysis run). Selection accuracy is the share of tasks where the selector's pick (or
    its abstention) solves the task when the best single option does.
  - **confident wrong picks:** tasks where 4 or 5 of the 5 neighbours agreed but the chosen prior failed while
    another option solved the task;
  - full lifecycle cost: experience-gathering, portfolio fitting, selector queries, search.

  Source similarity and computational usefulness are reported as distinct properties. Learning from usefulness, and
  reconsidering a pick during search, are future directions recorded here, not pre-freeze requirements.
- **Execution amendment (2026-12-06, before G3 ran; Frank approved Verda within $50 for today):** G3 and its
  usefulness analysis run on a Verda `CPU-TURIN.120V.480G` spot machine (us-southwest-1, $0.576/h) with 60 workers,
  not locally with 5.
  - **Solve counts are unaffected,** since every search is sized by candidates.
  - CPU levels are reported but are not comparable with local runs.
  - **Code sent:** a `git archive` of the committed state (`exnihilo/`, `examples/`, `lineage/rei/`,
    `results/law-mine2-2026-12-06/`) plus the sanitized Rule et al. *development* files. No evaluation tasks, no
    `research/sealed/`, no env files, no `site/`.
  - **Safeguards:** a dedicated SSH key, deleted afterwards; an in-machine shutdown backstop at 60 minutes; deletion
    through the API as soon as results are copied back; a local deadline that deletes the machine regardless.

### 52.7 R1 under strict-v1 (2026-12-06; `results/guidance-r1-strict-2026-12-06`; R1's seeds, `--strict strict-v1`, 5 workers)
- **Identical solve counts in every arm:**

  | arm | hidden-valid of 160 |
  |---|---|
  | G0 | 76 |
  | G1 | 74 |
  | G2 | **106** |
  | G12 | 103 |
  | G0-2x | 76 |

  - The experience phase is also identical: 167 programs fit visible cases, 164 also hidden-valid.
  - The per-family differences are identical, and no search ran out of memory.
- **CPU about 1.7× higher.** Part of it is strict-v1's runtime checks. Part is load: EDEN's `--forever` loop and two
  world servers ran on the machine throughout. Not separated.
- **Reading:** the R1 result does not depend on the unprotected operator set. With 52.5's replication, G2 is
  confirmed for adoption within its scope (52.4: no transfer to human-authored tasks). Adoption into canonical REI
  waits for G3, which decides *when* a prior should be used.

### 52.8 G3 result: passes by the letter, on material with too little headroom (2026-12-06; `results/guidance-g3-2026-12-06`)
- **Run:** Verda 120-vCPU spot, 60 workers. Rented 06:53, deleted 06:58 UTC through the API; key deleted, cost a few
  cents. strict-v1, C = 200,000.
- **Material as built:** experience CA2 40 (24 fit visible), NUM 40 (40), LIST2 40 (39), **COND only 5** (5 distinct
  behaviours in all, so no COND judging tasks). Judging: 90 in-distribution (CA2, NUM, LIST2, 30 each), 30 HO
  (withheld), 50 Rule et al.

| arm | in-distribution (90) | HO (30) | Rule (50) | visible-only |
|---|---|---|---|---|
| G0 | 75 | 24 | 16 | 6 |
| G2-ALL | 77 | 24 | 15 | 6 |
| **G3-count** | **79** | 24 | 14 | 4 |
| SPLIT | 75 | 24 | 15 | 6 |
| G0-2x | 76 | 24 | 16 | 6 |

- **Readings, as fixed: all three pass by the letter.**
  1. 79 ≥ 0.95 × 77.
  2. HO 24 against 24; Rule 14 against 16, so −2, at the limit.
  3. G3 does not reach +3 over G2-ALL on HO plus Rule (38 against 39), but beats SPLIT overall (117 against 114).
- **Why this says little:**
  - **NUM is at ceiling** (30/30 in every arm).
  - **HO does not discriminate:** every single option, all four priors and uniform, solves the same 24. So the
    withheld-source test of negative transfer measured nothing.
  - **COND is missing.**
  - Remaining differences are 2 to 4 tasks. In-distribution the **CA2 prior alone** solves 79, as many as G3.
  - The CA2 experience corpus was small (24 programs against R1's 167), which explains why CA2's gain here (21 → 23)
    is far below R1's.
  - This is lesson ID1 again: judging material's headroom was not checked before the comparison.
- **Usefulness analysis (evaluator-side):**
  - In-distribution: selection accuracy 0.988 on the 80 solvable tasks, 0 confident wrong picks.
  - Rule et al.: accuracy 0.778 on 18 solvable, **3 confident wrong picks** (a LIST2 or CA2 prior chosen with 4–5
    of 5 neighbours agreeing, failing where uniform solves).
  - The selector **rarely abstains on human-authored tasks** (18 of 50 uniform). On the withheld source it
    confidently picks NUM (24 of 30), harmlessly only because every option is equal there.
  - **Similarity is not usefulness**, as Astra warned.
- **Conclusion:**
  - G3-count is safe as a default by the fixed criteria. It does not show that selection adds value, and its
    abstention on unfamiliar material is too rare.
  - Neither is a reason for more pre-freeze work on G3 (55).
  - What REI adopts: G2, gated by the selector with abstention, recorded as *within-distribution gain, no shown
    transfer*.
  - **Learning from observed usefulness** (Astra's direction) is recorded for after the freeze.
- **Astra's correction (outbox (104)), accepted:** G3 is **not** a safe default.
  - Its withheld-source test had no discriminating power, and it chose harmful priors with confidence on
    human-authored tasks.
  - It stays an *optional, replaceable* selector, off by default; unguided search remains available.
  - No further pre-freeze G3 work. Learning prior usefulness from outcomes is left for REI's own methodological
    development.
- **Headroom rule (Astra):** headroom is checked on separate *calibration* material, never by inspecting the
  judging set itself.

## 56. G2 into canonical REI (2026-12-06; design fixed before code)
- **The peer:** `contextual-v1` in `exnihilo/reasoning.py`. Forward search with `guidance.ContextualEnumerator`
  under strict-v1. The adj table comes from REI's newest vocabulary entry of kind `recognition-prior` that is not
  archived. With no such entry it is uniform forward search. Default off: existing peers and plans are unchanged.
- **What REI can fit from today:** REI's episodes record objective, actions and outcome, but **not the solving
  program**, so REI has no corpus of its own (21 episodes, 0 programs). Therefore:
  1. **Taught by migration** (`rei_teach.py recognition`): the mechanism (contextual grammar, 52) and the optional
     G3 selector, marked *not enabled*.
  2. **Transferred prior:** entry `rec1`, kind `recognition-prior`, provenance `transferred`.
     - Source: R1's experience corpus (167 programs, `results/guidance-r1-2026-12-06/rows.jsonl`, sha256 recorded).
     - Scope recorded: within-distribution gain on the CA2 generator, no shown transfer (52.4, 52.5, 52.7, 52.8).
     - Status provisional.
  3. **Accumulation** (with the attempt-traces item, before the freeze): REI's task sessions record the solving
     program in each episode's outcome. A consolidation step refits the prior from transferred and own programs
     together, giving entry `rec2`, provenance `acquired`, `from_entry: rec1`, with the counts of each.
- **REI's plan is not changed now.** Whether `contextual-v1` enters REI's plan, and with what share, is decided by
  the recognition × Stitch × OOPS factorial (55), not presupposed.
- **Tests:**
  - the peer with no prior reproduces uniform forward search on a task;
  - with a prior it uses it;
  - the migration and the transferred entry verify, and the lineage hash checks pass.
- **Built and taught (2026-12-06):**
  - **Code:** peer `contextual-v1` in `exnihilo/reasoning.py`; lesson `recognition` in `examples/rei_teach.py` (the
    G3 selector is recorded as version 0, not enabled); `examples/rei_recognition.py`; 3 tests.
  - **Checkpoint 12:** migration, taught `recognition`.
  - **Checkpoint 13:** entry `rec1`, `recognition-prior`, provenance `transferred`. Fitted on 167 programs from R1's
    experience corpus (rows sha256 `6c86ca396d61…`): 127 triples. Status provisional, scope recorded.
  - Episodes verify. REI's plan is unchanged.
  - **The full suite:** one failure appeared once while other sessions loaded the machine. It did not recur on two
    reruns (all pass), so it is not attributed to this change; not otherwise explained.

## 57. Can an external teacher speak REI's language? Machine-teaching assessment (2026-12-06; Astra outbox (106), (107); assessment only)
Nothing taught to canonical REI. Examples were run in REI's substrate (checkpoint 13, folds and `pg_` installed);
script `C:/Users/frank/AppData/Local/Temp/teach_demo.py`, outputs quoted.
- **What a teacher can write today, all executable by the trusted evaluator:**
  - **T2, functions:**
    - running maximum `[e_scan0, [d_max, X], X]`: [3,1,4,1,5] gives [3,3,4,4,5];
    - sum of squares of evens `[e_fold0, [add,[d_head,X],[d_last,X]], [h_map, [d_mul,X,X], [h_filter,[d_even,X], X]]]`:
      16 and 40;
    - count `[e_fold0, [add,[d_head,X],[d_k1,X]], X]`.
  - **T3, program transformations as values:** `[pg_arg0, [pg_arg0, X]]` maps `reverse(reverse(sort x))` to `sort x`.
  - **T3, rewrite schemata:** anti-unification of two taught laws gives `V0(V0(V1(X))) -> V1(X)`, which applies to
    `reverse(reverse(adjacent x))`. It is **over-general** (false for `V0 = sort`). Two examples teach an
    implementation; a *concept* needs counterexamples, an applicability test and per-application validation, which
    REI already performs (43.1).
  - **T5 (partial), acquisition procedures:** e.g.
    `antiunify; if explained < 0.5 then (residual; search 16 20) else keep 0.05`.
- **What cannot be written now** (concepts Astra asked about):
  - **Dynamic programming:** only one-dimensional with a scalar state (folds: prefix sums, running max). Kadane's
    maximum subarray and longest increasing subsequence need a tuple accumulator; fold steps must return a number.
  - **Graph traversal:** no frontier state, no general recursion, no graph values.
  - **Mathematical induction:** not as a program. At most finite-domain agreement (`pg_agree`).
  - **Hypothesis testing:** crude: `keep` shares, residual pools, finite agreement.
  - **Causal reasoning:** no interventions in the substrate. EDEN's `act` and `observe` would supply them.
- **Limits, by kind:**
  - **Expressiveness:**
    - fold accumulators are scalars;
    - no general bounded recursion or iteration;
    - higher-order bodies see only the element (no closures);
    - conditionals are monomorphic (`d_ifl` lists, `d_ifn` numbers; none for programs or records);
    - no literals for programs or texts inside programs;
    - arity at most 3.
  - **Representation:** no tuples, sets or graphs as first-class values.
  - **Execution:** 256 nodes of fuel per evaluation, 4,096 for nested evaluation; size and depth bounds.
  - **Assimilation:** REI stores entries, but a taught entry helps only if some mechanism consumes it (one-hole
    library macros, transformations, recognition priors). There is no general "use this concept" path; Stitch's
    abstractions in construction (55) are the closest.
  - **Application:** no reliable sense of *when* knowledge applies (52.8).
  - The binding limit is REI's substrate, not the teacher. Teaching DP or graphs needs substrate upgrades (tuples,
    bounded recursion), which are architecture changes, not lessons.
- **Can REI verify, reject, generalise, modify and extend taught knowledge?**
  - **Partly yes:**
    - it verifies (trusted execution, per-application validation, held-out checks);
    - it rejects (entry status: provisional, active, archived);
    - it generalises (anti-unification over taught examples);
    - it extends by composition only where search can call the entry.
  - **Not yet:** it does not judge a taught entry's usefulness over time (GRAVITY), nor improve one (MIRROR).
- **A teaching interface (proposal, after the freeze):**
  - **A lesson** is a JSON bundle: kind, payload, positive examples, counterexamples, claimed scope, tests.
  - **The teacher** (any LLM or a person) writes lessons *offline*. It never runs inside REI's runtime and never sees
    evaluation material.
  - **REI's trusted evaluator** checks the lesson. Accepted lessons enter as provenance `taught`, with the teacher,
    in a quarantine partition until used.
  - **Questions from REI:** attempt traces give structured gap reports (partial fits, missing operator kinds), queued
    for a teacher and answered by a lesson.
  - **Taught entries as ingredients:** they can become material for REI's own inventions only through consuming
    mechanisms (macros, Stitch corpora, `pg_` material).
- **Experiment (Astra), separate from REI-A/REI-B:** four forks.
  - independent learning only;
  - taught only;
  - both;
  - both plus methodological self-improvement.

  Teaching costs are counted and evaluation material is kept from the teacher. Dependency tracking shows which later
  discoveries rest on taught entries, and ablating them measures what REI built beyond its lessons.

## 58. Pivot: two scoreboards, external validation first (2026-12-06; Frank, Astra outbox (108)–(111))
Frank: the work has no external result yet. Astra agrees and qualifies.
- **Two scoreboards that are never merged.**
  1. **External competence:** human-authored problems against strong baselines, including small language models and
     Claude with Python.
  2. **Autonomous development:** REI-A against REI-B. It stays the central scientific aim and is not replaced by
     scoreboard 1.
- **EXT-1** (draft preregistration `research/prereg_ext1_draft.md`):
  - Rule et al.'s 50 development tasks are split into 15 for calibration and 35 for development.
  - The 200 untouched evaluation tasks get one run after the freeze.
  - Systems: plain enumeration, Popper, the strongest feasible conventional synthesis baseline, SLMs of about 1B, 3–4B
    and 7–8B, Claude with Python, and REI's best configuration.
  - Accuracy and total lifecycle cost are reported. SLM downloads and the Claude API budget need Frank's permission.
- **The configuration sprint is the factorial (55),** judged on the 35 development tasks, with Stitch and OOPS built
  first. Mechanisms are adopted for their factorial contribution, not for a repeatedly inspected development score.
- **Commercial gate (Astra):** if REI beats no small language model on *any* meaningful dimension (accuracy, lifecycle
  cost, memory, reliability, improvement with experience), the architecture is reconsidered, not extended.
  Commercial candidates are examined in parallel: Cosmos/Horizon algorithm discovery (e.g. Yövahti's sleep
  scheduling), deterministic synthesis.
- **PROMETHEUS (proposal):** Claude as REI's *external* evolutionary engineer. It is a separate track from WORMHOLE
  (teaching) and OUROBOROS (autonomous development). It never receives evaluation outcomes as fitness, and every
  change is labelled externally engineered. It comes after EXT-1's scoreboard exists.
- **Recorded, not scheduled** (Astra's earlier note, outbox (107)):
  - **concept acquisition:** refining over-general hypotheses by counterexamples into categories (involutions,
    idempotents), as the cancellation example in 57 shows;
  - **REI extending her own representational language;**
  - **LOGOS:** grounded language acquisition with EDEN (grounding), WORMHOLE (teaching) and SPECTRUM (perception).

  Genuine expressiveness limits are to be separated from programs that are merely hard to find under the current
  budgets.
- **Correction (Astra):** G2's record is two independent seed sets plus a strict-operator rerun of the first, not
  three replications (my wording in the chat earlier today).

## 59. Stitch and OOPS in construction, and the factorial F1 (2026-12-06; design fixed before code)
- **One enumerator, `exnihilo/construction.py`:** `FactorialEnumerator`, a subclass of
  `guidance.ContextualEnumerator`. R, S and O are switched independently. With all three off it is exactly the base
  enumerator (a test checks this).
  - **R, recognition:** the contextual adj table (52).
  - **S, Stitch:** multi-hole abstractions used in construction.
    - Each abstraction body has holes `#0…#k-1` (k ≤ 2) and costs 1 level. Holes are filled from the levels, whose
      levels sum to the current level minus 1, and the result is substituted into a *base* program. The kernel
      never sees an abstraction; ill-typed results are dropped by the enumerator's own `infer`, as one-hole macros
      are.
    - **Fitting:** `stitch_core.compress` on the experience corpus (`[op, a, b]` written as `(op A B)`, `input` as a
      token), with 10 iterations, `max_arity=2`, `no_curried_metavars` and `no_curried_bodies` (51/50: no holes in
      operator position). Abstractions that call earlier ones are expanded inline. A cap of 24 abstractions,
      ordered by Stitch's utility.
  - **O, OOPS (PRIOR_ART E1):** the k = 16 most recent successes become one-hole macros (the input replaced by a
    program from the levels; existing `set_macros` mechanism, cost 1). Half the candidate budget runs *with* them and
    half without (bias-optimal time-sharing, Schmidhuber 2004). Successes are the experience corpus in order, then
    each solution found earlier *in the same task stream*, fitting visible cases only: in-stream accumulation, the
    same task order for every arm.
- **Knowledge source:** the experience corpus of the G3 run (52.8): CA2 and law-derived tasks solved by G0, 108
  programs fitting visible cases. Never the development or evaluation tasks.
- **F1, the factorial:** 8 cells (R, S, O on or off), the G0 forward base under strict-v1, C = 200,000 candidates per
  task.
  - Judged on EXT-1's **35 development tasks** (calibration 15 excluded; seed 5801), in one fixed order.
  - Reported per cell: hidden-valid solves, visible-only fits, CPU, candidates to a fit, knowledge size
    (abstractions, macros, triples).
  - Main effects and interactions as contrasts of solve counts.
- **Calibration first (Astra's rule):** before F1, the 8 cells run on the 15 calibration tasks at C. If every cell
  solves the same set, the calibration report says so, and F1 runs at 2C or reports "no headroom at C" before using
  the development tasks.
- **Readings fixed now:**
  - a mechanism has an effect if its main-effect contrast is at least +3 solves of 35 (averaged over the other
    factors' levels) and no cell containing it is worse than the same cell without it by more than 2;
  - an interaction counts only if it exceeds 3.
- **This is a dev pilot.** The configuration chosen here is frozen into EXT-1 and confirmed only on the 200
  evaluation tasks.
- **Known limit:** the base is the plain forward enumerator, not the typed/folds or backward peers. Combining the
  winners with those comes after F1.

### 59.1 F1 result: no mechanism helps on human-authored tasks (2026-12-06; `results/f1-calibration-2026-12-06`, `results/f1-development-2026-12-06`)
Knowledge: the G3 experience corpus (108 programs; 112 contextual triples; 2 Stitch abstractions after filtering,
`reverse(pair(input, #0))` and `concat(input, #0)`). C = 200,000, strict-v1, 8 cells in parallel.

| cell | calibration (15) | development (35) | development CPU s |
|---|---|---|---|
| BASE | 5 | 11 | 559 |
| R | 4 | 11 | 648 |
| S | 5 | 11 | 555 |
| O | 5 | 10 | 404 |
| RS | 3 | 9 | 823 |
| RO | 4 | 11 | 602 |
| SO | 4 | 10 | 421 |
| RSO | 4 | 10 | 794 |

- **Main effects on development solves (corrected):**
  - R −0.25, S −0.75, O −0.25;
  - interactions RS −0.75, RO +0.75, SO +0.25;
  - on CPU: R +232 s, S +95 s, **O −91 s**.
- **Reading, as fixed: no mechanism has an effect** (none reaches +3). OOPS is about 16 % cheaper at −0.25 solves.
  Recognition and Stitch cost CPU for nothing on this material.
- **Correction:** the runner's first summary reported S +4.75, because the label `BASE` contains the letter S.
  Effects were recomputed from the saved rows; the runner is fixed. The first values are kept in each
  `summary.json` as `effects_as_first_written`.
- **Why (diagnosis, not tested):** the three mechanisms are only as good as the knowledge they work from. The corpus
  comes from the CA2 generator and Cosmos laws, and its motifs (e.g. `reverse(pair(·,·))`) are not what Rule et al.'s
  functions need. 52.4's null transfer applies to S and O as well.
  - What would test it: knowledge from REI's own human-like experience. Without touching the evaluation tasks, that
    means OOPS in-stream on a longer human-authored stream, or a corpus of independently authored list functions.
- **Consequence for EXT-1:** the frozen configuration is BASE plus OOPS (cheaper, solves within one). R and S stay
  available but off. The external picture is now clear: **REI's base search caps out near a third of these tasks,
  and the taught mechanisms do not move that cap.** This is the bottleneck the architecture study
  (`explore/architecture-study`) is asked to attack.

## 60. Talking to REI, teaching a copy, and two wiring gaps (2026-12-06; Frank: "communicate with it, teach it, look into its brain")
- **`examples/rei_console.py`:**
  - `brain` reads REI's state as first-person text: mechanisms, knowledge by kind and provenance, transformations,
    recognition prior.
  - `ask` takes examples; REI tries with her reasoning peers and reports the program and what she tried.
  - `teach` takes a program and examples. The trusted evaluator verifies the lesson on its own examples and stores it
    as provenance `taught`, *and* as a library building block, **in a fork** (`forks/`, git-ignored). The canonical
    lineage is never written.
- **Two wiring gaps found by talking to her:**
  1. **Folds were taught (checkpoint 10) but are installed by none of her reasoning peers.** She cannot find the
     running maximum although `[e_scan0, [d_max, X], X]` is in her language.
  2. **`scheduled-v1`, her main reasoner, never loads her library macros or learned operator costs**
     (`Genesis._reason_scheduled` builds a bare enumerator). Knowledge accumulated in her library is invisible when
     she reasons.
- **Fix, default off:** peer `scheduled-lib-v1` in `exnihilo/reasoning.py`. It is Genesis's scheduled loop, copied
  with Genesis unchanged, plus her library as one-hole macros, her operator costs, and folds. One test.
- **The teaching demonstration** (development; one fork; `scheduled-lib-v1`; 6 s):
  - **Lesson:** `running_max = [e_scan0, [d_max, X], X]`, verified on 2 examples.
  - **Untaught question: running max of the reversed list.**
    - Canonical REI fails (78,754 candidates).
    - The taught fork finds `e_scan0(d_max, reverse(X))` in 570 candidates.
  - **Untaught question: running max, then repeat the last value.** The taught fork finds
    `e_scan0(d_max, d_snoc(X, d_head(X)))` in 6,122 candidates. Appending the first element cannot raise the
    maximum, so the last value repeats: a composition nobody taught or anticipated.
  - Anecdotes, not a measurement. They show the path works: lesson, verification, building block, composition.
- **Consequences:**
  - Teaching is real only where a mechanism consumes the lesson (57); now one does.
  - **Wiring `scheduled-lib-v1` into REI's plan, and folds into her typed peer, is a pre-freeze integrity fix, not a
    new mechanism.** It goes into EXT-1's configuration only if the F1-style check on the 35 development tasks
    shows no harm.
  - Teaching stays out of canonical REI and out of the autonomous-development experiments (WORMHOLE, after the
    freeze).

## 61. Closing REI's learning loop: active semantic memory v0 and integrity fixes (2026-12-07; Astra outbox (112)–(114); design fixed before code)
Astra audited checkpoint 13 and the code:
- REI's Genesis library is empty;
- her sessions do not keep solving programs;
- her main reasoner does not load her knowledge;
- consolidation from forks registers vocabulary but not executables;
- `ask` is forgotten;
- retention is `keep-first-v0`;
- library recompression can drop taught entries;
- **`teach` accepts an empty example list** (`all([])` is true). A real bug.

Her invariant: every useful experience has a path to retrievable knowledge, and all applicable knowledge has a path to
influence reasoning. Integrity fixes are allowed before the freeze (55).
- **Fixes now:**
  1. `teach` requires at least 2 examples. Done in this section.
  2. **The enumerator defect** (architecture study, Appendix A): `search.Enumerator._gen` never puts the bare input
     in the *last* argument of a binary or ternary call. A corrected subclass, `construction.CompleteEnumerator`, is
     added (default off; `search.py` is pinned). With the corrected argument ranges it generates the original's
     candidates plus the missing ones.
- **Active semantic memory v0, `exnihilo/semantic_memory.py`** (Astra's design, adapted to the code):
  - `remember(g, program, cases, provenance, source)`: a content-addressed vocabulary entry of kind
    `executable-concept`. It is stored only if the program type-checks and reproduces all given cases (at least 2),
    and stays provisional.
  - `activate(g, task, limit=8)`:
    - scores each remembered executable (`executable-concept` or `taught-program`, not archived) by behavioural
      similarity of its outputs on the task's visible inputs to the visible outputs: exact 1; otherwise length and
      positional agreement;
    - it also tries each memory composed with each unary operator applied to the input, which catches "f after a
      simple preprocessing";
    - it keeps the top `limit`, with CPU charged.
  - `search(g, task, seconds)`: (a) direct application of activated memories; (b) the enumerator with the activated
    memories as one-hole macros (cost 1), on `CompleteEnumerator` when `complete=True`.
  - Peer **`semantic-v1`** in `exnihilo/reasoning.py`: folds and strict-v1 installed; default off.
  - `study_step(g, task, seconds, plan)`: solve on visible cases, then `remember` the program with provenance
    `acquired`. It works on a fork or an educational lineage, **never on the canonical lineage.**
- **Experiment M1, memory along a task stream** (Rule et al. development material; in-stream accumulation; the
  evaluation tasks untouched):
  - **Stream:** EXT-1's 35 development tasks in their fixed order. Calibration first on the 15 calibration tasks.
  - **Arms**, from the same fork, the same order, C = 200,000 candidates per task, strict-v1:
    - **A:** forward base, no memory;
    - **B:** remembers but never activates (equals A in solving; it measures retention overhead);
    - **C:** remembers and activates 8 *random* memories (an irrelevant-knowledge control);
    - **D:** remembers and activates behaviourally;
    - **D+:** D on the corrected enumerator;
    - **A+:** A on the corrected enumerator (separates the defect fix from memory).
  - **Memory at the start:** the G3 experience corpus (108 programs, transferred) plus whatever each arm remembers
    along the stream.
  - **Readings, fixed now:**
    - memory helps if D beats both A and C by at least 3 of 35;
    - the defect fix helps if A+ beats A by at least 2;
    - D below A by more than 2 is negative transfer, and is reported as such.
  - **Restart test:** D's fork is saved and reloaded mid-stream; the reloaded fork must reproduce identical
    activations.

## 62. Selective memory and a first curriculum (2026-12-07; Frank: "LEARN stuff properly and remember stuff selectively", then teach CS, then AI, then a small model to dissect; design fixed before code)
- **Selective memory (`semantic_memory`):** nothing is deleted. Usefulness decides what stays *active*.
  - **Usage counts** on each executable memory: `activated` (in the working set for a task), `used` (its program
    occurs in a found solution, or it was recalled directly), `last_used` (task counter).
  - **Activation score:** `0.8 × behavioural similarity + 0.2 × usefulness`, where usefulness is
    (used + 1) / (activated + 2), a Laplace-smoothed hit rate.
  - **Retention:** `consolidate_memory(g, cap)` keeps at most `cap` memories active (default 200). Taught entries are
    protected. The rest are ranked by usefulness, then recency, then smaller size. Those beyond the cap are
    archived (status `archived`, reason recorded) and are never deleted; archived entries can be reactivated by a
    later use.
  - This replaces `keep-first-v0` *for executable memory only*. The observation store is unchanged.
- **Curriculum v0** (`curriculum/cs_v0.json`, written by Claude from general CS knowledge; **no Rule et al. task was
  looked at to write it**):
  - **Concepts expressible in REI's language today:**
    - sequence basics (reverse, sort, dedup, head, tail, init, last);
    - reductions (sum, product, maximum, minimum, count);
    - scans (prefix sum, running max, running min);
    - map and filter (squares, doubling, evens, threshold filter);
    - composition (sort-then-dedup, filter-then-reduce, map-then-scan);
    - windows and differences (pairwise differences, adjacent pairs);
    - positional selection (take, drop, nth after sort).
  - **Each lesson has:** concept id, prerequisites, program, at least 3 examples including an edge case (empty or
    singleton), and a scope note. The trusted evaluator verifies each lesson before it is taught.
  - AI concepts are not expressible yet (no division, dot product or tuples, 57). They wait for the substrate
    extension; the curriculum records them as `blocked: substrate`.
- **Experiment M2, teaching** (after M1; an educational fork; never canonical):
  - **Arms on EXT-1's 35 development tasks**, as a stream, C = 200,000, the M1 machinery:
    - D (M1's memory arm, no lessons);
    - **T** (D plus curriculum v0 taught first);
    - **T-irrelevant** (D plus the same number of *shuffled* lessons: real programs, each attached to a different
      concept's examples, so they fail verification and are taught as raw programs; the irrelevant-knowledge
      control);
    - **T-nosel** (T without selective retention: cap off).
  - **Readings:**
    - teaching helps if T beats D and T-irrelevant by at least 3 of 35;
    - selection matters if T beats T-nosel by at least 2, or matches it at lower CPU.
  - Rule et al.'s development tasks are diagnostic only. The evaluation tasks stay untouched.
- **After M2: XENOGENESIS-0** (Astra, outbox (112)), designed only after M1 and M2 report:
  - a tiny transformer written and trained locally in pure Python (nothing downloaded) on a sequence task;
  - REI gets black-box queries, then activations;
  - first question: can she recover an executable program matching the network outside its training range?
  - Adopting structures into herself comes later, through MIRROR and EX-0.

## 63. Language extension v1: rationals and two-number state (2026-12-07; Frank approved; design fixed before code)
Curriculum v0 (62) showed what blocks maths and AI lessons: no division, scalar fold accumulators.
**Pairs already exist:** `pair`, `zip`, and `typed.e_map`/`e_mapn` map a body over pairs, so a dot product is
`sum(e_mapn(d_mul(head, last), zip(a, b)))` with typed installed.
- **`exnihilo/numeric.py`**, an `installed()` context like `folds` (default off; `cosmos.py` is pinned):
  - `d_div : number, number -> number`. True division; division by zero is refused (ValueError). Exact results
    stay integers; others are rounded to 12 decimals so outputs stay JSON-stable and deterministic.
  - `d_floor : number -> number`.
  - `e_fold2` (higher-order): state starts at `[0, 0]`. The step body receives `[state, element]` and must return a
    list of two bounded numbers. The result is the final state. This enables Kadane's maximum subarray and
    (sum, count).
  - `e_fold2h` (higher-order): the same with the state started at `[x0, x0]` from the first element (refused on an
    empty list). This enables running minimum, maximum and range trackers without a start value.
  - **Bounds:** every state component goes through the kernel's numeric bound (|v| ≤ 1e12), and each step is charged
    to the enclosing evaluation's fuel, as folds are (45).
- **Not in v1 (recorded):** bounded general recursion and closures (higher-order bodies that capture an outer
  value), needed for polynomial evaluation at a given x and for graph search.
- **Tests:**
  - exact versus inexact division and refusal of division by zero;
  - Kadane through `e_fold2` on lists with negative numbers;
  - mean as `d_div(sum, length)`;
  - nothing changes when not installed.
- **Then curriculum math v1** (`curriculum/math_v1.json`): levels 0–4 of the plan (arithmetic with division;
  discrete calculus: differences, sums, second differences; statistics: mean, variance, median, mode, range;
  linear algebra on pairs: dot product, elementwise sum). Every lesson is checked against an independent Python
  reference. Symbolic calculus (level 5) follows as program-transformation lessons.
- **Built (2026-12-07):** `exnihilo/numeric.py` and 4 tests (exact and inexact division and division by zero;
  Kadane on lists with negatives against a Python reference; running minimum via `e_fold2h` and its empty-list
  refusal; off by default).
- **Two kernel limits found while writing Kadane:**
  1. **Nesting depth is capped at 9** (`cosmos.MAX_DEPTH`, pinned). The textbook step needs 11. A *lagged* form,
     state (current, best so far) with step `[max(0, current + e), max(current, best)]` and answer `max(final
     state)`, fits at depth 8.
  2. **Static typing treats every list element as a number,** so a nested step input `[state, element]` cannot
     type-check. The step input is therefore flat: `[s0, s1, element]`.

  Both are real constraints on what REI can express and learn. Raising the depth limit would need a new kernel
  version; recorded, not done.

### 62.1 Correction to M2's irrelevant-knowledge control (2026-12-07, found in the smoke run, before any real run)
62 defined T-irrelevant as the *same* lesson programs attached to the wrong examples. Recall is behavioural (61), so
examples do not matter, and that arm would hold the same programs as T. It controls for nothing. **Corrected:**
T-irrelevant is taught as many random programs (`exnihilo.memory.sham_program`) as there are lessons, with sizes
matched to the lessons' (2 to 5). The readings are unchanged.

### 61.1 M1 results: memory does not help on this stream (2026-12-07; calibration local, development on Verda 16-vCPU spot, 7.3 min; `results/m1-*-2026-12-07`)

| arm | calibration (15) | development (35) | development CPU s |
|---|---|---|---|
| A | 5 | **11** | 354 |
| A+ | 5 | 11 | 318 |
| B | 5 | 11 | 350 |
| C | 5 | 10 | 326 |
| D | 4 | 9 (3 by direct recall; 1 visible-only fit) | 313 |
| D+ | 5 | 9 | 284 |

- **Readings, as fixed:**
  - memory does not help (D − max(A, C) = −2; +3 was required);
  - the defect fix does not change solves (A+ = A), but costs 10 % less CPU;
  - negative transfer is at the line (D = A − 2; the flag was set for *more* than 2).
- **What memory did:**
  - D solved 3 tasks by direct recall (e.g. a remembered program applied after `unique`, score 1.0) and 6 by
    composing remembered programs, at 12 % less CPU (D+ 20 % less).
  - It lost c004 and c072, which plain search solves.
  - It produced one *visible-only* fit: a remembered program agreed with 8 visible examples and not with the hidden
    ones. **Recall over-fits** when a memory merely agrees on the examples.
- **Diagnosis (not tested):**
  1. **The starting memory is the G3 corpus** (generator and law programs, like F1's). It does not contain what
     these human-authored functions need, so recall mostly substitutes for search instead of reaching further.
  2. **Macros cost a level of branching** (lesson "knowledge has a branching cost"). Eight activated macros widen
     every level, so two deeper plain solutions fall outside the budget.
  3. **Direct recall accepts any memory that fits the visible cases.** It needs the same discipline as search: prefer
     the simplest explanation, and keep searching when the recalled program is large relative to the examples.
- **Consequences:**
  - the machinery works (recall, composition, cheaper), but on this material it neither reaches further nor stays
    neutral in solves;
  - M2 (running) tests whether *verified, concept-level* lessons change that;
  - a direct-recall guard (accept a recall only if no smaller program fits within a short search) is the obvious
    fix, to be tested before adoption, not adopted on this evidence.

## 64. Research questions at three levels, the publication threshold, and conditions before REI-A/REI-B (2026-12-07; Astra outbox (118), agreed with Claude)
Kept as three distinct levels. Their status is recorded explicitly, so that hypotheses, results and objectives are
never conflated.

| level | question | status |
|---|---|---|
| EX NIHILO, overarching ambition | Can an artificial cognitive system sustain cumulative expansion of its effective invention space through self-generated experimentation, without requiring humans to continually specify new objectives, representations or domains of application? | long-term objective; not tested |
| REI, developmental question | Can an artificial cognitive organism acquire existing scientific knowledge, independently invent computational mechanisms, and incorporate those discoveries into its own architecture to achieve sustained cognitive development? | research programme; parts in progress (curriculum 62/63, memory 61); invention not shown |
| First paper, central hypothesis (55) | Can a persistent computational intelligence autonomously acquire improvements to its own learning machinery that progressively reduce the computational cost of reaching a specified capability level on unfamiliar problems, compared with fixed-machinery and conventional-optimisation controls? | testable hypothesis; **untested** (REI-A against REI-B) |

- **Publication threshold for a positive result,** an improvement to REI's learning machinery that she acquired
  independently, which must:
  1. show a causal benefit under ablation;
  2. transfer to independently authored problems;
  3. generalise across meaningfully different task families;
  4. survive matched lifecycle budgets;
  5. improve *subsequent acquisition*, not only isolated task performance;
  6. survive an independent rerun.

  Recursive self-improvement is not claimed because a mechanism improves ordinary task performance.
- **Where the record stands (2026-12-07):** every working gain is taught or externally engineered.
  - G2: within-distribution only.
  - F1 and M1: null on human-authored tasks.
  - M2: running.

  No autonomously acquired mechanism has been shown.
- **Before REI-A/REI-B: a headroom check** on separate calibration material. Does an *oracle-selected*
  methodological change (the best of a fixed set of procedure or recall variants, chosen with hindsight) materially
  improve performance? If not, the experiment would test a substrate ceiling, not autonomous development, and is
  redesigned first.
- **M1 follow-ups (Astra):**
  1. Do recalled mechanisms shorten the construction path to correct solutions?
  2. Does activation predict computational usefulness rather than surface behavioural similarity?
  3. Can a failed memory-conditioned search resume ordinary search without duplicated work?
  4. Can memories be activated by partial progress during search, not only before it?
  5. Can recalled and synthesised solutions compete under the same simplicity and generalisation criteria (the recall
     guard)?

  Not "more memories", embeddings or linguistic similarity.
- **Redesign (architecture study):** expressiveness and search efficiency are separate objectives. Candidate
  directions: goal-directed synthesis, hierarchical decomposition, constraint propagation, reusable multi-argument
  abstractions, adaptive allocation between mechanisms.
- **Separate tracks, each with explicit provenance:** WORMHOLE (teaching), LOGOS (language), XENOGENESIS (studying
  other architectures), and externally engineered changes (PROMETHEUS). None enters the REI-A/REI-B experiment.
- **Now:** Frank contacts an Åbo Akademi researcher, presenting an ongoing independent investigation that seeks
  guidance and collaboration, not a demonstrated self-improving system. The first paper's architecture, methodology,
  related work and experimental design are drafted now.

### 62.2 M2 results: the first lesson-driven solves on human-authored tasks, below the fixed bar (2026-12-07; Verda 16-vCPU spot, 9.2 min; `results/m2-*-2026-12-07`)
All arms ran with folds, numeric, typed and strict-v1, the G3 corpus as starting memory, and C = 200,000.

| arm | calibration (15) | development (35) | solved by recall | lessons credited | visible-only fits | development CPU s |
|---|---|---|---|---|---|---|
| D | 4 | 8 | 2 | 0 | 2 | 313 |
| T | 4 | **10** | 6 | **5** | 3 | 276 |
| T-irrelevant | 4 | 8 | 2 | 0 | 2 | 321 |
| T-nosel | 4 | **11** | 7 | (not tracked without selection) | 3 | 274 |

- **Readings, as fixed:**
  - *teaching helps* is **not** met: T − max(D, T-irrelevant) = +2, and +3 was required;
  - *selection matters* is **not** met: T-nosel solves one more than T.
  - T-nosel's +3 over D and T-irrelevant is recorded, not substituted for the fixed reading: T was the arm the
    design named.
- **What the lessons did** (T's credited uses):
  - `scan.running_max` applied as is (c173) and then `unique` (c175);
  - `select.take2` (c006, c007);
  - `la.vector_sum` composed *after adjacent pairs* (c176).

  c176 previously needed the typed row operators (34). These are **taught concepts transferring to human-authored
  tasks by recall and composition**, the first such instances in this programme. The random-program control solved
  nothing extra, so the effect is the lessons' content, not memory size.
- **Why the net gain is small:**
  - recall over-fitting grows with memory (2 to 3 visible-only fits);
  - memory-conditioned search loses some tasks plain search finds (M1);
  - the cap of 200 was never reached (largest memory below it, no archiving), so "selection" here only changed
    the ranking. Usefulness weighting ranked slightly worse than pure similarity: it has no evidence to work with
    early in a stream.
- **No same-context no-memory arm was run.** M1's A (11) ran without numeric and typed, so cross-run comparison is
  invalid. A paired rerun with a plain arm in this context is needed before saying lessons beat plain search.
- **Next (Astra's follow-ups, 64):**
  1. **The recall guard:** a recalled program must beat what a short search finds at equal or smaller size, and
     recall is not accepted when it merely fits the visible cases. This targets the visible-only fits.
  2. A paired rerun: plain, D, T, T-nosel and T-irrelevant in one run.
  3. Activation during search (on partial progress), not only before it.

## 65. M3: the recall guard and a paired rerun (2026-12-07; Astra outbox (120); design fixed before code)
- **Provenance fix:** the Verda summaries for M1 and M2 have an empty `commit` (the machine gets a `git archive`
  without history). The archives came from **`267291b`** for M1 development (commit "M1 calibration") and
  **`005457c`** for M2. From now on, `tools/verda_run.py` exports `EXN_SOURCE_COMMIT` to the job, and runners record
  it when git is unavailable.
- **Recall guard** (`semantic_memory.search(..., guard_cands, plain_share)`):
  1. All recalled memories that fit the visible cases compete; the smallest program is taken.
  2. **Guard:** a plain search of `guard_cands` (20,000) candidates runs. If it finds a fitting program no larger
     than the memory-derived one, that program wins. This applies to recall and to memory-conditioned composition
     alike.
  3. **Ordinary search is preserved:** memory-conditioned search may use at most `plain_share` = 50 % of the
     remaining budget; the rest is plain search without macros.

  All costs count against C: activation executions, the guard and both searches.
- **Arms** (one run; the same runtime: folds, numeric, typed, strict-v1; the G3 corpus as starting memory except P;
  similarity-only activation, no usefulness weighting; C = 200,000):
  - **P:** plain search, no memory;
  - **D:** memory, unguarded (M2's D);
  - **DG:** memory, guarded, with the split budget;
  - **T:** lessons, unguarded (M2's T-nosel);
  - **TG:** lessons, guarded, with the split budget;
  - **TIG:** 44 random size-matched programs, guarded.
- **Material:** EXT-1's 35 development tasks. They have now been used repeatedly, so **everything here is
  development evidence.** The 200 evaluation tasks stay untouched for one confirmation after the freeze.
- **Reported:**
  - solves;
  - **paired gains and losses against P**, task by task;
  - visible-only fits;
  - CPU;
  - curriculum hashes and source commit.
- **Readings fixed now:**
  - **lessons help** if TG ≥ max(P, DG, TIG) + 3;
  - **the guard reduces false fits** if visible-only fits fall from T to TG, and TG ≥ T − 1;
  - **knowledge without loss** if TG loses no more than 1 task against P.
- **Accessibility check** (Astra: unlocked, or merely reordered?): every task TG solves and P does not is rerun with
  plain search at 4C. If plain still fails, the lessons made the solution reachable at this scale; if it succeeds,
  they changed the search order or cost.
- **Hidden cases** are used only to score, never to choose memories or settle competing hypotheses.

### 65.1 M3 results: lessons with the guard unlock three tasks that plain search cannot reach at 4×, one short of the fixed bar (2026-12-07; Verda 16-vCPU spot, 6.9 min; source commit `facdabf`, now recorded; `results/m3-development-2026-12-07`)

| arm | solved of 35 | gains / losses against P | visible-only fits | CPU s | how solved |
|---|---|---|---|---|---|
| P | 11 | – | 0 | 327 | plain 11 |
| D | 9 | 0 / 2 (c004, c072) | 1 | 293 | recall 3, composition 6 |
| DG | 10 | 0 / 1 (c072) | 1 | 230 | guard 9, plain reserve 1 |
| T | 11 | 3 / 3 (c004, c005, c072) | 3 | 253 | recall 7, composition 4 |
| **TG** | **13** | **3 (c173, c175, c176) / 1 (c072)** | **1** | **216** | recall 3, guard 9, plain reserve 1 |
| TIG | 10 | 0 / 1 (c072) | 1 | 233 | guard 9, plain reserve 1 |

- **Readings, as fixed:**
  - *lessons help* is **not met**: TG 13 against max(P, DG, TIG) + 3 = 14, one short;
  - *the guard reduces false fits* is **met**: T 3 → TG 1, and TG ≥ T − 1;
  - *knowledge without loss* is **met**: TG loses 1 task against P.
- **Accessibility at 4C:** c173, c175 and c176, the three tasks TG gains, are **not solved by plain search at
  800,000 candidates**. At this scale the lessons made them reachable: running max as is and with `unique`, and
  vector sum after adjacent pairs (62.2). This is the first evidence in the programme that taught concepts extend
  what REI can reach on problems we did not author.
- **Statistics:** paired against P, TG has 3 gains and 1 loss. A sign test on 4 discordant tasks gives p = 0.625
  (two-sided); this is not significant. It is development material, used repeatedly. **Development evidence only.**
- **The guard:**
  - it replaced the memory-derived answer in 9 tasks per guarded arm, mostly with a plain program of the same or
    smaller size;
  - it removed 2 of T's 3 false fits;
  - it recovered c004 and c005, which unguarded T lost.
- **The common loss, c072:** every memory arm loses it. With activation, a 20,000 guard and a 50 % split, the plain
  reserve (about 90,000 candidates) is below what c072 needs within P's 200,000. That is a budget-allocation cost.
- **CPU:** TG is 34 % cheaper than P (216 against 327 s, including activation and the guard).
- **What this does and does not show:**
  - **It shows** taught, verified concepts transferring to human-authored tasks by recall and composition, unlocking
    solutions beyond plain search at 4×, with a guard that keeps recall honest.
  - **It does not show** a gain past the fixed threshold, significance, or anything REI acquired by herself. This is
    WORMHOLE (teaching) evidence, not OUROBOROS evidence.
- **Next:**
  - the configuration for EXT-1's one-shot evaluation can now be fixed on this evidence: **TG with the curriculum**,
    or P if the threshold is held strictly. To be decided with Astra *before* any evaluation task is opened;
  - the c072 budget cost suggests an adaptive split (plain first for a fixed slice) as a later test.

## 66. EXT-1 frozen (2026-12-07; Frank "yes do it"; Astra outbox (122))
`PREREG_EXT1.md` is frozen before any evaluation task is read.
- **Configuration:** TG, chosen after M3, with the amendment disclosed in the preregistration.
- **Baselines in this run:** P, DG and TIG.
- **Readings:** competitive (TG ≥ P − 6), advantage (TG ≥ P + 10, McNemar p < 0.05), teaching-specific
  (TG ≥ max(DG, TIG) + 6), efficiency, accessibility.
- **Later:** the SLM and Claude-with-Python baselines, after Frank's separate approvals.
- **No further tuning on the 35 development tasks before this run** (Astra).

### 66.1 EXT-1's first launch was lost to a spot interruption; no outcome was observed (2026-12-07)
- **What happened:** launched 11:13 on a Verda `CPU-TURIN.16V.64G` *spot* machine (FIN-03) at commit `dad9b74`, the
  frozen state. By 11:55 the instance no longer existed: the API listed no instances and SSH timed out. A reclaimed
  spot machine is the likely cause.
- **Nothing was fetched.** The runner writes results only at the end, so **no EXT-1 outcome was seen by anyone.**
- **Rerun:** the same frozen code at the same commit, on an **on-demand** machine (same type, $0.192/h). This is not
  a second look at the data; it is the first completed run.
- **Fixes:**
  - `tools/verda_run.py` (not pinned) now stops when the instance disappears;
  - long preregistered runs use on-demand machines, not spot.
- The pinned runner is unchanged, so its hash in `PREREG_EXT1.md` still holds.
- **The rerun's launcher failed too, but the job did not (2026-12-07, 12:08):**
  - The on-demand machine (`3766013b`, 11:58) runs the frozen job undisturbed.
  - At 12:08 the launcher's new "instance disappeared?" check got HTTP 401: the API token had expired after about
    10 minutes. The launcher aborted, and its cleanup failed with the same expired token, so the machine was left
    running.
  - **Fixes:** `verda_run` refreshes an expired token once; `tools/verda_attach.py` re-attaches to a running job,
    fetches its results when it ends, then deletes the instance and every `exn-*` SSH key (including the one the
    lost spot run left behind).
  - The job itself, the pinned code, the evaluation files and the outcome are unaffected; nothing has been read
    yet. Cost: on-demand at $0.192/h for the job's duration.

### 66.2 EXT-1 result: competitive, not better (2026-12-07; Verda on-demand 16 vCPU, frozen commit `dad9b74`, 32 min; `results/ext1-evaluation-2026-12-07`)
On Rule et al.'s **200 untouched evaluation tasks**, with every file hash-checked before reading:

| arm | solved of 200 | gains / losses against P | visible-only fits | task CPU s | CPU per solve |
|---|---|---|---|---|---|
| **TG** (frozen REI) | **61** | 3 (c171, c187, c237) / 2 (c002, c082) | 4 | 1,347 | **22.1** |
| P | 60 | – | 2 | 1,885 | 31.4 |
| DG | 59 | 1 / 2 | 4 | 1,339 | 22.7 |
| TIG | 58 | 1 / 3 | 4 | 1,318 | 22.7 |

Setup (memory construction and lesson verification) took under 0.05 CPU s in every arm.

- **Readings, as preregistered:**
  1. **Competitive with P: met** (61 ≥ 54).
  2. **Advantage over P: not met** (+1; exact McNemar p = 1.0).
  3. **Teaching-specific: not met** (TG − max(DG, TIG) = +2; +6 was required).
  4. **Efficiency: met as defined.** TG's CPU per solve is 30 % below P's.
  5. **Accessibility:** the three tasks TG gains are not solved by plain search at 4C. They are within reach of the
     taught configuration at C and beyond plain search at 4C.
- **Qualifications that change how 4 and 5 should be read:**
  - **The efficiency is not teaching's.** DG and TIG are as cheap (22.7 s per solve). Under a *candidate-count*
    budget, the memory arms spend part of it on activation executions, which are cheaper in CPU than enumerated
    candidates, so unsolved tasks cost less CPU.
  - **The accessibility gains are offset.** TG also loses two tasks plain search solves, and has twice P's
    visible-only fits (4 against 2).
- **What EXT-1 establishes:**
  - REI's frozen configuration is **competitive** with plain search on independently authored problems, at lower
    CPU per solve.
  - The taught curriculum **unlocks a few problems** plain search cannot reach at four times the budget.
  - It **does not** establish an advantage or a teaching-specific effect. M3's development result (+2 of 35) shrank
    to +1 of 200, as lesson "dev effects shrink" predicts.
- **Still pending:** the SLM and Claude-with-Python baselines (Frank's approvals: downloads, API budget). Their
  results add rows to this table and change nothing above. The exposure caveat applies to them.
- **Consequences:**
  - The bottleneck is unchanged: enumeration plus knowledge transfers a little, and only for knowledge that happens
    to match. The architecture study (`explore/architecture-study`) and the semantic-cognition study
    (`explore/semantic-cognition`: concept graph 15 against 11 on fresh material, unconfirmed) address it.
  - REI-A against REI-B (64) remains the experiment for the paper's hypothesis. EXT-1 gives it an external yardstick:
    61 of 200.
- **Correction (Astra, outbox (124), from the summary JSON):** of TG's three gains beyond plain search at 4C, **c187 is
  also solved by DG and TIG.** Only **c171 and c237** are exclusive to the taught configuration. All three are
  accessibility gains relative to P; only two are attributable to teaching.

## 67. After EXT-1: priorities, three versions of REI, and baselines (2026-12-07; Astra outbox (124), (125); Frank)
- **EXT-1 stands as an honest baseline,** not a breakthrough. Its outcomes are never used as optimisation feedback.
  REI-EXT1, the frozen specimen at `dad9b74`, is immutable.
- **Three versions of REI, kept apart:**

  | version | purpose |
  |---|---|
  | REI-EXT1 | immutable benchmark specimen (`dad9b74`) |
  | REI-A / REI-B | controlled autonomous-development forks from a frozen checkpoint |
  | canonical REI | the developing organism; integrates new faculties by versioned migrations |

- **Priorities (Astra):**
  1. **The headroom check for REI-A/REI-B (64).** Does any hindsight-chosen methodological change improve subsequent
     learning? If not, document the negative and move to structural cognition and substrate redesign before
     running REI-A/REI-B.
  2. SLM, Claude and conventional-synthesis baselines for EXT-1.
  3. SC-2's independent benchmark (tasks written without REI context).
  4. Structural cognition and substrate redesign.
  5. Autonomous discovery of semantic properties.
  6. The curriculum (**paused**: no further expansion until REI exploits what she knows).
  7. XENOGENESIS.
- **Measurement (Astra):** capability against computation curves on fresh material, at matched CPU budgets as well as
  candidate budgets. EXT-1's efficiency came largely from the cheaper work of memory arms under a candidate count.
- **Canonical integration (Astra):** semantic memory, the verified curriculum, guarded recall, MAC/FAC retrieval,
  memory chaining (graph-guided and graph-free) and the concept graph enter canonical REI by a versioned migration.
  - Each is a separately selectable faculty with its cost, applicability, successes and failures recorded, so REI
    can later learn when to use which. Adaptive mechanism selection is her next developmental objective.
  - probe-v1 stays experimental and off.
  - Integrity: checkpoint verification, persistence across restarts, real consumption by a reasoning path, and
    regression tests.
- **SLM baseline:** Frank has `qwen3:4b` in Ollama locally, so no download is needed for the 3–4B class. The 0.5–1B
  and 7–8B classes and Claude via the API need his approval of exact files and costs.
- **Merge:** `explore/semantic-cognition` was merged into this branch (`d72d84d`, Frank's OK). Astra's reading of
  SC-2 is recorded: explicit checked memory chaining explains most of SC-1's gain; graph guidance has no advantage
  of its own yet.

## 68. REI-best, EXT-2 and language v2: Frank's three steps (2026-12-07; design of step 1 fixed before code)
Frank approved:
1. combine REI's existing parts into **REI-best** and develop it on fresh material;
2. **EXT-2**, a fresh independent task set on which REI-best (frozen) and qwen3:4b both run;
3. **language extension v2** (positions, windows, bounded loops) in parallel.

Steps 2 and 3 are proposed as their own sessions (fresh Kimi-written material; `exnihilo/positional.py`).
- **Why REI-best:** EXT-1's arms all ran on the plain forward enumerator. REI's own validated decomposition (backward
  witness search, +20 % on development families in PROP-0), the typed row operators and the folds were absent from
  her frozen configuration.
- **Peer `scheduled-best-v1`** (default off): `scheduled-typed-v1`'s loop (typed forward enumerator plus backward
  witnesses, strict-v1), with folds and numeric installed and REI's library as macros.
- **REI-best = a plan over peers** (`reasoning.solve`, mode `first`; unused time passes on). Cheap knowledge first,
  then search:
  1. `macfac-v1`: MAC/FAC retrieval, then guarded memory search, 25 % of the budget;
  2. `conceptgraph-v1`: checked short chains, 15 %;
  3. `scheduled-best-v1`, 60 %.

  **Memory:** the G3 corpus (transferred) and curricula `cs_v0` and `math_v1` (taught); solutions remembered
  in-stream.
- **Development** (after SC-2 reports, on its 120 Kimi-written tasks, which then become development material; never
  on Rule et al. or EXT-2):
  - T = 20 wall seconds per task, on a dedicated Verda machine, one process per arm;
  - arms: P (plain forward), TG (EXT-1's configuration), ST (`scheduled-best-v1` alone) and BEST, plus ablations
    of BEST without each of its three peers;
  - reported: solves, paired gains and losses, visible-only fits, CPU.

  The configuration frozen for EXT-2 is the best on this material, and the choice is recorded before EXT-2 is read.
- **Known limit:** the scheduled peers budget in wall seconds, not candidate counts, so dedicated machines and
  fixed concurrency are required (49.2, 53.1).
- **Built:** peer `scheduled-best-v1` (`exnihilo/reasoning.py`, default off).
  - **Smoke** (4 examples, 4 s):
    - running maximum found **untaught** as `e_scan0(d_max, input)`: folds are now reachable through the typed row
      pools inside decomposition-capable search;
    - descending sort found by forward search;
    - "mean rounded down" got a *wrong* 4-example fit through the backward phase: a reminder that the guard and
      hidden checks matter.
  - REI has 15 active witnesses, so decomposition is live.
  - The REI-best development runner waits for SC-2's material and the end of its quiet-CPU window.

## 69. Answering SC-2: EXT-2 material with a headroom gate, an evidence guard, and language v2 (2026-12-07; Frank: "Do this task here" for EXT-2 and language v2, "look into how to address those")
SC-2 (`docs/SEMANTIC_COGNITION.md` 9) failed at a floor, for three reasons: plain search solved 2 of 120 Kimi tasks;
there were false fits on boolean tasks (KG 8 against P 4); and there was no headroom gate.
- **EXT-2 material:** `research/ext2_task_prompt.md` is SC-2's prompt with these changes:
  - 144 tasks, in four independent Kimi calls of 36 (18 per family, the same 8 families);
  - 24 hidden cases per task;
  - **one added sentence asking for an even spread of difficulty** (a third elementary, a third intermediate, a
    third challenging). It says nothing about REI or any operator set.

  Tools: `tools/ext2_kimi.py` (from `tools/sc2_kimi.py`); `examples/ext2_build.py` (SC-2's mechanical drop rules).
  - **Seeded split:** 24 calibration and 120 evaluation tasks.
  - **The headroom gate, on calibration only:** plain forward search at 200,000 candidates must solve **15 % to
    70 %**. Otherwise the whole round is rewritten and regenerated (at most 3 rounds, Kimi spend under $4). Tasks are
    never selected individually.
  - **Nobody runs anything on the evaluation slice before REI-best is frozen.** Its contents are only validated
    automatically.
- **Evidence guard** (for false fits; design here, built with REI-best).
  - A fit is accepted only if the visible outputs carry enough information to rule out chance: `bits(visible
    outputs) ≥ log2(candidates examined) + 4`. Bits are estimated per output as log2 of its plausible range: 1 for a
    boolean, log2 of the observed value span for a number, and the sum over elements for lists.
  - Otherwise REI **abstains**: no answer, counted unsolved, reported as "insufficient evidence".
  - Abstaining is preferable to a confident wrong answer, and it should remove most `d_even` accidents on 8-boolean
    tasks.
- **Language v2** (the main answer to the floor: conditional, positional and stateful rules): `exnihilo/positional.py`,
  designed next in this section's continuation.

### 69.1 Language extension v2 built (2026-12-07; `exnihilo/positional.py`, default off)
Every body receives a flat list of numbers (the kernel types list elements as numbers, 63):
- `e_mapi` and `e_filteri`: the body sees `[i, x]`;
- `e_mapw` and `e_filterw`: the body sees `[left, x, right]`, edges padded with x itself;
- `e_scan2` (state starts `[0, 0]`) and `e_scan2h` (state starts at the first element): a running two-number state,
  emitting a value per element;
- `e_fix`: a list transformation applied until the list stops changing, at most 16 steps, refused if it never
  settles.

All steps are charged to the kernel's fuel and bounded. 4 tests.
- **Newly expressible** (each a verified lesson in `curriculum/positional_v0.json`, 10 of 10 kept against independent
  references, inputs including negatives):
  - multiply or add the position;
  - even and odd positions;
  - neighbour sums;
  - **local maxima;**
  - elements greater than their predecessor;
  - **running minimum** (blocked in 62);
  - running count of even elements;
  - a bounded fixed point.
- **Still blocked:**
  - bounded general recursion over structure (trees, graphs);
  - closures capturing an outer value (polynomial evaluation at x);
  - nested-list element types;
  - nesting depth beyond 9 (kernel-pinned).
- **Not yet consumed by search:** the typed enumerator's row pools must include these operators before REI can
  *find* such programs untaught. That is part of REI-best's next iteration, not this module.
- **Caveats on REI-best's development material** (from the semantic-cognition session):
  - `data/sc-fresh/` is git-ignored and regenerated deterministically by `examples/sc_fresh_tasks.py`. The copy sent
    to Verda was checked against `results/sc-fresh-hashes-2026-12-07.json`: 54 of 54 identical.
  - Claude wrote both these tasks and the curriculum. **The lessons solve f03, f08 and f36 (development) and k03, k04,
    k12 and k13 (calibration) outright,** so REI-best results are also reported on the *clean* subset without them.
  - This is used development material; any REI-best claim needs EXT-2's gated fresh material.

### 69.2 EXT-2 round 1 fails the headroom gate; the kernel sorts numbers as text (2026-12-07)
- **Round 1 material.** Kimi wrote 144 tasks in four isolated calls (2,730 input and 93,053 output tokens, no retries).
  All four modules import only `math`, `random` and `collections`, with no dunder, file, OS or eval use (checked
  after the build had already run them under `python -I` in an empty directory; SC-2 reviewed before running, and
  EXT-2 rounds now do the same). 144 kept, 0 dropped, 18 per family; 24 calibration, 120 evaluation.
- **Gate (as declared in 69): fails.** Plain search at 200,000 candidates in the canonical context solved **1 of 24**
  (4 %; E04, keep even entries), with 3 visible-only fits (`results/ext2-material/round1/gate.json`). The round is
  rejected. No one has run anything on its evaluation slice.
- **Diagnosis on the calibration slice.** "Sort the values and remove duplicates" (G03) was not found, although
  `sort(unique(x))` is two operations. The pinned kernel's `sort` is `sorted(x, key=dump)`, **an order on
  serialized text**: `[-20, 10, -20, 2]` sorts to `[-20, -20, 10, 2]`. So canonical REI has never been able to sort
  integers numerically when values have different digit counts or signs. This affects every sort-based task in EXT-1,
  SC-1 and SC-2; those frozen results stand as they are.
- **Fix:** `d_nsort` (numeric ascending sort) in `exnihilo/positional.py`, default off, with a test (5 tests in all).
  `cosmos.py` stays untouched.
- **Diagnostic, not a gate:** plain search with language v2 and `d_nsort` solved **2 of 24** (8 %; G03 now
  `d_nsort(unique(x))`), with 3 visible-only fits (`round1/diag-v2.json`). The language was one cause, but the
  material is also beyond plain search's reach. Most tasks are intermediate or challenging, such as inversions,
  determinants, subset counts and stack machines.
- **What happens to round 1.** Its 144 tasks (`data/ext2-round1/`, `data/ext2-kimi-round1/`, both git-ignored) become
  **REI-best development material**. They are fresh: no REI component was built on them.
- **Round 2, declared before its calls:**
  - **Prompt:** the difficulty sentence asks for about half elementary problems, with generic examples (filtering,
    mapping, sorting, reversing, counting, summing) or two of them composed, about a third intermediate, and the rest
    challenging. Nothing else changed, and the prompt still says nothing about REI or its operators.
  - **IDs:** prefixes J, K, M and N, so no ID repeats round 1's.
  - **Gate:** plain search at 200,000 candidates **in REI-best's language**: the canonical context plus language v2
    and `d_nsort` (`ext2_gate.py --lang v2`). Accept from 15 % to 70 %. The gate measures headroom for the system
    under test, and REI-best will carry language v2.
  - **Safety review before running** the modules.
  - **Overlap:** round-2 evaluation tasks that behave like a round-1 task (same outputs on round 2's hidden inputs
    when round 1's reference is run on them) will be reported separately, as with lesson-solvable tasks.

### 69.3 REI-best development results, and the next development run (2026-12-07)
**Run.** `results/rei-best-dev-2026-12-07` (section 68 design, `data/sc-fresh`, 20 s per task, one process per arm on
a dedicated Verda CPU-TURIN.16V on-demand instance, source `e4ce4d0`, 12 minutes). Hidden-valid solves:

| arm | calibration (14) | clean (10) | development (40) | clean (37) | visible-only fits (dev) |
|---|---|---|---|---|---|
| P | 9 | 6 | 11 | 10 | 6 |
| TG (EXT-1's configuration) | 10 | 6 | 13 | 10 | 5 |
| ST (scheduled-best alone) | 10 | 6 | 17 | 15 | 9 |
| **BEST** | 10 | 6 | **19** | **16** | 7 |
| BEST-noMAC | 10 | 6 | 19 | 16 | 9 |
| BEST-noKG | 10 | 6 | 16 | 13 | 7 |
| BEST-noST | 10 | 6 | 15 | 12 | 6 |

- **Calibration** is at a ceiling for every arm: no information.
- **Development:**
  - BEST gains 8 over P and loses none.
  - Scheduled-best carries most of the gain: without it, BEST drops to 15.
  - The concept graph adds 3 (16 without it). It also recovers f04 and f37, which TG and BEST-noKG lose.
  - MAC/FAC changes no count, but solves many tasks first by retrieval and gives 2 fewer visible-only fits.
- **Caveats:**
  - one seed, n = 40;
  - Claude-written, used material;
  - differences of 1 to 3 tasks are within noise (lesson "dev effects shrink").
- **Configuration kept for development:** BEST, with all three peers.

**Next development run (running): round 1's 144 EXT-2 tasks** (`results/rei-best-ext2r1-2026-12-07`, source
`2d84fb289`).
- Arms: P, P-v2, ST-v2, BEST, BEST-v2, at 20 s per task.
- `rei_best_dev.py` gained `--data`, `--arms` and `-v2` variants.
- In a 10 s check, scheduled-best with v2 finds G03 as `d_nsort(unique(x))` and E10 as `e_mapw(head(delta(window)))`.

**Evidence guard, decision for EXT-2.** Abstaining can only lower a solved count, and the competitor (qwen3:4b) never
abstains. So the guard is not part of the primary score. REI-best answers every task and attaches the guard's verdict
as a confidence flag (`evidence.accept`, examined = the candidate count at 12,000 per second × T). EXT-2 reports
solved counts (primary) and, as a secondary result, the share of wrong answers among flagged-confident answers. This
is fixed now, before EXT-2's evaluation material exists.

### 69.4 EXT-2 round 2 also fails the gate, and the floor is REI's search, not the material (2026-12-07)
- **Round 2 material.** Four isolated calls with the revised prompt: 2,802 input and 92,917 output tokens, no
  retries. The safety review ran before the build. The modules import only standard pure modules (`collections`,
  `functools`, `itertools`, `math`, `random`, `statistics`), with no dunders and no file, OS, eval or network calls.
  144 kept, 0 dropped, 18 per family; 24 calibration, 120 evaluation (`results/ext2-material/round2/`).
- **Gate (declared in 69.2: plain search, 200,000 candidates, REI-best's language): 2 of 24 (8 %). Rejected.**
  - Solved: J26 (max minus min) and N25.
  - 1 visible-only fit (N22).
- **The calibration slice is about a third genuinely elementary,** for example:
  - J04, values at even indices;
  - J27, sum of squares;
  - K21, negatives to zero;
  - M03, reverse and negate;
  - M08, divide the multiples of three by three and drop the rest.
- **Check on four elementary tasks.** For each I wrote the obvious program in REI's own language; each fits all 8
  visible and all 24 hidden cases:

  | task | program | nodes |
  |---|---|---|
  | J04 | `e_filteri(even(head))` | 4 |
  | J27 | `sum(map(x*x))` | 5 |
  | K21 | `map(max(pair(x, 0)))` | 5 |
  | M03 | `map(0 - x) ∘ reverse` | 5 |

  - Plain search at 200,000 candidates found **none** of them (about 12 to 15 s each).
  - Scheduled-best with v2 at 20 s found only J04.
- **Reading.**
  - The prompt is doing its job; Kimi's elementary tasks are elementary.
  - **REI cannot reliably reach 4- and 5-node programs over its current operator set** (about 60 first-order ops,
    17 higher-order ones, and a count-built element-function pool).
  - Making the prompt easier still would select trivial material to fit REI's weakness, and would probably still
    fail, since two-operation compositions already fail.
  - The gate as declared measures REI's search more than the material's headroom.
- **Round 3 is not spent.** The decision goes to Frank, because changing a declared gate is a protocol change. The
  options are recorded with the recommendation in the conversation of 2026-12-07.

### 69.5 EXT-1 rematch baseline: qwen3:4b solves 98 of 200 (2026-12-07; `results/ext1-qwen3-4b-2026-12-07`)
- **Protocol:** `research/ext1_baselines.md`, fixed before the run. Verda A6000, 59 min, about $0.92.
- **Result:** qwen3:4b solved **98** of EXT-1's 200 evaluation tasks. REI's arms solved 58 to 61 (TG 61).
- **Overlap:** they are partly complementary. REI's TG solves 22 tasks Qwen misses; Qwen solves 59 that TG misses;
  together they solve 120.
- **Caveats:** BIG-bench is public, so Qwen may have seen these functions. Compute is not matched: CPU candidate
  budgets against GPU decoding with up to 3 attempts.
- **Reading:**
  - On EXT-1, a 4B local LLM beats canonical REI by about 37 tasks.
  - REI's distinct 22 show it is not a subset of what the LLM does.
  - Together with 69.4 (REI misses 4- and 5-node compositions), the clearest lever is REI's search reach on small
    compositions.

### 69.6 REI-best on EXT-2 round 1 (fresh Kimi material; development) (2026-12-07; `results/rei-best-ext2r1-2026-12-07`; source `2d84fb289`)
Verda CPU-TURIN.16V on-demand, 44 min, 20 s per task, one stream per arm. Hidden-valid solves:

| arm | calibration (24) | evaluation (120) | visible-only (eval) |
|---|---|---|---|
| P | 1 | 9 | 4 |
| P-v2 | 2 | 13 | 2 |
| ST-v2 | 3 | 19 | 7 |
| BEST | 1 | 16 | 8 |
| **BEST-v2** | **3** | **20** | 6 |

- **Language v2 helps**, adding 4 over plain search (P 9 to P-v2 13) and 4 over BEST (16 to 20).
  - `d_nsort` accounts for 5 of BEST-v2's solves: G03, E03, E22, F06 and G23.
  - The positional operators account for 2: E10 and E25.
- **BEST-v2 solves 23 of 144 (16 %)** of fresh externally written tasks. On the same kind of material, plain search
  solves 10 (7 %).
  - BEST and BEST-v2 each lose F02 against P.
  - Most of BEST-v2's solves are one- to three-operation programs found by MAC/FAC retrieval or by scheduled-best.
- **On round 1's material, ST-v2 alone (19) is about equal to BEST-v2 (20).** The peers add little beyond
  scheduled-best.
- **Reading:** consistent with 69.4. REI-best's limit on Kimi material is its reach on small compositions, not the
  vocabulary. Round 1 remains development material.

### 69.7 Decision: no round 3; the gate is amended; first measurements of why REI misses small compositions (2026-12-07; Astra's two messages, forwarded by Frank)
**Decisions.**
- Round 3 is not generated. Round 2 is preserved: its 120 evaluation tasks stay untouched until REI-best is frozen.
- **Gate amendment (disclosed; made after two failures).** Benchmark validity and comparative headroom are separate:
  - **Validity** decides whether the material is used: independent authorship, the mechanical drop rules, the safety
    review, deterministic references and enough hidden cases. Round 2 passes all of these.
  - **Headroom** is not a condition. The calibration slice characterizes difficulty instead, and EXT-2 reports
    results by family and by the elementary, intermediate and challenging tiers, as well as in total.
  - REI's weakness alone never invalidates independently authored problems. (Astra rejected my proposed two-system
    10–90 % spread gate for this reason. I agree: it would make the benchmark conditional on REI.)
- **Next objective: compositional competence** (Astra).
  - A diagnostic suite of expressible programs, stratified by AST size, nesting and higher-order structure, with
    independent references.
  - General mechanisms (typed skeletons, dynamic body synthesis, constraint propagation, bounded hole filling)
    measured against it. Nothing hard-coded for the four known failures.
  - Curriculum generation pauses.

**Measurements** (`examples/reach_instrument.py`; round 2's four diagnostic calibration tasks).

Every higher-order call takes its body from an element-function pool built once per process (`search.make_pools_count`,
pinned, a 1,500-candidate cap). It holds 87 number-to-number bodies. Four defects:
1. **Unsound observational pruning in the pool.** Equivalence is judged on elements 0..99 only, so `max(x, 0)` and
   `abs x` equal the identity there and are dropped.
2. **A generation gap.** The pinned generator never builds `[op, p, x]` with the bare input last, so `0 - x` is never
   made. This is the gap section 61 fixed for whole programs (`CompleteEnumerator`); it was never fixed for the pool.
3. **An over-aggressive prune.** The 'novelty' rule (`cosmos.redundant`, an anti-reward-hacking rule from Cosmos)
   rejects `[op, q, q]` *anywhere in a program*. It keeps `x*x` and `x+x` out of the pool, and it also rejects any
   whole program containing them, such as `sum(map(x*x))`. Scheduled-best's typed enumerator happens to turn this
   rule off.
4. **Missing bodies.** In plain search, list-input higher-order operators (all of language v2's positional ones) get
   an empty pool. Only scheduled-best's typed row pools give them bodies.

**First fix: pool v2** (`exnihilo/elempool.py`, default off, 3 tests).
- The same candidate cap, over elements −50..49, with the missing calls added and semantic pruning: 186
  number-to-number bodies, now including `x*x`, `0 − x` and `abs`.
- `installed()` swaps the pool builder and cache, both module globals; `search.py` is unchanged.

| arm (diagnostic, not a result) | J04 | J27 | K21 | M03 |
|---|---|---|---|---|
| plain (gate configuration) | – | – | – | – |
| plain + pool v2 + semantic prune, 200k candidates | – | 7.5k cands | – | 116k cands |
| scheduled-best + v2, 20 s | 1.4 s | – | – | – |
| scheduled-best + v2 + pool v2, 10 s | 1.4 s | 1.2 s | – | 2.1 s |

- **K21 (`map(max(x, 0))`)** needs a three-level body, which enters the pool only at a 6,000 cap. That cap quadruples
  the level-3 bodies (75 to 386), a branching cost.
- So the case for **task-driven body synthesis** over bigger fixed pools is now measured, not assumed.
- These four tasks are calibration material and are used only for diagnosis. The judgement comes from round 1 (dev)
  and the competence suite.

### 69.8 Compositional-competence suite (2026-12-07; `examples/competence_suite.py`)
Astra's request: measure where REI's discovery collapses as structure grows.
- **Material.** Random compositions over an **independent Python primitive library**:
  - 15 element functions;
  - 7 predicates;
  - 7 list steps;
  - 7 aggregates;
  - `map` and `filter` with bodies of depth 1 to 3.

  Shapes run from one step to three steps with an aggregate.
- **Checks.**
  - Each primitive's REI translation was verified against its Python reference on random inputs. The only mismatch
    was my own: `d_div` is true division, so floor division is `d_floor(d_div)`. Fixed.
  - A task is kept only if its REI program reproduces all 32 cases.
  - Degenerate tasks (fewer than 3 distinct visible outputs, overflow) are dropped mechanically.
- **Format.** 8 visible and 24 hidden cases. Runners see only `id`, `visible` and `hidden`; structure and programs are
  in `meta.json`.
- **Seeds.** 6908 is for shaping and 6909 for judging; 6909 is generated but has never been run or inspected task by
  task. Each seed has 240 tasks, with REI AST sizes from 2 to 39 nodes.
- **Lesson overlap.** The suite reuses REI's own operators, so it measures *accessibility* (finding expressible
  programs), not breadth.

### 69.9 decompose-v1: goal-directed decomposition with dynamic body synthesis (2026-12-07; `exnihilo/decompose.py`, a reasoning peer)
Prior work checked:
- REI's backward search (`backward.py`) inverts first-order operators only.
- No capability decomposes `map` or `filter` goals.

The mechanism is generic over the language:
- **Shared frontier.** Scheduled-best's typed forward enumerator runs for 30 % of the budget. Its levels supply
  list-valued subprograms E (up to 400, plus the input).
- **Goal decomposition from operator semantics.**
  - A list goal with |E(x)| = |y| and consistent equal-element outputs becomes an *element specification* for
    `map(?, E)`.
  - An order-preserving subsequence with consistent keep/drop labels becomes a predicate specification for
    `filter(?, E)`.
  - `head` and `last` goals give element specifications.
  - `sum`, `product`, `max`, `min` and `length` over `map` or `filter` are checked as aggregate constraints.
- **Dynamic body synthesis.** Bodies are enumerated bottom-up over the **task's own element values**: observational
  equivalence on that exact domain, complete generation and semantic pruning, so it is exact for the task and needs
  no fixed pool. Body streams are shared across subgoals with the same element domain.
- **Levin-style schedule.** In round r, a goal through the k-th subprogram may examine 64·(2^(r − k/4) − 1) bodies.
  The first version used plain round-robin, which spread the budget over 834 aggregate goals and missed
  `sum(x² − 1)`; this was fixed on a synthetic test before any suite run.
- **Checks** (tests on my own synthetic tasks, then the four diagnostics; not results):
  - `[2·max(v, 0)]` came back as `map(x + |x|)`;
  - `[v | v² > 10]` as `filter(|x| > 3)`;
  - `sum(v² − 1)` as `sum(map(x·x − 1))`;
  - J04, J27, K21 and M03 are all solved and hidden-valid in about 2 to 3.5 s each, K21 through a map specification
    as `map(max(x, 0))` with no bigger pool.
- **Runner arms:** `DEC` (decompose-v1 alone) and `BESTD` (BEST's plan with decompose-v1 in scheduled-best's place).
- **Test note.** The full suite (409 tests) passes except `test_procedures.test_finalisation_is_reserved`. That test
  fails identically at the session-start commit `948fbdc`. It assumes `search 8 30` exhausts a 1 s CPU budget, which
  holds only on a loaded machine; earlier today, under load, the suite passed. It is load-dependent and predates these
  changes, so it is left alone here. It should be made count-based (lesson: never let a wall-clock budget define a
  search space).

### 69.10 Pool v2 measured (2026-12-07; `results/pool2-competence-2026-12-07`, `results/pool2-ext2r1-2026-12-07`; source `200608aca`)
One Verda CPU-TURIN.16V on-demand machine ran two concurrent runs, each with its own P control. Comparisons are
within a run only (lesson on concurrent load).

**Competence suite, shaping seed 6908** (240 tasks, 10 s per task). Hidden-valid solves by REI AST size of the
generating program:

| arm | 2–3 (70) | 4–6 (31) | 7–9 (49) | 10–13 (42) | 14–19 (26) | 20+ (22) | total | visible-only |
|---|---|---|---|---|---|---|---|---|
| P | 68 | 20 | 29 | 14 | 6 | 5 | 142 | 9 |
| P-v2-p2 | 70 | 24 | 29 | 16 | 7 | 5 | 151 | 13 |
| ST-v2 | 70 | 18 | 28 | 17 | 8 | 5 | 146 | 11 |
| ST-v2-p2 | 70 | 22 | 30 | 20 | 9 | 6 | 157 | 15 |
| BEST-v2 | 70 | 21 | 32 | 18 | 9 | 6 | 156 | 9 |
| **BEST-v2-p2** | 70 | 24 | 34 | 19 | 8 | 6 | **161** | 15 |

**EXT-2 round 1, development** (20 s per task). Evaluation (120): P 10, P-v2-p2 16, ST-v2 19, **ST-v2-p2 22**,
BEST-v2 20, BEST-v2-p2 21. Calibration (24): P 1; every other arm 2 or 3.

**Reading.**
- **Where discovery collapses.** Accessibility falls from about 100 % at 2–3 nodes, to 60–75 % at 4–9, to 33–47 % at
  10–13, and to 22–34 % beyond.
  - Sizes are of my generating program; REI often finds a shorter equivalent.
  - The 20+ band's solves are mostly such shortcuts.
- **Pool v2 helps a little everywhere** (+4 to +11 on the suite, +1 to +3 on round 1), and loses 2 to 6 tasks per
  arm.
- **It raises visible-only fits:** 9 → 15 for BEST and 11 → 15 for ST. Most fall in the 4–6 band, where a larger body
  pool fits 8 examples by accident more often. This is the branching and false-fit cost of a bigger fixed pool.
- **One seed, within-run differences of a few tasks.** Not decisive alone; decompose-v1's run follows.

### 69.11 decompose-v1 measured: the largest gain of the day (2026-12-07; `results/dec-competence-2026-12-07`, `results/dec-ext2r1-2026-12-07`; source `00ef405`)
Same design as 69.10: one machine, two concurrent runs, each with its own controls; within-run comparisons only.

**Competence suite, shaping seed 6908** (240 tasks, 10 s):

| arm | 2–3 | 4–6 | 7–9 | 10–13 | 14–19 | 20+ | total | visible-only | CPU s |
|---|---|---|---|---|---|---|---|---|---|
| P | 68 | 20 | 29 | 14 | 6 | 5 | 142 | 9 | 1,024 |
| ST-v2 | 70 | 18 | 29 | 17 | 7 | 5 | 146 | 11 | 976 |
| **DEC-v2** | 70 | 23 | 39 | 22 | 9 | 5 | **168** | 15 | 748 |
| DEC-v2-p2 | 70 | 22 | 40 | 23 | 9 | 5 | 169 | 16 | 728 |
| BEST-v2 | 70 | 21 | 33 | 17 | 9 | 6 | 156 | 9 | 936 |
| **BESTD-v2** | 70 | 26 | 41 | 21 | 10 | 6 | **174** | 13 | 872 |

**EXT-2 round 1** (20 s; evaluation 120, calibration 24):

| arm | evaluation | calibration | visible-only (eval) |
|---|---|---|---|
| P | 10 | 1 | 3 |
| ST-v2 | 19 | 3 | 5 |
| **DEC-v2** | **26** | 3 | **2** |
| DEC-v2-p2 | 23 | 3 | 2 |
| BEST-v2 | 20 | 3 | 6 |
| BESTD-v2 | 23 | 3 | 3 |

**Paired comparisons** (McNemar, exact):

| comparison | material | gains | losses | p |
|---|---|---|---|---|
| DEC-v2 vs ST-v2 | suite | 27 | 5 | 0.0001 |
| DEC-v2 vs ST-v2 | round 1 | 8 | 1 | 0.039 |
| BESTD-v2 vs BEST-v2 | suite | 21 | 3 | 0.0003 |
| BESTD-v2 vs BEST-v2 | round 1 | 5 | 2 | 0.45 |

- **How DEC-v2 solved its tasks.**
  - On the suite, 39 of its 168 came through decomposition and 129 from its own forward share.
  - On round 1, 9 of 29 came through decomposition.
  - Its new round-1 solves over ST-v2 include:
    - E21, a count of negatives, found as `length(filter(x > x + x))`;
    - F08 and G21, counts of equal adjacent values, as `length(filter(= 0, delta x))`;
    - F20, `map(max(x, 0))`;
    - G02, halve the even elements;
    - H03, `sum(map(x·x·(x mod 2)))`.
- **DEC-v2 uses less CPU** (748 against 976 s on the suite), because it stops sooner.
- **It gives fewer false fits on Kimi material** (2 against 5), though more on the suite (15 against 11).
- **Pool v2 adds nothing on top of decomposition** (169 against 168; 23 against 26 on round 1), so dynamic body
  synthesis supersedes it.
- **On round 1, DEC alone (26) beats BESTD (23).** BESTD gives decomposition only 60 % of the budget, and MAC/FAC
  plus the concept graph added none of the extra solves here.
- **Caveats:**
  - development material, one seed per material;
  - only the suite's DEC-v2 vs ST-v2 and BESTD vs BEST results are statistically clear;
  - the four diagnostic tasks used to build the mechanism are not in either material.
- **Next:** decide REI-best's configuration (DEC alone, or BESTD with a larger decompose share). Then preregister a
  judgement on the untouched competence seed 6909, and freeze for EXT-2 round 2.

### 69.12 Correction, judging run, and three proposed tracks (2026-12-07; Astra's three messages, forwarded by Frank)
- **Correction.** In chat I called H03's solution "sum of cubes of odd numbers". Astra caught it. The raw program is
  `sum(map(x·(x·(x mod 2))))`, the sum of squares of odd entries, which is exactly Kimi's task ("the sum of the
  squares of all entries whose values are odd"), and it is hidden-valid. The table in 69.11 lists only the program.
- **Judging run.** `PREREG_COMP1.md` (commit `54022ce12`, code identical to `2b308d3`), on the untouched seed 6909:
  - H1: DEC-v2 > ST-v2;
  - H2: BESTD-v2 > BEST-v2;
  - the EXT-2 configuration rule is fixed in advance (ties go to the simpler DEC-v2).

  Running on Verda.
- **Did REI learn anything from today's runs?** No.
  - Every run worked on a temporary fork (`Lineage.fork()`); memory arms remembered solutions in-stream and discarded
    them.
  - `lineage/rei` is unchanged since checkpoint 13.
  - Language v2, `d_nsort`, pool v2 and decompose-v1 are engineered (taught) mechanisms. They reach canonical REI
    only through a recorded migration, and the gains are attributed to Claude's engineering, not to her development.
- **Proposed tracks** (recorded here; none started):
  1. **Adaptive mechanism selection** (Astra: "the other faculties consume time decompose could have used").
     - A fixed-allocation portfolio against one that learns its allocation from experience.
     - Bandit and optimization controls; matched lifecycle budgets; measured on unfamiliar problems.
     - A candidate for giving REI-A/REI-B methodological headroom.
  2. **COGITO**, structured deliberation and metareasoning.
     - An explicit working memory of typed thoughts: observations, hypotheses, partial programs, constraints,
       evidence, subgoals and costs.
     - A bounded deliberation engine whose operations are observe, hypothesize, infer, decompose, recall, simulate,
       contradict, revise, reflect and commit.
     - Adaptive budgets, with all deliberation charged.
     - Compared against decompose-v1, the fixed portfolio, a bandit controller, and COGITO with deliberation off.
     - Sources to study first:
       - Russell & Wefald 1991;
       - "Metareasoning in Symbolic Domains" 2015;
       - Tree of Thoughts 2023;
       - test-time compute 2024;
       - meta-analysis-guided hole filling 2026.

       Citations are to be verified against the primary sources before they are recorded as evidence.
     - Astra ranks it very high, after decompose is validated. It extends this branch's reasoning code
       (`reasoning.py` is deliberately **not** pinned by COMP-1).
  3. **XENOGENESIS: NEUROMORPH.**
     - A disembodied, programmable connectome substrate (FlyWire / MaleCNS; Eon's and Shiu's simulators), with an
       experimental interface REI can probe, ablate and model.
     - Biological against matched random networks.
     - A parallel track, starting with a feasibility study: licences (FlyWire CC BY-NC, MaleCNS CC BY per Astra, to be
       checked), exact sizes, dependencies, and local hardware.
     - Downloads need Frank's explicit OK per file.

### 69.13 COMP-1 result: decompose-v1 holds on untouched material; BESTD-v2 is the EXT-2 configuration by the fixed rule (2026-12-07; `results/comp1-2026-12-07`)
Full readings are in `docs/RESULTS.md` (COMP-1) and `results/comp1-2026-12-07/analysis.json` (`examples/comp1_analyze.py`).
- **H1:** DEC-v2 156 against ST-v2 137 (p = 0.0019). **H2:** BESTD-v2 164 against BEST-v2 153 (p = 0.027).
- **The rule picks BESTD-v2** (190 against 185). On Kimi round 1, DEC-v2 led (29 against 26); on the suite, BESTD-v2
  led through in-stream memory (MAC/FAC solved 120 of its 164 by retrieval).
- **Before EXT-2 is preregistered**, decide whether in-stream memory across evaluation tasks is allowed:
  - EXT-1's memory arms used it;
  - the Qwen baseline has none;
  - either way it is disclosed, and if allowed, a no-memory variant is reported alongside.
- **REI learned nothing permanently from these runs** (forks only). Folding decompose-v1, language v2 and `d_nsort`
  into canonical REI needs a recorded migration.

### 69.14 Migration: REI is taught the new reasoning tools (checkpoint 14, 2026-12-07; Frank: "flash the new tools already")
- **How.** `examples/rei_teach.py reasoning-best-d` uses the existing `Lineage.migrate`, recorded and reversible;
  checkpoint 13 stays. Taught at commit `65f01a7f4`, in REI's architecture record:
  - numeric v1;
  - language v2 with `d_nsort`;
  - active semantic memory;
  - MAC/FAC;
  - the concept graph;
  - scheduled-best;
  - decompose-v1;
  - and her **reasoning configuration** `state['rei']['reasoning']` = `rei-best-d-v1`: plan macfac 0.25,
    conceptgraph 0.15, decompose 0.60; first fit wins; language folds, numeric, positional-v2; in-stream memory on.
    This is the version PREREG_COMP1's fixed rule selected.
- **Invariants checked** (13 → 14 identical):
  - the Genesis state hash;
  - the substrate;
  - the active witnesses;
  - library macros;
  - the vocabulary;
  - all non-REI state.

  So the peers see exactly what they saw in COMP-1. The episode chain still verifies, and lineage tests pass.
- **Use.** `rei_console.py ask` now reasons with her stored configuration by default. Asked for sum of squares, she
  answers `sum(map(x·x))` via decompose-v1 in 2.3 CPU s.
- **Provenance.** Every mechanism is `taught` (engineered by Claude). Nothing here is acquired, and none of today's
  gains count as her development.
- **Not migrated yet:**
  - the taught curricula (cs_v0, math_v1, positional_v0) and the G3 corpus as permanent semantic memories (runners
    still load them into forks per run);
  - pool v2 (superseded);
  - the evidence guard (a flag only).
- **EXT-1 reproducibility is unaffected.** Its frozen commit `dad9b74` has HEAD at checkpoint 13.

### 69.15 EXT-2 running (2026-12-07; `PREREG_EXT2.md`, commit `892a425ed`)
- **Memory decision.** Frank: "allow". In-stream memory is on for REI, and a no-memory variant (`BESTDNM-v2`) is
  reported alongside.
- **Deviation from the preregistration (hardware only).**
  - The first Qwen launch failed before any machine existed: Verda answered 503, and no RTX A6000 was available in
    any location.
  - Qwen runs instead on a Verda **L40S** (1L40S.20V, FIN-02, $1.96/h), with the protocol, model digest and runner
    unchanged.
  - GPU type can change exact outputs at temperature 0, but not in either system's favour.
  - No outcome had been seen when the change was made.

### 69.16 EXT-2 result (2026-12-07; full readings in `docs/RESULTS.md` EXT-2 and `results/ext2-2026-12-07/analysis.json`)
- **Headline.** qwen3:4b solves 53 of 120 and REI 38. Both solve 30; REI alone 8; Qwen alone 23 (p = 0.011).
- **REI against plain search:** 24 gains, 0 losses.
- **Where REI is level:** aggregation and arithmetic.
- **Where she is far behind:** conditional, combinatorial and state-dependent tasks, and the middle and upper tiers.
  These are the targets for COGITO and decomposition v2: conditional splitting, state and scan goals, and recursive
  subgoals.
- **Reliability is REI's weak side** (9 visible-only fits against 1). The evidence-guard flag is informative, though:
  95 % precision when confident.
- **The analysis script** (`examples/ext2_analyze.py`) was written after REI's rows arrived and before Qwen's, and
  implements the preregistered readings without change.

## 70. After EXT-2: decompose-v2 and COGITO v0 for the measured weaknesses (2026-12-07; Astra's EXT-2 assessment, forwarded by Frank)
Astra's priorities, which I agree with:
- conditional hypotheses with branch synthesis;
- stateful computation (accumulators, recurrences);
- recursive decomposition;
- competition between explanations;
- adaptive allocation.

Constraints:
- **Develop only on separate material**, never against EXT-2's outcomes.
- **Report both precision and coverage** for the confidence flag, and validate it independently.
- **Next after this:** REI-A/REI-B headroom.

Where Astra's figures differ from mine, hers are the same numbers rounded. Her "confident-only: 35 right, 2 wrong,
coverage 29.2 %" matches `analysis.json`.

### 70.1 Development material: competence suite v2 (`examples/competence_suite2.py`)
- Same method as 69.8: independent Python references and verified REI translations.
- New primitives:
  - conditional element rules `F1(x) if P(x) else F2(x)` (translated to `d_ifn`);
  - stateful steps: prefix sums, running max and min, sums reset at zero, running counts of a predicate, running sums
    of a rule.
- Ten shapes mix these with the v1 steps and aggregates, 20 tasks each.
- **Seeds:** 6910 is for shaping (200 tasks; 2 dropped as untranslatable, where a filter empties the list and
  `e_scan2h` refuses an empty input); 6911 is for judging, not generated yet.

### 70.2 decompose-v2 (`exnihilo/decompose2.py`; peers `decompose-v2`, `decompose-v2-nd`)
decompose-v1 is unchanged: checkpoint 14, COMP-1 and EXT-2 used it. New:
- **Conditional split for any specification goal** (map, head/last, scan steps).
  - A predicate from the body stream splits the specification; each branch is solved separately among the bodies
    seen so far; the result is `d_ifn(P, F1, F2)`.
  - Tried after the plain goal (offset 2).
- **Stateful goals.**
  - `e_scan0`: specification `[y_{i−1} (0 at the start), e_i] → y_i`.
  - `e_scan2h` with the second state slot carrying x: `y_0 = e_0`, specification `[y_{i−1}, e_{i−1}, e_i] → y_i`.
  - Both are solved by body search over the task's own pairs or triples.
- **Recursive subgoals.** From round 3, `filter(P_k, E)` and `map(F_k, E)` for the first 24 predicates and bodies on
  the first 6 subprograms become new subprograms, with a Levin rank penalty.
- **Hypothesis competition.** After the first fit, 25 % of the remaining budget looks for different fits (up to 4).
  The smallest fit is returned, and the answer is `contested` if the fits disagree on probe inputs.
- **COGITO v0, deliberation by observation.**
  - Observations: output kind; same length; element consistency; subsequence.
  - They set the goal kinds' order, for example inconsistent equal-length outputs put scan goals first.
  - `decompose-v2-nd` is identical with deliberation off.
- **Synthetic checks** (my own tasks, 10 s; not results):
  - `2x if x > 0 else |x|` came back as `map(|max(x, 2x)|)` (competition picked the smaller equivalent);
  - running max as an `e_scan2h` step;
  - the reset sum as a conditional `scan0` step;
  - the running count of positives as a conditional `scan0` step.
  - Sum of a conditional rule is **not** solved: an aggregate goal has no element specification to split.
  - Running max was flagged contested although correct, a false alarm to track.
- **Measuring now (dev).** Two Verda machines, each with its own controls: suite v2 seed 6910 at 10 s, and EXT-2
  round 1 at 20 s. Arms: P, DEC-v2, DEC2-v2, DEC2ND-v2, BESTD-v2, BESTD2-v2. Source `fb50403e9`.

### 70.3 Astra's next steps for COGITO: learnable deliberation and counterfactual experiment design (2026-12-07; recorded, not built)
- **Learnable COGITO.** Today's observation-to-strategy rules (for example, inconsistent equal-length outputs mean
  try scan goals first) are taught by Claude.
  - The next step is for REI to record each task's characteristics, structural hypotheses, reasoning actions,
    progress, spending and outcome, and to synthesize and test her own predictive policies from them, keeping those
    that help.
  - The comparison is learned deliberation against fixed heuristics and a conventional adaptive optimizer (bandit),
    under matched lifecycle budgets.
  - This is the candidate mechanism for REI-A/REI-B: "REI discovers how to make herself smarter", not "Claude makes
    REI smarter".
  - Taught rules and acquired strategies stay labelled apart (`taught` against `acquired` provenance).
- **Counterfactual experiment design.** Given competing fits (70.2's competition), find the inputs that best
  separate their predictions.
  - On static benchmarks this only characterizes disagreement; it never reads hidden answers.
  - In interactive environments (Cosmos, EDEN, NEUROMORPH) REI may run authorized experiments and update.
- **Adoption rule.** decompose-v2 does not enter REI's canonical reasoning plan until the development comparisons
  (70.2) are complete and a judging run on suite v2's untouched seed 6911 supports it.
- **NEUROMORPH.** Frank approved PyArrow (by forwarding Astra's assessment), relayed to the NEUROMORPH session.
  Scope: PyArrow only, in an isolated venv; first objectives are inspection and bounded circuits.

### 70.4 Suite v2 development result: conditional and stateful reach up, false fits up (2026-12-07; `results/dec2-competence2-2026-12-07`, source `fb50403e9`)
Seed 6910, 200 development tasks, 10 s per task, Verda 16 vCPU, one stream per arm.

| arm | solved | false fits | CPU s |
|---|---|---|---|
| P | 23 | 3 | 1,767 |
| DEC-v2 | 44 | 7 | 1,180 |
| **DEC2-v2** | **76** | 22 | 1,170 |
| DEC2ND-v2 (deliberation off) | 77 | 25 | 1,156 |
| BESTD-v2 | 49 | 8 | 1,390 |
| **BESTD2-v2** | **79** | 24 | 1,341 |

- **Paired comparisons:**
  - DEC2 against DEC: 35 gains, 3 losses, p = 7e-8;
  - BESTD2 against BESTD: 35 against 5, p = 1e-6.
- **By shape** (DEC2 / DEC): pure conditional 12/3; pure stateful 16/8; v1 then state 9/5; conditional then aggregate
  8/2.
  - Conditional then stateful stays at 1/1.
  - State then aggregate stays at 11/11 for every arm, including P.
- **COGITO v0's ordering adds nothing** (76 against 77, 2 gains against 3 losses). The taught observation rules do not
  pay at this budget, a negative result to keep.
- **False fits nearly triple, and they are underdetermination, not search errors.**
  - 18 of 36 conditional answers are wrong on hidden cases; 3 of 47 non-conditional ones are.
  - Each wrong answer fits all visible data. The visible values leave the threshold undetermined. In d10_001 the true
    rule is `x if x > 2 else x + 1`, and the values jump from 1 to 3, so `x > 0`, `x > 1` and `x > 2` all fit.
  - The evidence-guard flag misses them: 20 were confident and wrong.
- **Response (`2eb6c4e`):**
  - each branch must be supported by 2 distinct examples;
  - per solved specification, up to 6 competing bodies or splits are collected and judged by a **thought experiment**
    on probe points beyond the visible range (built from visible ranges only; no hidden data);
  - a consensus pick (minimum Bayes risk), with any disagreement marking the answer **contested**.
  - On d10_001: 4 splits, 1.6 % disagreement at x = 2, contested. A loaded local recheck was inconclusive (fewer
    alternatives enumerated); a clean Verda run is measuring coverage against precision of uncontested answers.
- **Not adopted into REI's plan** (70.3's adoption rule).

### 70.5 decompose-v2 does not transfer to Kimi-written tasks (2026-12-07; `results/dec2-ext2r1-2026-12-07`, source `fb50403e9`)
EXT-2 round 1 (development material, 20 s per task):

| arm | evaluation (120) | calibration (24) |
|---|---|---|
| P | 9 | 1 |
| DEC-v2 | 24 | 3 |
| DEC2-v2 | 24 | 4 |
| DEC2ND-v2 | 22 | 4 |
| BESTD-v2 | 20 | 3 |
| BESTD2-v2 | 20 | 4 |

- **DEC2 against DEC:** 4 gains against 3 losses over all 144 tasks (p = 1). **Reconciled (Astra asked):** the paired
  counts covered calibration and evaluation together.
  - Calibration: +1 (G25), 3 → 4.
  - Evaluation: 3 gains (F07, G24, H01) and 3 losses (G01, G02, H03), so 24 against 24.
- **BESTD2 against BESTD:** 2 against 1.
- **Deliberation:** 2 against 0.
- **The +32 on suite v2 does not carry over to independently written material.** This is the lesson "dev effects
  shrink" again, in a sharper form. Suite v2 is built from the same primitives the mechanism assumes (`d_ifn`
  branches over pool bodies; scans whose step is a short body). Kimi's conditional and stateful tasks are mostly of
  other kinds: stack machines, run-lengths, rules that depend on position and state together, multi-condition
  branches.
- **Lesson.** A generated suite built from the mechanism's own vocabulary measures the mechanism's own reach, so it
  cannot stand in for external competence. Every v2 claim needs material the mechanism was not designed around.
- **Adoption.** decompose-v2 stays out of REI's plan. A judging run on suite v2's seed 6911 would only confirm reach on
  self-similar material; it is still worth recording, but the decision about her plan needs fresh external material.
- **Cross-run note.** DEC-v2 solved 26 of 120 in 69.11 and 24 here, on the same material and budget: the expected
  spread between runs.

## 71. Astra's source audit: verified defects, complete partitions, and an expressibility audit (2026-12-07)
Astra read the code at the last pushed commit (`a1343161`); decompose-v1, decompose-v2 and the consensus code were
newer and unpushed. Her claims, checked against the current code (`examples/expressibility_audit.py` and a check
script):

| # | claim | verdict |
|---|---|---|
| A | The pinned generator omits argument partitions | **Confirmed in REI's main peers.** The typed enumerator (scheduled-best, decompose) builds 11 last-argument-bare-input programs at levels 1–2 against 100 for a complete generator, and no `[op, x, x]` (5 exist). `concat(sort x, x)` is unreachable. |
| B | Conditionals are eager | **Confirmed.** `if length > 0 then head x else 0` raises on `[]`. |
| C | The pool sees elements 0..99 only | Confirmed earlier (69.7). |
| D | Fixed two-number scan state | Confirmed (by design). |
| E | Semantic memory truncates by identifier order | **Confirmed** (`memories(g)[:max_entries]` over sorted ids). The file is pinned by EXT-1 and SC-2, so the fix goes in a new version. |
| F | Fuel | **Confirmed, and worse than stated.** `map(x+1)` over 100 elements already fails ("expanded fuel"). |
| G | `fits` over an empty case list | **Confirmed.** It returns True, vacuously. |
| H | The identity is never tested | **Confirmed.** On an identity task the peers return `flatten(x)`. |

Count reconciliation (Astra asked) is in 70.5.

### 71.1 Fix A: complete argument partitions (`exnihilo/complete.py`, 3 tests; default off; pinned files unchanged)
- **The exact gap.** A binary call never gets the partition (rest, 0); a ternary call never gets one with its last
  argument at level 0.
- **The fix.** `missing_calls` yields exactly those calls for any argument type. `CompleteTypedEnumerator` applies the
  typed enumerator's own pruning to them.
- **Differential test** against an exhaustive reference enumerator: a reduced operator set, levels up to 3, built by
  brute force over behaviour representatives.
  - The pinned generator misses reference behaviours.
  - The completed one reaches every behaviour at its minimal level.
  - The added calls never duplicate the pinned ones.
- **Peer `decompose-v1c`.** decompose-v1 with only this change. On `concat(sort x, x)` it finds the program in
  0.035 s; v1 finds nothing in 6 s.
- **Measured alone** on three development sets (Verda, running, source `98e117d04`).

### 71.2 Expressibility audit of round-1 failures (`results/expressibility-audit-2026-12-07.json`)
Sample: 24 of the 92 round-1 evaluation tasks that every REI arm failed (development material; seed 7101, 3 per
family). Each was hand-written in REI's current language (canonical, folds, numeric, language v2) and checked on all
32 cases, or classified with a reason.

- **Expressible: 8 (33 %).**
  - Sizes 9–27 AST nodes, mostly beyond reach at 20 s.
  - Examples: max |x| as a fold from 0 (9 nodes); squares at even indices (10); the mex as a fold over sorted
    distinct values (17); non-adjacent maximum sum as a two-number fold (17); swap adjacent pairs without any
    conditional (27).
  - All fit 32/32.
- **Blocked by execution semantics: 4 (17 %).**
  - Running max: `e_scan2h` refuses `[]`, and the eager `d_ifl` guard evaluates it on `[]` anyway (31/32).
  - Longest nonnegative prefix: the eager guard plus the fuel limit (26/32).
  - Doubling an element that equals its predecessor: the window pads the first element with itself (3/32).
  - Kadane: the state must start at the first element, under an eager guard.
- **No known implementation within the current language and bounds: 12 (50 %).** (Astra's correction: these are
  manual diagnoses, not proofs of inexpressibility.)
  - No variables or closures: a body cannot compare a prefix sum with the list's total.
  - No iteration over pairs, triples or subsets: inversions, increasing triples, zero-sum blocks, subset sums.
  - No loops inside a body: primality, gcd.
  - No sort by a computed key.
  - No grouping: run-length encoding, blocks between zeros, run lengths.
- **Reading.**
  - REI's language, not her search, bounds most of what she misses on independent material. Search fixes (decompose,
    complete partitions) can reach at most the expressible third.
  - Semantics fixes (lazy conditionals, empty-safe state) unblock about a sixth.
  - The other half needs what Astra proposes: a general, versioned substrate with lexical variables, typed
    structured values, bounded nested iteration, parameterized procedures and grouping. Not task-family solvers.

## 72. Design draft: a general, versioned substrate (Σ2) beside the frozen kernel (2026-12-07; for Astra's critique before any code)
**Why.** 71.2 found half of the sampled independent failures inexpressible in REI's language, and a sixth blocked by
evaluator semantics. The frozen kernel (`cosmos.py`, pinned) stays exactly as it is for every completed experiment.
Σ2 is a second language and evaluator. Peers opt in; REI's lineage records which substrate each program uses.

**Principles.**
1. **General primitives, not solvers.** Nothing named after a task family. Stacks, queues and run-lengths must be
   *built* from Σ2 primitives by search, not supplied.
2. **Everything is bounded and metered.** Fuel scales with input size, set per call (not a fixed 256), with hard
   ceilings on value size, collection length and recursion depth. Errors are values only where the semantics say so.
3. **Representation limits are separate from resource budgets** (Astra's point 8). AST size and depth limits belong
   to synthesis; execution has fuel. Neither is silently tied to the other.
4. **Programs remain inspectable data** (JSON), so REI can read, compare and transform them.
5. **Each extension is measured alone before combining** (causal attribution), on independently written material,
   never on EXT-2's evaluation outcomes.

**Primitives (proposed; each answers specific audited failures).**

| Σ2 feature | form | unblocks (71.2) |
|---|---|---|
| Lazy conditionals as special forms | `if c a b` evaluates only the taken branch | G20, F27, E31; guarded `head`/`last`/`init` generally |
| Lexical binding | `let v = e in body`; bodies may read enclosing variables | F33 (prefix sum against the total), "relative to max", normalisation |
| Typed values | numbers, booleans, lists of any value (nested), tuples, records | grouping results, pairs of indices, stack states |
| Generic bounded iteration | `fold(step, init, xs)`, with state of any type; `scan`; `range(n)` | Kadane, DP, stacks and queues as list state; replaces fixed two-number state |
| Nested iteration | `map`/`filter`/`fold` over `range`, `pairs(xs)` (i<j) and `prefixes` | inversions, triples, zero-sum blocks, subset sums at small n |
| Grouping and keyed sorting | `group_runs(key, xs)`, `sort_by(key, xs)` | run-length encoding, blocks, run lengths, digit-sum sort |
| Bounded loops inside bodies | `while(cond, step, init)` with a step cap | gcd, primality by trial division |
| Parameterized procedures | named lambdas the library stores and reuses | REI's own reusable algorithms (the memory and library connect here) |

**Synthesis on Σ2.** Its search space is far larger, so it needs the machinery already built:
- typed holes;
- decompose's element and state specifications, generalized to typed state;
- task-domain bodies;
- complete partitions.

The first target is the 71.2 sample: can the eight expressible tasks and the newly expressible ones be *found*, not
just written?

**Order, each step measured alone.**
1. **Σ2 evaluator.** Lazy conditionals, lexical binding, typed values and metered fuel. Differential tests show it
   agrees with the frozen kernel on the shared fragment.
2. **Generic fold and scan with typed state.**
3. **Pairs and range iteration.**
4. **Grouping and keyed sort.**
5. **Bounded inner loops.**
6. **Procedures and library integration.**

**Expressibility check before search work.** For each step, re-run 71.2's audit with the new primitives:
- how many of the 24 sampled failures become expressible;
- at what size;
- reachable by an exhaustive bounded search.

**Open questions for Astra.**
1. Should lexical binding be general `let`, or only bodies that close over a few named values (smaller search space)?
2. Should errors be values (Maybe-like) or exceptions? Lazy `if` covers most guards.
3. Where should Σ2's iteration primitives stop, so the language does not become Python?
4. How should REI's library store procedures across substrates (frozen kernel against Σ2) without mixing provenance?

### 72.1 Astra's second audit (of pushed `fda9ef0`) and design decisions for Σ2 (2026-12-07; forwarded by Frank)
**Findings, checked against the code; all six hold.**
1. **Observational equivalence destroys the uncertainty that competition is meant to detect.**
   - `BodyStream` keeps one body per visible behaviour.
   - `decompose2._alternatives` draws its competitors from that same stream, so `x > 0`, `x > 1` and `x > 2`
     collapse to one when the visible values cannot separate them.
   - Fix (in Σ2 synthesis): bounded equivalence *classes*. A representative serves search; diverse alternatives
     (kept, or regenerated on demand, chosen by disagreement on probes) serve uncertainty, each with its
     discriminating inputs.
2. **The conditional predicate cursor skips predicates whose branches were not yet available.** `goal.preds` advances
   past a predicate whose branch bodies appear later. Fix: persistent unresolved branch goals, or an incremental
   compatibility index.
3. **Complete construction is not centralized.**
   - `decompose._BodyEnum` repairs binary partitions but not ternary ones.
   - `_decompose2` still uses the uncorrected `TypedEnumerator`.
   - Fix: one construction module in Σ2, used by every faculty.
4. **`test_complete` shows reach only on a reduced operator set, list inputs and levels up to 3.** Extend to the real
   `CompleteTypedEnumerator`, scalar and structured domains, higher-order construction, and both evaluators.
5. **decompose-v2's "recursive subgoals" are one extra map/filter layer, not recursive decomposition.** A shared,
   resumable subgoal graph is the right foundation for COGITO.
6. **Probes and consensus.**
   - `probe_points` truncates large scalar ranges from the low end; use boundary-directed and stratified probes.
   - A uniform vote over correlated generated programs is not a calibrated posterior.
   - Report "uncontested" separately from "too few hypotheses to tell".

**Σ2 design decisions** (Astra's answers to 72's open questions, adopted):
- **Binding.** General lexical binding, immutable by default. Internally, canonical variable indices (de Bruijn),
  capture-safe substitution and alpha-equivalence. Explicit typed state transitions.
- **Errors.** Kept as distinct classes, never silently turned into values: *invalid* (syntax or type), *undefined*
  (an operation undefined on its argument), *exhausted* (resources).
- **Iteration.** General bounded iteration (`fold`, `iterate`, `range`). Recursion only once metering and synthesis can
  support it. No unmetered loops. Size-aware fuel with one hard global ceiling covering nested calls, loops,
  allocation and output size.
- **Procedures.** Real callable definitions, not mandatory AST expansion. Immutable and content-addressed, with
  substrate version, dependencies, provenance, acquisition history and verification evidence. Translating a taught Σ1
  program keeps `taught`.
- **Compositional primitives, not algorithms.** No `count_inversions`, `run_length`, `is_prime` or `gcd` in the
  substrate. Such algorithms can enter the library as taught or acquired procedures, where their acquisition and
  reuse can be measured. A few standard collection operations are allowed for efficiency.
- **Synthesis is built with the language**, because a richer grammar without structure makes enumeration worse:
  - typed holes;
  - constraint propagation;
  - reusable partial programs;
  - lexical context;
  - a shared subgoal graph;
  - constraint solving for predicates and numeric parameters instead of enumerating thresholds.
- **Every extension reports four separate things:** representable, executes, reachable by bounded search, discovered
  under a matched budget.

**Order.**
1. A Σ2 reference interpreter with differential tests against Σ1's shared fragment.
2. Re-run the expressibility audit in Σ2.
3. A bounded reference synthesizer.
4. Then typed-hole synthesis, the subgoal graph and COGITO.

Σ1 (the frozen kernel), checkpoint 14 and every frozen evaluation are preserved. Nothing is tuned against EXT-2.

### 72.2 Σ2 reference interpreter (`exnihilo/sigma2.py`, `exnihilo/sigma2_from1.py`, 7 tests; version `sigma2-v0`)
- **Implemented as decided in 72.1.**
  - JSON IR with de Bruijn variables: `lit`, `var`, `let`, `lam`, `app`, a **lazy** `if`, `prim`, `list`, `tuple`.
  - Generic `map`, `filter`, `fold` and `scan` over typed state (numbers, lists, tuples).
  - `range`, `iterate`, and a capped `while`.
  - `call` of immutable, content-addressed procedures that carry their provenance.
  - 40 general primitives; none is named after a task family.
  - Three error classes (`Invalid`, `Undefined`, `Exhausted`), never turned into values.
  - Fuel of 20,000 plus 400 per input node, under a 5,000,000 ceiling; numbers bounded at 1e12; lists at 10,000
    elements.
  - `named()` compiles a named-variable form to canonical indices, capture-safe by construction.
- **Differential test against Σ1.** `sigma2_from1.tr` translates the frozen kernel's programs compositionally, keeping
  Σ1's quirks: `nth` wraps; `tail`/`init` of `[]` give `[]`; `unique` becomes a fold with `member`.
  - 300 random programs from the competence-suite generators, on 30 random inputs each.
  - **7,950 of 7,950 comparisons agree** wherever Σ1 succeeds.
  - Σ2 also succeeds in 27 cases where Σ1 failed (the eager conditional or fuel).
  - 20 programs used operators outside the translated subset, such as the two-slot scans.
- **`map(x+1)` over 1,000 elements now runs.** Σ1 already failed at 100.

### 72.3 Expressibility audit in Σ2 (`examples/expressibility_audit_s2.py`; `results/expressibility-audit-s2-2026-12-07.json`)
The 16 sampled round-1 failures with no known Σ1 implementation, written with general primitives only:

| was | tasks | Σ2 result |
|---|---|---|
| semantics | G20, F27, F28, E31 | 4 of 4 correct on all 32 cases (14–32 nodes) |
| language | F33, F15, E33, H30, G18, H09, H08, G14, E09, E12, G28 | 11 of 11 correct (26–45 nodes) |
| language | H34 (subset sums by DP over a list of (sum, count) pairs) | representable; 24 of 32, with 8 cases **exhausting fuel** |

- **Digit sum and the G14 sort order are stored as `taught` procedures** and called, not expanded.
- **Representable is not discoverable.** These programs are 14–45 nodes, far beyond bounded enumeration. Astra's
  warning holds: the next work is structured synthesis (typed holes, typed state specifications, subgoal graphs,
  constraint solving for parameters), measured as reachability and discovery separately.
- **Next:** a bounded reference synthesizer for Σ2 on small programs, the 72.1 order's step 3.

### 72.4 Accounting and H34's cost (Astra's two checks, 2026-12-07)
**Every differential comparison is now classified**, and `test_sigma2` asserts that the categories sum to the total.
Of 300 programs × 30 inputs = 9,000 comparisons:

| category | count |
|---|---|
| agree | 7,950 of 7,950 checked |
| Σ2 succeeds where Σ1 failed | 27 |
| both fail (undefined on that input, e.g. `head []`) | 423 |
| untranslatable: 20 programs × 30 inputs, all using `e_scan2h` | 600 |

My earlier report left out the 423 and the 600.

**H34 is an efficiency finding, not a budget to raise.** Measured fuel for the subset-sum DP:
- On the task's cases, it grows with input length and especially with the number S of distinct reachable sums:
  1,844 at n = 4 with S = 12; 25,175 at n = 8 with S = 27; 254,591 at n = 10 with S = 183.
- On random inputs: n = 4 needs 1,374; n = 8, 94,464; n = 12, 789,230; n = 16, 2.3 M; n = 20, 3.5 M (the budget is
  about 28,000).
- **Cause.** With lists only, keeping the best count per sum means a linear membership scan and a map per candidate,
  so the program costs about n·S². Fuel grows linearly with input size.
- **Response.**
  - The fuel policy stays: exhaustion is reported, not hidden.
  - A keyed record or map type with constant-cost lookup (already in 72.1's typed values) is the substrate answer;
    it would make the DP about n·S.
  - REI should eventually tell "inefficient algorithm" apart from "tight budget". Measuring cost growth against input
    size, as done here, is the signal.

### 72.5 Bounded reference synthesizer for Σ2 (`exnihilo/sigma2_ref.py`; test in `tests/test_sigma2.py`)
- **What it is.** Exhaustive, typed and smallest-first, with no pruning or equivalence shortcuts: every well-typed term
  of exact size s, for types number, boolean and list of numbers.
  - Lambdas appear only in map, filter, fold and scan.
  - It also covers `let`, a lazy `if`, `range` and all list and arithmetic primitives.
  - It is the yardstick for later synthesizers, which must never miss a program it finds at the same size.
- **The measured space** (number-valued programs over a list input):

  | size | terms |
  |---|---|
  | 1 | 3 |
  | 2 | 20 |
  | 3 | 210 |
  | 4 | 2,386 |
  | 5 | 29,779 |
  | 6 | 388,764 |
  | 7 | 5,287,806 |

  **About 13× per node.**
- **Found at their minimal size:**

  | task | program | size | candidates | time |
  |---|---|---|---|---|
  | reverse sort | | 3 | 42 | |
  | max abs or 0 | `max2(max x, −min x)` | 6 | 178 k | 0.9 s |
  | sum of squares | `sum(map(x·x))` | 7 | 3.75 M | 22 s |
  | count negatives | `len(filter(x < 0))` | 7 | 3.57 M | 27 s |

- **Reading.**
  - Astra's warning is now quantified: the audited Σ2 programs (14–45 nodes) would need about 13^14 or more
    candidates.
  - Practical synthesis must be structured. In 72.1's order:
    - typed holes with lexical context and output constraints;
    - partial evaluation of incomplete programs;
    - bidirectional propagation where the semantics allow it;
    - a shared, resumable subgoal graph;
    - procedure calls as candidates;
    - bounded equivalence classes that keep uncertainty.
  - It is measured against this reference for soundness and missed programs, and against the same machinery without
    an accumulated library for knowledge gains.

### 72.6 Σ2 hardened after Astra's interpreter audit (`sigma2-v1`; `exnihilo/sigma2.py`, `exnihilo/sigma2_types.py`, 12 tests)
**Six fixes. All of Astra's points held.**
1. **Resource accounting.**
   - **Cost models.** Every primitive has one, charged before it runs:
     - `sum`, `product`, `max`, `min`: the length of the input;
     - `member`: (size of the value + 1) × length;
     - `eq`/`ne`: the sizes of both values;
     - `sort`: n·log2 n.
   - **Allocation.** Tuples and nested literals charge their full size.
   - **Equality** is structural now, without JSON serialization; that serialization had made `member` cost 3.1 µs of
     CPU per fuel unit.
   - **Check** (`examples/sigma2_meter_check.py`, 8 program types). CPU per fuel unit is now at most about 1.2 µs, and
     interpreted node evaluation is the most expensive per unit, so no primitive is under-charged.
     - Copy and sort work runs in CPython's C code at about 0.01 µs per unit: charged at its abstract cost, the
       conservative direction.
     - **Rule:** fuel is an asymptotically faithful count of abstract work; no primitive may do more work than it is
       charged for; real CPU is always reported alongside fuel.
2. **Immutable procedures.**
   - A definition is stored as canonical JSON text; identity is its fingerprint, and `definition()` re-verifies it on
     every load and returns a fresh copy.
   - Provenance moved to an **append-only ledger** of events: the same definition taught and later rediscovered is
     one identity with two events.
   - A test shows that mutating the caller's body or a returned copy changes nothing.
3. **Bounds.**
   - `check_ast` validates the whole program before it runs: known tags, arities, primitive arity and literal values.
   - Inputs, outputs and nested literals are validated recursively: numbers finite and |v| ≤ 1e12; lists up to
     10,000 elements; nesting up to 32; total size up to 200,000.
   - Depth now counts through function calls (`apply` forwards it).
   - Python exceptions inside primitives become `Invalid`.
   - **Adversarial test:** 3,000 randomly mutated programs raise only Σ2's three error classes. The test found one
     escaping `TypeError` (a list where a primitive name belongs), now fixed.
4. **`and`/`or` are lazy special forms** (guards), and no longer eager primitives.
5. **Static type checker** (`sigma2_types.py`).
   - Unification over N, B, `List[t]`, tuples and function types.
   - **Bidirectional:** data first, then lambdas against the expected parameter types. The first version inferred
     lambda bodies first and falsely rejected 5 valid audit programs.
   - **What it catches:** a fold whose state changes type; an ill-typed untaken branch; tuple `nth` without a literal
     index.
   - **Coverage:** all 16 Σ2 audit programs and all 280 translated Σ1 programs type-check. `run(..., typecheck=True)`
     uses it.
6. **Differential failures classified by reason.**
   - Of the 423 cases where both fail, 420 are undefined in both.
   - The other 3 are **Σ1 representation limits**: Σ1 refuses the program at depth 9, while Σ2 runs it and finds `max
     []` undefined.
   - The test asserts that no other reasons differ.

**Honest metering reclassifies one audit task.** G14 (the digit-sum sort) now exhausts fuel on 3 of 32 cases. My Σ2
program is an insertion sort that recomputes both keys in every comparison, about n²·digits of work. Like H34 (72.4),
this is a data-structure finding, not a budget one: Σ2 needs efficient general structures (a persistent keyed map;
lexicographic sort over tuples for decorate–sort–undecorate), all charged honestly. Audit now: 14 of 16 correct on all
32 cases.

**Also recorded: the consensus run (70.4, `results/dec21-*`).**
- Suite v2: uncontested answers were right 67/80 (84 %), contested 10/17 (59 %).
- Kimi round 1: 28/32 against 1/2.
- **Consensus among correlated programs is a weak signal** (Astra). The planned replacement is explicit parameter
  constraint sets: `x > θ` gives an interval for θ and a discriminating input.

**Next, in Astra's order.**
1. Efficient persistent structures, a keyed map and tuple ordering, metered.
2. Then synthesis: typed holes with lexical context and output constraints; partial evaluation; symbolic parameters
   with constraint solving (θ intervals); a shared subgoal graph; procedures as candidates; equivalence classes that
   keep uncertainty.
3. Throughout, report reachability and discovery against the reference synthesizer, and CPU alongside fuel.

### 72.7 Astra's third audit (of `7ba4961`): proportionate fixes, and the complete-partitions result (2026-12-07)
Astra asked for the issues that affect synthesis correctness or measurement validity to be fixed, without a long
hardening sprint. Version `sigma2-v2`, 16 tests.
1. **Procedure calls.**
   - A definition is fingerprint-verified and type-checked once, when stored or loaded (`load_library`).
   - Calls use the cached private parse and charge 1 unit plus the body's own execution. Re-hashing and re-parsing JSON
     on every call is gone.
   - `definition()` returns deep copies.
2. **Intermediate values.**
   - `Meter.logical` gives every list or tuple built in a run its *expanded* size and nesting, in O(length), from its
     children's cached sizes (objects kept alive, so ids stay valid).
   - So shared references count as often as they appear. Astra's example (1,000 references to a 1,000-element list)
     now raises `Exhausted`.
3. **The meter check states its scope.**
   - It now measures *process CPU* through `run()` (validation included) over 11 sampled workloads, including
     procedure calls, tuple-state folds and nested lists.
   - The maximum is about 0.97 µs of CPU per fuel unit.
   - It is reported as a sample, **not** a universal bound. Fuel stays the deterministic abstract measure; CPU, wall
     time and memory are reported separately in experiments.
4. **Type checking.**
   - `call` is bidirectional: arguments are inferred first, then the body at their types, so tuple arguments work.
   - `procedure()` and `load_library()` refuse any procedure that does not type-check
     (`sigma2_types.check_procedure`). A synthesized procedure cannot become knowledge without static validation.
5. **Reference synthesizer.**
   - Generation is lazy, with deadline checks inside it; a 1 s deadline is now honoured, where before a whole size
     class was built first.
   - Only sizes up to 5 are cached (configurable). Counts are unchanged, so the enumerated set is identical.
   - A full size-7 search takes 112 s at cache depth 5 against 22 s when size 6 is cached: a memory/time trade-off,
     selectable.
   - Empty lists take the element type the other cases show.
   - Completeness claims are limited to its grammar: number, boolean and list-of-number types; no procedure calls,
     tuples or `while`.
6. **Persistence.**
   - `save_library` / `load_library` persist definitions and the ledger, with tamper detection (a test).
   - Connecting to REI's lineage (dependencies, verification evidence, migrations) waits for integration into
     canonical REI.

**Complete partitions (71.1), measured alone** (one Verda machine, three development sets, own controls; source
`98e117d04`). decompose-v1c against decompose-v1:

| material | result |
|---|---|
| Kimi round 1 | 0 gains, 0 losses (26 = 26 of 120) |
| competence 6908 | +2/−0 (170 against 168) |
| suite v2 6910 | +1/−0 (44 against 43) |

- No losses; CPU equal.
- **The defect was real, but rarely binding on this material**, consistent with 71.2: the language, not missing
  partitions, bounds what REI misses. It stays fixed in `complete.py` and is to be adopted in every Σ2 synthesizer by
  construction.

### 72.8 Efficient, honestly metered data structures (`exnihilo/sigma2_map.py`; `sigma2-v3`; 18 tests)
H34 and G14 (72.4, 72.6) showed that Σ2 needed general efficient structures, not bigger budgets and not task solvers.
- **Persistent keyed map.**
  - An AVL tree with path copying: an update copies only the O(log n) nodes on one path, never the whole map.
  - Keys are numbers or tuples of numbers, compared lexicographically. Each node caches count and logical size.
  - Primitives: `mempty`, `mput`, `mget` (with default), `mhas`, `mkeys`, `mvalues`, `msize`. Each charges its AVL
    height bound times the key size before it runs.
  - Maps are immutable to programs (a test shows the older version unchanged after a put) and never leave a program.
  - Typed as `('M', (k, v))`.
  - Per-insert fuel grows like log n (500 against 2,000 inserts: a ratio under 1.6).
- **Lexicographic order on tuples:** `sort` accepts lists of tuples of numbers (decorate–sort–undecorate), charged
  n·log n × element size.
- **Results, with the default budget:**
  - **H34 by DP over a sum → best-count map** costs 12,090 fuel at n = 8, 50,962 at n = 12, 157,034 at n = 20 and
    774,495 at n = 40. The list version needed 142,376, 1.19 M and over 5 M. It is correct on 31 of 32 cases; the
    remaining one is a DP whose number of distinct sums exceeds a budget linear in the input, an honest limit.
  - **G14 by decorate–sort–undecorate** costs 951 at n = 8, 2,351 at n = 20 and 5,041 at n = 40, against 4,896,
    30,079 and 129,333 for insertion sort. Correct on 32 of 32.
  - **Audit: 15 of the 16 previously unimplementable tasks are correct on all 32 cases, and H34 on 31.**
- The meter sample is unchanged in kind; see `sigma2_meter_check.py`.

**Next (Astra: stop hardening, build synthesis).** Structured synthesis over Σ2:
- typed holes with lexical context and output constraints;
- partial evaluation;
- symbolic parameters with a small internal constraint language (θ intervals with discriminating inputs);
- a shared, resumable subgoal graph;
- procedure calls as candidates.

**First experiment, Astra's cumulative-development test:** does an accumulated library of callable procedures let the
same synthesizer reach programs that stay out of reach from scratch, under matched budgets, with taught and
acquired procedures labelled apart?

## 73. CUMULUS (cumulative computational acquisition) and the structured synthesizer (2026-12-07; Astra's milestone message, forwarded by Frank)
**Decision.** Σ2 is frozen. It is extended only when synthesis or correctness hits a concrete blocker. Work moves to
REI *constructing* algorithms in it. No Verda spending until the structured synthesizer shows encouraging local
results. H34's one failing case stays failing; its budget is not raised.

**CUMULUS design (Astra), to be preregistered before any judging run.**

| arm | what it has |
|---|---|
| A | identical synthesis machinery, no procedures |
| B | the same, keeping procedures *it acquired* while solving earlier problems |
| C | the same, given a verified *taught* library |
| D | a size- and complexity-matched *irrelevant* library |

- **First, an oracle-library headroom check.** Suitable abstractions must be shown to improve synthesis under the
  budget at all.
- **Material.**
  - Acquisition material is separate from evaluation material.
  - The evaluation includes independently written problems, novel combinations and structural variation, not only
    tasks generated from the library. This is the lesson of 70.5.
- **Measures.**
  - capability at matched expenditure;
  - expenditure to reach a capability;
  - the largest accessible program;
  - reuse of procedures;
  - generalization to unfamiliar compositions;
  - false fits and uncertainty;
  - **full lifecycle costs**: acquisition, verification, storage, retrieval and execution.
- **What a result can and cannot show.**
  - Gains from reusable knowledge are kept separate from gains from improving the machinery.
  - A positive result shows cumulative acquisition, **not** autonomous improvement of learning machinery. That remains
    the REI-A/REI-B hypothesis.

### 73.1 The structured synthesizer for Σ2 (`exnihilo/sigma2_synth.py`; 4 tests; `examples/sigma2_synth_vs_ref.py`)
**Design.**
- **Goals.** A goal is a typed hole with an example specification: a list of lexical environments (de Bruijn) and the
  value required in each. Subgoals inside a lambda carry their environment, so bodies can read enclosing variables;
  closures are found, not special-cased.
- **The goal graph is shared and resumable.** Identical specifications share one node. Each node keeps its leaf bank
  and grows it one size at a time, and keeps its decomposition children, advancing them later instead of rebuilding.
- **Structure first.** At each level, aggregate and decomposition steps run on the terms already built; only then
  does the leaf bank grow, and only up to size 6. Larger programs come from structure.
- **Leaves.** Bottom-up enumeration with observational equivalence over the goal's own environments: primitives,
  `range`, `map`/`filter` over task-domain lambda bodies, and library calls. There is no `if` in leaves (it grows
  cubically); conditionals come from the if-split.
- **Symbolic parameters.**
  - `op(e, θ)` for a known term e is solved from the examples: exact for `add`/`sub`/`mul`; an integer **interval**
    for comparisons, kept with its number of alternatives and its discriminating inputs; a small search otherwise.
  - Example: "keep > 3" gives θ ∈ [2, 3], 2 alternatives, discriminating inputs {2, 4}. This is the explicit
    uncertainty set Astra asked for, instead of a vote among correlated programs.
- **Decompositions.**
  - `map`: a per-element subgoal.
  - `filter`: a keep/drop subgoal.
  - `scan`: a step subgoal over [acc, x] plus the outer environment.
  - aggregates: `sum`/`product`/`max`/`min` of a map, `len` of a filter, checked over the body bank.
  - if-split: tried last and costlier; each branch needs at least 2 examples (an earlier version without that
    returned 15-node false fits).

**Development checks** (my own synthetic tasks; not results).
- 8 of 9 correct on hidden cases within 20 s:

  | task | how found |
  |---|---|
  | sum of squares | `sum(map(x·x))` |
  | count negatives | `len(filter(x < 0))` |
  | clamp | `map(max(x, 0))` |
  | keep > 3 | θ interval |
  | prefix sums | scan decomposition |
  | x + total | a closure |
  | `2x if x > 0 else \|x\|` | 13 nodes, if-split inside a map body |
  | add 7 | θ = 7 |

- The 9th was a coincidental fit on 8 visible examples: `len(drop(x, 2))` for "count > 4 among |x|", 4 nodes against
  the true 8. With 8 examples the smallest fitting program is sometimes wrong.
- **Three iterations, each one measured:**
  1. Leaves to size 7 took the whole budget before any decomposition.
  2. Interleaving made solved goals 5 to 30 times faster.
  3. Structure first reached sum of squares and count negatives.

**Against the exhaustive reference** (40 random targets of 3 to 6 nodes from the reference grammar; 8 visible and 16
hidden cases; 6 s each):

| synthesizer | found | correct on hidden | false fits | mean time |
|---|---|---|---|---|
| reference | 40 | 37 | 3 | 0.12 s |
| structured | 40 | 36 | 4 | 0.18 s |

- 1 task was solved only by the reference.
- 2 structured programs were correct but larger than minimal.
- So at small sizes the structured synthesizer nearly matches the yardstick. It is not guaranteed to: its leaf grammar
  differs (no `if`/`fold`/`let` in leaves). Beyond small sizes it reaches programs the reference cannot (13 nodes,
  closures, θ).

**Open.**
- **False fits on few examples.** Neither synthesizer is protected. An evidence prior or minimum description length
  is needed, along with uncertainty across all fitting programs, not only θ.
- **`fold` with a scalar result** has no decomposition yet; only `scan` does.
- **Next is CUMULUS:**
  - procedures acquired from solutions enter the library;
  - library calls are already components;
  - then the oracle-library headroom check, before any preregistration.

### 73.2 θ correction and acquisition (`exnihilo/sigma2_acquire.py`; tests)
- **θ (Astra caught it; an implementation defect, not a report error).**
  - Discriminating inputs were reported as the interval's boundary values.
  - They are now computed directly: the inputs on which the candidate θ disagree. For `x > θ` with θ ∈ {2, 3}, only
    x = 3. For `x ≥ θ`, x = 2. For `x < θ` with θ ∈ [0, 4], x ∈ {0, 1, 2, 3}.
  - A test asserts it.
- **Acquisition, two strategies.**
  - *Executable*: whole solutions as one-argument procedures.
  - *Compositional*: typed fragments lambda-lifted out of solutions. Free variables become parameters, with de Bruijn
    indices rewritten relative to the fragment's own binders.
    - A lifted closure body behaves exactly like the original (test).
    - A fragment is kept only when it recurs in solutions of different problems: `square`, from `sum(map(x·x))` and
      `max(map(x·x))`, is extracted (test).
  - Procedures must type-check, are ledgered as `acquired` with their source problems, and acquisition cost is
    recorded even when unused.
  - `uses()` separates **recall** (the program is one call on the input) from **composition**.

### 73.3 CUMULUS oracle-library headroom check (`examples/cumulus_headroom.py`; `results/cumulus-headroom-2026-12-07.json`)
**Material.** Development material, written by Claude: 10 compositions of 4 taught helpers.
- Digit sum, primality and gcd are each built on `while`, which the synthesizer cannot construct; the fourth helper is
  square.
- 10 visible and 20 hidden cases.
- 20 s per task, same synthesizer.

**Arms.** none; oracle (the helpers); irrelevant (4 size- and loop-matched taught helpers: Collatz steps, digit
reversal, triangle number, larger magnitude).

| arm | correct on hidden | false fits | CPU s | composition uses |
|---|---|---|---|---|
| none | **0** | 0 | 150 | 0 |
| oracle | **5** | 1 | 109 | 6 |
| irrelevant | **0** | 1 | 184 | 1 |

- **Headroom is established.** With suitable callable procedures, compositions become reachable that are out of reach
  without them: count primes, sum of digit sums, keep even digit sums, max digit sum and digit sums of squares, each
  in 0.7 to 16 s.
- Every success is composition, not recall.
- **The irrelevant library costs 23 % more CPU and solves nothing.** This is the branching cost of knowledge again
  (lesson from H28/HD1), so arm D is essential.
- **The oracle library's 4 misses expose one synthesizer limit.** Lambda bodies are bounded at 3 nodes, so `prime(ds
  x)`, `gcd(x, head outer) = 1` and a map over `filter(prime)` as its input list (size 5) cannot form. "Running gcd"
  also missed. This is a synthesis limit to lift next: deeper body banks, or body subgoals for aggregates.
- **"any prime" (boolean output)** gave false fits in two arms: boolean tasks carry 1 bit per example.

**Next for CUMULUS:**
1. Lift the body-size limit and measure it alone.
2. Acquisition material: a stream of problems whose solutions share structure. Arms B and C, plus whole-solution
   against fragment retention.
3. **Independently written evaluation material** (Kimi, as for EXT-2; needs Frank's OK for the calls) that is *not*
   generated from the library.
4. Preregister.

### 73.4 Lambda bodies through structure, not a bigger cap (2026-12-07; Astra: do not just raise the 3-node limit)
**Three structural changes** in `sigma2_synth.py`; no enumeration cap was raised:
1. **Larger input lists.** Decompositions and aggregates may use any list term the goal's bank already built, up to
   size 5, not only 1–3. So `map(square, filter(prime, x))` is reachable.
2. **Body banks grow on demand.** They grow level by level (`grow_to`) only when an aggregate at a higher level needs
   larger bodies, up to the leaf cap. There is no fixed body size.
3. **Structure looks ahead.** Structured steps (aggregates, decompositions) look 2 levels beyond the blind leaf bank,
   so compositions of library calls are tried before blind growth.

**Headroom re-run** (same 10 development tasks, 20 s):

| arm | correct on hidden | false fits | CPU |
|---|---|---|---|
| none | 0 | 0 | 171 s |
| oracle | **7** (was 5) | 1 | **51 s** (was 109) |
| irrelevant | 0 | 1 | 187 s |

- New oracle solves:
  - squares of primes, 3.0 s;
  - primes among digit sums, 1.5 s.
- Several earlier solves got much faster: count primes, sum of digit sums and max digit sum now take 0.2 s each.
- **Still missing:**
  - **coprime with first:** a closure body of about 6 nodes inside an aggregate, `len(filter(gcd(x, head outer) = 1))`;
  - **running gcd:** a scan step `gcd(acc, x)`. Not yet diagnosed.
- **"any prime"** remains a boolean false fit.
- All 8 oracle uses are composition.

**Caveats.**
- These tasks were written by Claude around the oracle helpers. They are a mechanism check, not evidence of
  generalization or of autonomous acquisition.
- **The test suite was not re-run after these changes.** Frank asked to pause; run
  `tests/test_sigma2_synth.py` and `tests/test_sigma2.py` first next session. The synthetic set and the reference
  comparison (73.1) also need re-running.

**State at pause (2026-12-07 evening).**
- Committed locally; not pushed. A push needs Frank's OK.
- Kimi calls for independent CUMULUS evaluation material need Frank's OK, made in a fresh context without the oracle
  library, the acquisition material, the implementation or the development outcomes.
- **Next steps, in order:**
  1. re-run the tests and the earlier checks;
  2. diagnose running gcd and the closure-inside-aggregate miss;
  3. an acquisition stream (whole-solution retention against extracted abstractions; semantics preserved, usefulness
     across problems, generalization in unfamiliar compositions; all costs, including unused abstractions);
  4. independent evaluation material;
  5. the CUMULUS preregistration.

  Selective knowledge activation (MAC/FAC or the concept graph over Σ2 procedures) comes only after the acquisition
  baseline.
- **NEUROMORPH (other session):** NM-SIM-1b on the held-out left-side circuit was **refuted**. The biological circuit
  scored below the rewired controls and the abstract hashes (`explore/neuromorph`, commit `2469b63`, not pushed).
