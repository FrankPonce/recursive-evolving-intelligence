# ACQUIRE-1: acquiring the concepts REI lacks (design sketch, 2026-12-20)

**Status.** Research design sketch for CTX-2 Track N. **Update (CPS-FULL, 2026-12-20): acquisition mechanisms are deferred behind LANG-2 (section 3)** (Astra, 02:00 decisions: Track N targets knowledge acquisition
or composition, possibly as its own experiment). Not implemented, not preregistered. Every run described here is
development-only until Astra approves a confirmatory design. No living-lineage changes.

**Evidence base.**
- `experiments/MBX-A0-S0-diagnostics/ACQUIRE-1-EVIDENCE.md` (analyst-side, spent F and development);
- `RESULT.md` and `S1-READINESS.md` in the same directory;
- the results ledger rows ORACLE-1, LANG-1, STUDY-1, ADMIT-1, DEV-4, LIFE-1/2, CTX-1/1b;
- `docs/research/multihole-port-notes.md`.

## 1. The problem, in numbers

- On spent F, ACT left 206 binding tasks hidden-unsolved.
  - **183 lack at least one reference concept.**
  - Of the 99 that the task's own concepts recover (44 at the ordinary allowance, 55 with 4-16× search), **96 lack
    a concept**. Only 3 failed on access alone.
  - Development: 35 of 36.
- **Supplied concepts make tasks cheap:** a median of 27 % of the allowance.
- **Exposure has not produced acquisition:** 59 of the 99 are in returning families, where REI had worked on the
  family before.
- **Learning tasks fail for the same reason:** 18 of 38 unsolved F learning tasks (development 9 of 9) need only the
  concepts. Each such failure also removes a chance to acquire knowledge for later tasks.
- The rest of the unresolved block is mostly non-chain: 92 F tasks with zip, concat or other references. That is
  §6 (EXPR-1).
- ORACLE-1 (development) measured the same thing from the other side: supplying true concepts raised L3 from 39 to 98
  of 198. REI's library held every needed concept for only 55 of 198 L3 tasks.

## 2. How REI acquires knowledge today

- **Procedural memory** (`Rei.learn`, `context.store`): a *solved* task's whole program is stored with its
  dependencies, and recalled and activated (CTX) on later tasks.
- **Library** (`Rei.consolidate`, CTX branch): the top-K recurring subtrees (size ≥ 3) of *solved* programs in the
  context, ranked by recurrence × (size − 1), enter the context's vocabulary.

Nothing is acquired from a failed task. No concept is ever proposed that is not already a subtree of a solution REI
found. No entry is parameterized.

**What has been tried and failed**, and the lesson each leaves:

| experiment | result | lesson for ACQUIRE-1 |
|---|---|---|
| STUDY-1: revisit unresolved items with extended budgets | negative: 9 of 63 items found; concept acquisition unchanged; retained solutions crowded L3 | more time on the same failed task is not acquisition; retention must not crowd search |
| multihole pilot (Ex Nihilo): two-hole templates from solution compression | negative; hand-supplied generic binary primitives helped (+1.25) | "compression can only abstract what search already proposes" |
| ADMIT-1: probation / admission tiers | not adopted; probation cost within-family learning | gating by later use is slow; procedural memory transferred best |
| LIFE-1/2 | lifelong library caused negative transfer | per-context vocabularies and activation (CTX) are needed, and now exist |
| DEV-4: decompose-v2 | 0 solves from the stage, which runs last with about 3 s | a mechanism needs budget where it can act |
| LANG-1: 60 missed concepts | 4 reachable but not kept (extraction); 6 need more search; 9 expressible but unfound; 2 outside the language | at least three different causes; one mechanism will not cover all of them |

## 3. Which mechanism: decided by WHY concepts are missing

`acquirability.py` (custodian, minutes; run plan sent to the main session) splits every missing concept three ways:

| class | meaning | mechanism it calls for |
|---|---|---|
| never exposed | no earlier task of the family used it | **M1: invention during search** (subgoal concepts), or curriculum |
| exposed, never solved | earlier tasks used it, and REI failed them | **M1** (acquire from the failure), and **M4** learning-time allocation (S0 cascade) |
| exposed and solved, not retained | REI solved an earlier task that used it but kept nothing reproducing it | **M2: extraction / anti-unification** from REI's own solutions |

**Decision rule** (fixed now, before acquirability is read):
- The class holding the most missing-concept instances among the 99 recoverable F tasks picks the first mechanism.
- A second class with ≥ 25 % of instances gets a secondary arm in the development screen.
- Development counts are reported beside F and must agree in their leading class. Otherwise both mechanisms are
  screened.

**Outcome of the rule** (acquirability at 81cecbb, run by the custodian; `ACQUIRE-1-EVIDENCE.md` section 5):
- Leading class among the 99 recoverable F tasks: **exposed, never solved, 171 of 184 missing instances (93 %)**.
  Development agrees (56 of 81, 69 %). Never exposed: 2 (F), 0 (development).
- **First mechanism: M1** (acquisition from failed tasks), with M4 (learning-time allocation) as its search-side
  complement, decided by the S0 cascade.
- Second clause: exposed-and-solved is 6 % on F, below 25 %, so the rule does **not** add M2. In development it is
  31 %. Because the screen runs on development material, I recommend (outside the rule, for Astra to decide) M2 as a
  secondary screen arm if the budget allows; the rule itself is unchanged.
- **M1's form, from the refined split** (c2f1b0f): every unsolved exposure includes a failed task that used the concept
  alone (F 171 of 171 recoverable instances, development 56 of 56). Nothing was met only inside composites. So M1 is
  **concept search when a concept is presented**: making REI find the concept on the task that presents it, at
  learning time. Subgoal extraction from composite failures is dropped.
  - This merges with M4: how much and which search the presenting task gets.
  - STUDY-1's negative (extended time on unresolved items: 9 of 63 found, acquisition unchanged) says more time alone
    is not enough. M1 must change *what* search can find on those tasks.
  - **Concept-introduction audit** (244daae; `ACQUIRE-1-EVIDENCE.md` section 5): the concepts REI never held are
    dominated by element-level computation:
    - comprehensions: F 72 % vs 25 % of ever-held concepts;
    - filter clauses: 28 % vs 0;
    - conditionals, index use, `len` / `sum`.

    Ever-held concepts lean on slices, sorting and sets, which match REI's structural primitives. Constants do not
    separate the groups. This is hypothesis-generating (48 distinct F concepts).

**M1 made concrete: M1-E, element induction at presentation (in-language only).** After structural steps, `deduce`
can induce one element core:
- a one-constant body, plus one small-constant layer;
- a threshold, parity or modulus predicate;
- filter-then-map, with a fixed predicate family.

M1-E extends what presentation-time deduction can find, *within REI's current language*:
1. **more two-core compositions:** map then filter; filter-then-map with thresholds chosen from the data; two-layer
   bodies;
2. **conditional bodies:** `d_ifn(pred(x), body1(x), body2(x))` inside `h_map`, with predicates from `deduce`'s
   threshold, parity and modulus learners and bodies from its body grammar;
3. **index-dependent bodies and predicates** through `e_mapi` / `e_filteri`, where their semantics allow.

Whole-list statistics inside element bodies are outside the language (LANG-1). They belong with zipWith in a
separate language experiment.

M1-E runs inside the ordinary solve (charged to the allowance) as part of deduce. The found program is an ordinary
program, so `learn` and consolidation proceed unchanged. DEV-4's lesson applies: the stage must run where it has
budget (deduce runs first), not last.

**CPS result: M1-E as designed is not supported** (8bbc45e; `ACQUIRE-1-EVIDENCE.md` section 5).
- Its in-language extensions reach **4 of 36** never-held F concepts and 1 of 19 in development. Today's deduce reaches
  0 of 36 and 3 of 19.
- **31 of 36 never-held F concepts are found by nothing tested**, even presented alone.
- M1-E is therefore **not proposed for prototyping**. At most it is a small add-on (about 10 % of the never-held
  concepts).
- M1 stays the target class (concepts REI fails to find when presented), but its mechanism is open.
- The next diagnostic, CPS-FULL (`concept_screen_full.py`, run plan with the main session), runs REI's whole ordinary
  solve on the same tasks at 2 / 10 / 30 / 40 s. It decides between:
  1. **search reach or allocation:** REI's full search finds many at 10-40 s. M4 and native speed are then the levers;
     the cascade measures allocation during learning;
  2. **representation or abstraction:** nothing finds them. ACQUIRE-1 then needs a new way to form concepts (richer
     bodies, parameterized templates, LANG-style extensions), studied with LANG-1's method before any mechanism is
     built.

**CPS-FULL result: the fixed reading selects representation or abstraction** (Verda, 773817e; `ACQUIRE-1-EVIDENCE.md`
section 5).
- REI's whole ordinary solve, at up to 4× the allowance and from the family's own state, finds **2 of 36** never-held F
  concepts presented alone. With CPS, 29 of 36 are reached by nothing.
- Development diverges: 9 of 19 are found by 4×, and 11 of 19 are reached by anything.
- F is the independently authored material, so the decision follows F:
  - **no ACQUIRE-1 acquisition mechanism is prototyped now;**
  - **the next step is LANG-2** (`docs/research/lang-2-expressibility-proposal.md`): an expressibility study and,
    if it supports them, preregistered language additions. This merges CPS with EXPR-1's zipWith gap.
- ACQUIRE-1 returns once the language can express what F's concepts need. Then REI must still acquire them, and
  M1's question is asked again on that language.
- Development shows that allocation and context matter there (M4, the cascade). That stays a valid but separate lever.

**The screen as originally planned (kept for the record):**
- For each distinct concept REI never held, build its single-concept task (seeded visible inputs of curriculum
  shape, separate hidden inputs) and run, standalone:
  1. today's `deduce`;
  2. the probe-only M1-E extensions (1-3 above);
  3. a no-statistics control.
- Readings:
  - today's deduce solves the concept alone → the original failure was budget or allocation (M4, the cascade);
  - only an M1-E extension solves it → M1-E's expected reach;
  - neither → more search or new language.

This replicates LANG-1's audit, automated, on the concepts that matter here.

## 4. Candidate mechanisms

### M1: subgoal concepts from failed learning tasks (concept invention)

**What.** When a learning task fails, REI's own search has still produced intermediate targets:
- deduce's intermediate values (`deduce.candidates_for(mids, outs)`: chain states between input and output);
- the backward witnesses' intermediate outputs (Genesis's backward search inverts a final step);
- decompose-v1's sub-specifications.

Each intermediate target defines a *subgoal task* (visible inputs → intermediate values) whose solution is a
candidate concept even though the full task failed. M1:
1. collects subgoal specifications during the failed solve, on visible cases only;
2. solves the most promising ones in a bounded acquisition step;
3. keeps a solution as a context-local concept if it is probe-consistent (REI's own probes; `admission.probes`)
   and not behaviorally redundant with existing entries.

**Why it might work.**
- It addresses exactly the "exposed, never solved" class and part of "never exposed": a concept can be acquired
  where it is first needed.
- Supplied concepts make tasks cheap (27 % of the allowance), so a concept acquired on the first failure pays off
  on the returning tasks that fail today.

**Risks.**
- Spurious subgoals: an intermediate target that fits the visible cases by accident becomes a wrong concept.
- Crowding (STUDY-1, ADMIT-1).
- Charged compute.

**Controls.**
- A subgoal concept enters the context vocabulary, never the global one.
- It is activated by CTX's ordinary relevance, not forced.
- Its acquisition step is charged to the same deterministic budget, or to a separately accounted study budget with
  a compute-matched inline arm (§5).

### M2: extraction with anti-unification and parameters (library learning from REI's own solutions)

**What.** Today's consolidation keeps whole recurring subtrees. M2 adds:
1. **constant parameterization:** subtrees that differ only in integer constants become one entry with a parameter
   (`filter(x > θ)`, `map(x mod k)`), as a REI-side named parameterized operator, with the kernel unchanged
   (multihole notes, implication 2; untested so far);
2. **anti-unification of near-miss programs:** two of REI's solutions whose trees share a skeleton with one differing
   subterm become a template with one hole, a port of `binary_templates` with provenance;
3. **extraction from visible-fit programs** of tasks REI solved, at the level of their internal subterms, with a
   probe-consistency gate.

**Why.**
- It addresses "exposed and solved, not retained", and LANG-1's "4 reachable but not kept".
- Constant parameterization targets the variation that F-style families use (thresholds, offsets, moduli), which
  the Ex Nihilo pilot never tested.

**Risks.**
- The pilot's negative result: templates were "mostly pair-packaging".
- Parameter search cost at use time.

### M3: curriculum-driven study

**What.** From a failed task, generate easier related tasks REI can solve: restrictions of the visible cases, or
subgoal specifications as in M1. Study them in a bounded study phase.

**Priority: low.**
- M4A (self-generated education) and STUDY-1 were negative.
- M3 overlaps M1 and is harder to keep honest about compute.

### M4: learning-time allocation (pending the S0 cascade)

- DECOMPOSE at 1× equals FIXED at 4× on static S0.
- The cascade's DECOMPL − FIXED (learning under DECOMPOSE) measures whether allocation alone changes acquisition.
- If positive, M4 is a schedule change (validated as a fixed schedule; S1-READINESS) that combines with M1 or M2.
  It is not an ACQUIRE-1 mechanism by itself.

### Composition and expressibility (§6)

- If EXPR-1 shows that concat-shaped references are expressible but never proposed, a structural search extension
  is a cheap composition arm: explicit two-branch templates B(a(x), b(x)) over activated concepts.
- If EXPR-1 shows a zipWith or map-with-statistic gap, a language extension is the corresponding arm, with the same
  evaluation rules.
- Neither is acquisition. Both compete for the same development budget and are ranked by the size of their block.

## 5. What can be measured on development material first

All on fresh development streams (the CTX-1 S-family generator with new seeds, or new development families), native2,
current deterministic accounting (v7 once landed), never sealed material.

1. **Mechanism level** (custodian-side, analyst matching):
   - reference concepts acquired per session (present and probe-supported, at the pre-task states of later tasks);
   - the acquirability classes before and after the mechanism;
   - acquired concepts that later hidden-valid solves call (direct or transitive), split by hidden validity of those
     solves (successful vs incorrectly generalized reuse).
2. **Capability (primary, the owner's priority):** hidden-valid solves on exams (cold starts, eval L3 on returning and
   new families, controls), per stream and per family.
3. **Compute:** every unit charged.
   - Mechanisms that act inside the solve are charged to the same per-task allowance.
   - Mechanisms that act after it (an acquisition step) report units separately and are compared with a
     compute-matched inline arm, as in STUDY-1's design.
4. **Harm:**
   - controls;
   - wrong generalizations;
   - activation-set composition (crowding: share of activation slots held by acquired concepts that are never used);
   - library size per context.

**Development screen go-criteria** (for proposing a confirmatory run, not for adoption):
- capability: mechanism − P ≥ +3 exam solves over 4 streams, with no stream negative by more than 1;
- controls not lower;
- the mechanism-level effect is present (acquired concepts are reused by hidden-valid solves);
- the compute-matched arm does not explain the gain.

## 6. EXPR-1: analyst-side expressibility probe

**Results** (custodian run from c2f1b0f; `ACQUIRE-1-EVIDENCE.md` section 5b). Of 98 unresolved F tasks:
- 22 are expressible now, a search failure (concat 8, other 11, chain 3; all kernel-confirmed);
- 24 are expressible only with zipWith, a demonstrated language gap (`ZIPWITH-GAP.md`);
- 52 are not found in the bounded spaces (23 of them use integer constants, which the probe's vocabulary lacks).

Development: 2 / 5 / 9.

**Consequences.**
- A zipWith addition is a language change. It gets its own preregistered experiment and is never folded into
  ACQUIRE-1.
- The 22 search failures motivate a structural two-branch search arm, ranked against M1 by block size: 22 tasks vs
  the 99 knowledge-recoverable ones.

The design follows.


`experiments/MBX-A0-S0-diagnostics/expressibility.py` (custodian, local, about 2 s per task).

For every unresolved non-chain task (F 92, development 11), three parts:
- **A, construct audit:** the reference program's syntactic constructs (names only).
- **B, bounded existence in REI's current language.**
  - Vocabulary: the task's concepts as injected operators (as analyst.py), REI's unary list operators, and concat /
    zip / intersect.
  - Terms: chains of length ≤ 3, and two-branch terms v(B(a, b)) with arms of length ≤ 2 and v the identity or one
    unary operator.
  - Chains are deduplicated on visible and hidden inputs together, so no hidden-valid variant is lost.
  - Hidden-valid hits are confirmed by the kernel's own execute.
- **C, the same spaces with counterfactual extensions** (probe-only functions, nothing added to REI):
  - zipWith over two derived lists (add, subtract, multiply, max, min, absolute difference, equality, floor division,
    modulo);
  - map with a whole-list statistic (the same ops × sum, max, min, length, first, last).

**Readings.**
- **Expressible now:** a search failure. Two-branch structures are never proposed: the multihole lesson.
- **Expressible with zipWith or map-with-statistic:** a constructive demonstration of a language gap.
- **Not found:** the construct audit describes what is missing. No limit is claimed.

**Self-check.** Each reading is produced by a fake reference built to produce it, and current-language hits are
kernel-confirmed. The end-to-end plumbing was also tested on two real F captures with fake concepts.

**Why it matters for ACQUIRE-1.** REI's context has concat, zip (pairs) and intersect as two-list combinators. No
operator combines two computed lists element-wise: `h_map` is number→number, and `e_mapi` / `e_mapw` see one list.
If most zip-shaped references (50 of the 92) need zipWith, no amount of acquisition reaches them. A language arm
would then come before or beside ACQUIRE-1.

## 7. Comparison with historical ACT

- **Baseline:** the historical P arm (LOCAL+MEM+ACT), run unchanged on the same streams and code version, with the
  same accounting, exams and seeds. The mechanism arm is P plus the mechanism, identical otherwise. The ACT activation
  rule is never replaced: acquired concepts compete for activation like any memory.
- **Compute control:** P with each learning task's allowance raised by the mechanism's realized extra units (as the
  cascade's FIXEDM). For an after-solve acquisition step: P at an allowance equal to (10 s × tasks + acquisition
  units) / tasks.
- **Schedule:** if DECOMPOSE is validated as the fixed schedule first, both arms use it.
- **Ceiling (reporting only):** injected-concept results (K_TASK at 1×: 43 of 206 F; at 16×: 105).

## 8. Preregistration outlines

**ACQ-DEV (exploratory development screen).**
- Arms:
  - P;
  - P + M_first (the mechanism chosen by §3's rule);
  - P + M_second (if §3 calls for it);
  - the compute-matched P.
- Material: 4 fresh development streams × 8 sessions.
- Endpoints: §5. Go-criteria: §5.
- Integrity:
  - exact determinism across process histories (Gate-0 style) for every arm;
  - zero allowance overshoot;
  - acquisition compute fully charged and reported.
- Output: a development RESULT and, if go, the confirmatory draft.

**ACQ-CONF (confirmatory, on CTX-2's sealed G0-G11, after Astra's approval).**
- **Primary hypothesis:** the mechanism raises hidden-valid exam solves (cold + eval L3 + controls) over P.
  Threshold and family rule are fixed in advance (for example ≥ 8 of 12 families positive, with a minimum total
  difference set from ACQ-DEV's variance).
- **Secondary:**
  - returning vs new families;
  - acquired-concept reuse;
  - compute-matched comparison;
  - wrong generalizations.
- **Harms (stop rules):**
  - controls lower by more than 1 per stream;
  - wrong generalizations up by more than 1 per stream;
  - any integrity failure.
- **Frozen before material is opened:** code commit, accounting version, seeds and the analysis script.
- **Material:** the custodian holds G0-G11, and implementation sessions never see them. Track R's replication runs
  separately, and ACQ-CONF never reuses its streams.

## 9. Order of work

1. **Custodian runs** (minutes, local): `acquirability.py` and `expressibility.py` on F and development.
2. **Mechanism choice** by §3's rule. EXPR-1 decides whether a composition or language arm joins the screen.
3. **Isolated prototype** of the chosen mechanism (`rei/acquire/`, off by default, unit-tested, no living-lineage
   change), with a short local smoke.
4. **ACQ-DEV on Verda** (a run plan to the main session; the owner launches).
5. **Astra's review**, then the ACQ-CONF preregistration.

## 10. Failure modes to watch

- **Acquisition that crowds search** (STUDY-1, ADMIT-1, LIFE-1): measured by activation-slot composition; contained
  by context-local vocabularies and CTX activation.
- **Spurious concepts from visible-only evidence:** probe consistency at entry; reuse split by hidden validity at
  analysis.
- **Compute confound:** every unit charged; compute-matched arm.
- **Authored-concept bias:** the analyst's matching measures *the authors'* concepts. REI may acquire a different but
  equally useful decomposition. So the primary endpoint is solves, never concept matches.
- **Overfitting to spent F:** F informs the choice of mechanism only. Development material screens it, and sealed G
  confirms it.
