# ACQUIRE-1 evidence summary (2026-12-20; LABELLED DIAGNOSTIC)

**Purpose.** CTX-2 Track N now targets knowledge acquisition or composition, possibly as its own experiment,
ACQUIRE-1 (Astra, 02:00 decisions). This summary collects what the A0, analyst and S0 diagnostics say about which
acquisition mechanism to test. It is evidence for a design decision, not a result.

**Data.**
- The analyst-side diagnostic on the binding A0 tasks that ACT left hidden-unsolved: development 52, spent F 206
  (`RESULT.md`, `results/analyst/`).
- Counts below come from the custodian's per-task records (counts only).
- "Concept" means a reference concept from the family authors, matched behaviorally (finite matching, not proven
  equivalence).

## 1. REI fails mostly because it lacks concepts

| quantity | development | F |
|---|---|---|
| ACT-unsolved binding tasks | 52 | 206 |
| reference concept instances (one per concept per task) | 127 | 496 |
| of these, held by REI at the pre-task state | 14 (11 %) | 98 (20 %) |
| tasks lacking at least one reference concept | 46 | 183 |
| **knowledge-recoverable tasks** (the task's own concepts injected solve it, at 1× or with 4-16×) | 36 | 99 |
| of these, lacking at least one concept | **35** | **96** |
| of these, every concept held (pure access failure) | 1 | 3 |
| number of missing concepts in recoverable tasks: 1 / 2 / 3 / 4 | 4 / 16 / 15 / 0 | 36 / 33 / 26 / 1 |

**Correction to an earlier reading.** The coverage funnel (F: present 98, searchable 52, selected 29, used 3)
does not show a second lever of "held but unreachable" knowledge:
- Its counts are concept instances, and only over failed tasks, so "used" is low by construction.
- At the task level, only 3 of 99 recoverable F tasks had all their concepts and failed on access alone.

## 2. Supplied concepts make the tasks cheap

- In the knowledge-access tasks, the injected concepts solve the task at a **median of 27 % of the ordinary
  allowance**: development and F alike; F maximum 100 %.
- The combined class (55 F tasks) needs the concepts *and* 4-16× more search. It is deeper (mean reference depth 2.9 vs
  1.9) and sits mostly on eval L3 and cold starts.

## 3. Where the recoverable failures are

| cell (F) | ACT-unsolved | knowledge at 1× | knowledge + 4-16× | K_TASK at 16× solves | unresolved |
|---|---|---|---|---|---|
| learning L1-L2 | 38 | 18 | 2 | 21 | 17 |
| cold starts | 57 | 14 | 15 | 30 | 27 |
| eval L3 (new families) | 46 | 6 | 19 | 25 | 21 |
| eval L3 (returning families) | 48 | 5 | 19 | 24 | 24 |
| controls | 17 | 1 | 0 | 5 | 9 |

Development: all 9 unsolved learning tasks solve at 1× once their concepts are supplied.

- **Learning-task failures are lost acquisition opportunities.** Half the unsolved F learning tasks (18 of 38), and
  every development one, need only the concepts. Each failure there also removes a chance to acquire what later tasks
  need.
- **Exposure did not produce acquisition.** 59 of the 99 recoverable F tasks (development: 21 of 36) are in
  *returning* families. REI had worked on the family in an earlier session and still lacked the concept. That share
  matches returning families' share of all failures (131 of 206), so earlier exposure did not reduce the missing-concept
  rate.

## 4. What this means for ACQUIRE-1 (mapped to Astra's mechanisms)

| mechanism | evidence | verdict |
|---|---|---|
| **concept acquisition** | 96 of 206 F failures need concepts REI lacks, and supplying them recovers the task; 93 % of those missing instances appeared only in tasks REI failed (section 5) | **primary target: acquisition from failures** |
| search during acquisition (allocation) | 55 F tasks need concepts and more search; the missing concepts sit in tasks REI fails (section 5); S0: DECOMPOSE = 4× at 1×; the cascade's DECOMPL arm tests whether it changes acquisition | **complement to acquisition from failures; pending the cascade** |
| making held knowledge reachable | 3 of 99 recoverable tasks | not a lever on this material |
| multi-hole abstraction / anti-unification (extraction from solved tasks) | exposed_solved: 6 % of recoverable F missing instances, 31 % in development (section 5); 8 held concepts fail probes | **secondary** (development-relevant) |
| compositional synthesis with held concepts | 1 unresolved chain task with every concept held | weak |
| hypothesis discrimination | 8 tasks with a visible fit that fails the hidden cases | secondary |
| expressibility | EXPR-1 on 98 unresolved F tasks: 46 expressible now (22 directly, 24 via `e_mapn ∘ zip` after the correction), 52 not found in the bounded spaces (section 5b); CLASSIFY-V: at least 9 of the 29 untouched concepts kernel-verified expressible (section 5e) | **mostly search, not language**; kernel resource caps are a new candidate limit |

**Which acquisition mechanism** depends on *why* the concepts were missing. Three cases need different interventions:
1. **Never exposed:** no earlier task of the family used the concept. Experience could not teach it, so the fix is
   invention during search, transfer, or the curriculum.
2. **Exposed, but REI failed those tasks:** acquisition is blocked by search during learning. Interventions are
   learning-time search allocation (the S0 cascade, DECOMPL) or concept proposal from partial or visible-fit programs.
3. **Exposed and solved, but not retained:** REI solved an earlier task that used the concept, yet kept nothing
   reproducing it. The fix is library extraction from REI's own solutions: subprogram abstraction, anti-unification,
   consolidation.

Section 5 separates them: case 2 dominates.

## 5. Why the concepts were missing: `acquirability.py` (run by the custodian at 81cecbb)

**Integrity.** Self-check passed; 0 errors; `present_mismatch_vs_analyst` 0 on F (206 tasks) and development (52), so
the held/missing split reproduces the analyst's coverage exactly. "Exposed" means an earlier task of the same family in
the same trajectory used the concept; "solved" means the trunk solved that task hidden-valid (its own recorded row).

**Missing-concept instances, by earlier exposure:**

| class | F, all 206 | F, 99 recoverable | development, all 52 | development, 36 recoverable |
|---|---|---|---|---|
| exposed only in tasks REI failed (`exposed_unsolved`) | 355 | **171 (93 %)** | 76 | **56 (69 %)** |
| in an earlier task REI solved, nothing retained (`exposed_solved`) | 41 | 11 (6 %) | 37 | 25 (31 %) |
| never exposed | 2 | 2 (1 %) | 0 | 0 |
| (held: present at the pre-task state) | 98 | 58 | 14 | 12 |

Tasks (non-exclusive "any" counts): F 175 tasks have some `exposed_unsolved` concept and 34 some `exposed_solved`
concept; development 42 and 34. The task-level category "some missing concept was in an earlier solved task" (34 of 52
in development) is an any-one count and overstates the extraction share: by instances, development's leading class is
also `exposed_unsolved`.

By cell (F instances, unsolved / solved): cold 94 / 12, eval L3 new 109 / 9, eval L3 returning 108 / 18, learning
L1-L2 44 / 2, controls 0 / 0. Returning families 219 / 31, new 136 / 10.

**Reading.**
- **Almost nothing is "never exposed"** (2 of 398 F instances): the curriculum does present the concepts REI lacks.
- **The dominant gap is failing the tasks where the concept appears** (F 93 %, development 69 % of recoverable
  instances). REI does not acquire a concept because it never solves a task containing it, and today's acquisition
  only learns from solved tasks. This is the M1 / M4 class (`docs/research/acquire-1-proposal.md` section 3):
  acquisition from failures, and learning-time search allocation. It makes the S0 cascade (DECOMPL, ORACLE) directly
  relevant.
- **Extraction from solved tasks is secondary but real in development** (31 %; F 6 %): REI solved an earlier task that
  used the concept and kept nothing reproducing it. This is the M2 class (extraction / anti-unification).
- **Best earlier opportunity** (refined run from c2f1b0f; instances):

  | missing concept's best earlier opportunity | F, all | F, recoverable | development, all | development, recoverable |
  |---|---|---|---|---|
  | REI failed an earlier task that used the concept **alone** | 355 | **171** | 76 | **56** |
  | met only inside composite tasks, all failed | 0 | 0 | 0 | 0 |
  | REI solved an earlier task that used the concept alone, and kept nothing reproducing it | 33 | 10 | 18 | 11 |
  | REI solved only composite tasks that used it | 8 | 1 | 19 | 14 |

  - **Every unsolved exposure includes a single-concept task that REI failed** (F 355 of 355, development 76 of 76).
    "Alone" means the task's reference used that concept and no other, in any phase: the label does not say whether
    it was a learning task or an exam. REI fails the concept even when it is presented by itself.
  - So ACQUIRE-1's main problem is **finding a concept when it is presented**, not extracting it from composites:
    subgoal extraction from composite failures has nothing to work on here (0 instances).
  - Retention failures split two ways:
    - a single-concept task solved but nothing retained reproduces the concept: F 33, development 18. REI's solution
      generalized differently from the authors' concept, or was not kept;
    - only composite tasks solved: F 8, development 19. This is the anti-unification / extraction case.

- **Concept-introduction audit** (re-run from 244daae; constructs of the authors' concept definitions, distinct
  concepts, share with the construct; population: concepts used by ACT-unsolved tasks):

  | construct | F never held (36) | F ever held (12) | development never held (19) | development ever held (5) |
  |---|---|---|---|---|
  | comprehension (element-wise body) | **0.72** | 0.25 | **0.79** | 0.40 |
  | arithmetic element body | 0.39 | 0.25 | **0.63** | 0.20 |
  | filter clause | **0.28** | 0 | 0.16 | 0.20 |
  | `len` / `sum` | 0.28 / 0.17 | 0.08 / 0 | 0.16 / 0.05 | 0.20 / 0.20 |
  | conditional (statement / element) | 0.17 / 0.11 | 0 / 0 | 0 / 0.05 | 0 / 0 |
  | index iteration (`range`) / element indexing | 0.17 / 0.14 | 0.08 / 0 | 0.11 / 0 | 0.20 / 0.20 |
  | whole-list statistic inside an element body | 0.11 | 0.08 | 0.21 | 0.20 |
  | integer literal other than 0/1 | 0.69 | 0.58 | 0.63 | 0.40 |
  | slice | 0.42 | **0.67** | 0.58 | **0.80** |
  | `sorted` / `set` | 0.06 / 0 | **0.33 / 0.25** | 0.11 / 0.05 | 0.40 / 0.20 |

  - **Reading (hypothesis-generating: 48 and 24 distinct concepts; syntax is not REI difficulty).** REI acquires the
    concepts that map onto its structural primitives: slices, sorting and sets (`d_tail`, `d_init`, `sort`,
    `unique`). It misses the concepts defined by element-level computation, which `deduce` cannot induce:
    - element-wise bodies combined with a filter;
    - conditional bodies;
    - bodies that depend on the index or on list statistics.

    Constants alone do not separate the groups (0.69 vs 0.58).
  - **This matches `deduce`'s grammar** (`rei/deduce.py`). After a chain of structural steps it induces one core:
    - an element body with one constant (x ± c, c − x, x · c, x mod c, x div c, |x|, x², plus one small-constant
      layer);
    - a threshold, parity or modulus predicate;
    - filter-then-map, with a fixed predicate family.

    So map-then-filter, conditional bodies, index-dependent bodies and deeper bodies are outside what
    presentation-time deduction can find. The first two are expressible in REI's language (`h_map` then `h_filter`;
    `d_ifn` inside `h_map`). Index-dependent bodies partly are (`e_mapi`, `e_filteri`). Bodies that use whole-list
    statistics are not (LANG-1).

- **Concept-presentation screen, CPS** (`concept_screen.py`, custodian run from 8bbc45e; 0 errors; all 48 F and 24
  development concepts matched).
  - Setup: each distinct concept gets a single-concept task (8 seeded visible inputs, 12 hidden). It is tried with
    today's `deduce` (2 s and 8 s wall) and with the probe-only M1-E extensions:
    - E1 map-then-filter;
    - E2 data thresholds;
    - E3 conditional bodies;
    - E4 two-layer bodies;
    - E5 index bodies;
    - S, a statistics control outside REI's language.
  - This is a wall-clock screen, not a budgeted run.

  | concepts (hidden-valid) | today's deduce | only an M1-E extension | only statistics (outside the language) | nothing tested |
  |---|---|---|---|---|
  | F, never held (36) | 0 | 4 (E3 2, E4 2) | 1 | **31** |
  | F, ever held (12) | 8 (4 only at 8 s) | 0 | 0 | 4 |
  | development, never held (19) | 3 | 1 | 1 | **14** |
  | development, ever held (5) | 3 (2 only at 8 s) | 0 | 1 | 1 |

  - **The result is negative for M1-E as designed.** Its extensions reach 4 of 36 never-held F concepts (11 %) and 1 of
    19 in development. 31 of 36 never-held F concepts are found by nothing tested, even when presented alone.
  - **The screen is valid on the held side.** Today's deduce finds 8 of 12 ever-held F concepts presented alone. Half
    of those need 8 s; inside an ordinary solve, deduce gets about 2 s (its 0.2 share of 10 s).
  - **Three development concepts that REI never held are found by today's deduce alone at 2 s.** Their in-trajectory
    failure came from the solving context (inputs, library steps, budget split), not deduce's grammar.
  - **Not yet tested:** REI's full solver (bidir and REI-best, as well as deduce) on these tasks. The 4 ever-held F
    concepts the screen misses were acquired some other way, so deduce is not the whole story. `concept_screen_full.py`
    (CPS-FULL) adds the full ordinary solve at 2 / 10 / 30 / 40 s from a real captured state of the same family:
    - if REI's whole search finds many of the 31 at 10-40 s, the lever is learning-time allocation or search reach
      (M4, native speed);
    - if not, it is representation or abstraction beyond the current search.

- **CPS-FULL: REI's whole ordinary solver** (`concept_screen_full.py`, Verda from 773817e, native2).
  - Setup: base = the earliest capture of the same family; tasks byte-identical to CPS's; deduce, bidir and REI-best
    with deterministic accounting; hidden cases judged uncharged.
  - Integrity: 0 errors, 0 contaminated branches, all concepts matched.

  | concepts, hidden-valid by allowance | 0.2× (2 s) | 1× (10 s) | 3× (30 s) | 4× (40 s) | of the concepts CPS found nothing for: found by 4× |
  |---|---|---|---|---|---|
  | F, never held (36) | 0 | 1 | 2 | 2 | 2 of 31 |
  | F, ever held (12) | 7 | 9 | 10 | 10 | 2 of 4 |
  | development, never held (19) | 2 | 7 | 9 | 9 | 6 of 14 |
  | development, ever held (5) | 4 | 4 | 4 | 4 | 1 of 1 |

  - **Reading applied as fixed in advance (the proposal's section 3):**
    - **F, the independently authored material that matters for confirmation:** REI's whole search finds 2 of 36
      never-held concepts even at 4× the allowance, when each is presented alone, from the family's own state.
      Counting CPS as well, 7 of 36 are reached by anything and **29 of 36 by nothing**. The lever is
      **representation or abstraction**, not search reach or allocation. A LANG-1-style study comes before any
      ACQUIRE-1 mechanism.
    - **Development diverges:** whole search recovers 9 of 19 never-held concepts by 4× (7 already at 1×). Counting
      CPS, 11 of 19 are reached and 8 by nothing. On development, allocation and context explain about half. The
      development families are easier than F in this respect, so development cannot stand in for F when screening
      acquisition mechanisms.
    - **The held side validates the method:** 10 of 12 ever-held F concepts are found, 7 already at 0.2×.
  - **A caveat that favors the negative reading:** the presentation tasks here have 8 seeded visible cases from the
    family's earliest state. They are at least as easy as the curriculum's own presentation, so F's 29 are not an
    artifact of a harder setup.
  - **What the 29 untouched F concepts contain** (construct audit, joined by digest; shares):
    - comprehension 0.69, integer literals 0.69, slice 0.45, **filter clause 0.34**, **`len` 0.31**, arithmetic body
      0.31, **loop statement 0.24**, **`sum` 0.21**, **statement conditional 0.21**, **element indexing / `range`
      0.17**, **zip 0.14**, whole-list statistic in an element body 0.10.
    - 25 of 29 involve at least one of: filter predicates, conditionals, index use, list statistics, zip, or loops with
      state.
    - Most frequent combinations: filter + statistic (5), zip (4), conditional + index + loop + statistic (3),
      filter alone (3).
    - The design consequences are in `docs/research/lang-2-expressibility-proposal.md`.

## 5b. EXPR-1: expressibility of the unresolved tasks (run by the custodian from c2f1b0f / da1490a)

> **Correction (after CLASSIFY-V).** The "expressible only with zipWith" reading below is wrong for REI's full
> language. REI-best's stage has the typed row operators, and `e_mapn(body([u, v]), zip(a, b))` combines two lists
> element-wise (kernel-verified). EXPR-1 installed only the base solver context. **The 24 zipWith tasks are
> expressible now: a search / composition failure, not a language gap** (`ZIPWITH-GAP.md`, retracted).

Self-check passed; 0 errors. All current-language hits were confirmed by the kernel's own execute (F 22 of 22,
development 2 of 2).

| reading | F (98 unresolved) | by reference shape (F) | development (16) |
|---|---|---|---|
| **expressible now** (a program exists in REI's language with the task's concepts): search failure | **22** | concat 8, other 11, chain 3 | 2 |
| **expressible only with zipWith** (counterfactual element-wise combinator): language gap | **24** | all zip-shaped | 5 |
| expressible only with map-with-statistic | 0 as primary reading | | 0 |
| not found in the bounded spaces | 52 | zip 26, other 19, concat 4, chain 3 | 9 |

- **The zipWith gap is demonstrated constructively** on 24 F tasks (development 5). The combinator ops that worked
  were add 14, subtract 6, max 3, min 2 and absolute difference 2 (some tasks admit more than one). REI's language
  has concat, zip (which makes pairs) and intersect, but no operator combines two computed lists element by element.
  See `ZIPWITH-GAP.md`.
- **22 tasks are a pure search failure:** a correct program exists in REI's current language using the task's own
  concepts, mostly concat-shaped or other two-branch forms. Search does not propose two-branch structures, the
  multihole pilot's lesson. A structural search extension (explicit B(a(x), b(x)) templates over activated concepts)
  is a composition arm, not acquisition.
- **"Not found" is not a limit.** The probe's vocabulary has no integer constants, and 23 of the 52 not-found F
  tasks use integer literals other than 0/1. Other constructs there: list concatenation 18, slicing 13, whole-list
  statistics in element bodies 3. They need parameterized constants or larger terms, not necessarily new language.
- Development matches the pattern, smaller: zipWith 5, search 2, not found 9 (5 of them chain-shaped).

## 5c. EXPR-2: concept-level expressibility (Verda from c80127d; LANG-2 step 0)

> **Affected by incomplete operator installation (CAPABILITY-0).** EXPR-2's "current language" vocabulary was the base
> stage only. Its 3 F "A1 only" readings are expressible in REI-best's stage via `e_mapn ∘ zip`, but, per CAPABILITY-0,
> not storable. Its "none" readings were already uninformative (calibration failure).

0 errors; all concepts matched. The tasks are those of CPS. Bounded existence searches cover the current language
(map, filter, filter-map, map-filter, conditional, `e_mapi` / `e_filteri`, `e_mapw` / `e_filterw`, scan) against
counterfactual A1 (zipWith) and A2 (statistic broadcast).

| concepts | none | expressible now | A1 only | A2 only |
|---|---|---|---|---|
| F, never held (36) | 29 | 3 (filter, window filter, conditional) | 3 | 1 |
| F, of these the 29 reached by nothing (CPS / CPS-FULL) | **23** | 3 | 3 | 0 |
| F, ever held (12) | **7** | 3 | 2 | 0 |
| development, never held (19) | 11 | 3 | 4 | 1 |
| development, the 8 reached by nothing | 4 | 2 | 2 | 0 |

- **Calibration failure: "none" is not informative.** EXPR-2 finds programs for only 5 of the 12 ever-held F
  concepts, yet REI's own full solver finds 10 of 12 (CPS-FULL). The bounded spaces (bodies up to 5-7 nodes, one
  structural pre-step) miss concepts that REI demonstrably reaches. So the 23 "none" among the untouched F concepts
  cannot be read as "beyond the language".
- **What it does establish:**
  - 3 of the 29 untouched F concepts are expressible now, by small programs that REI's search did not find: an
    induction gap (LANG-2b);
  - 3 need zipWith (A1).
  - A2 (statistic broadcast) alone covers 1 of 36 never-held F concepts at concept level. That tempers the case for
    A2, although statistics appear in 14 of the 29 untouched concepts' definitions, so they may co-occur with other
    missing constructs.
- **Next:** a blind hand classification (`CLASSIFY-BRIEF.md`). A custodian-side classifier labels every F concept with
  a fixed construct taxonomy and an expressibility judgement against REI's operator inventory. It reads the code;
  labels and counts only come back. The ever-held concepts are its calibration set.

## 5d. CLASSIFY: blind hand classification of the F concepts (custodian, cba6d75)

> **Affected by incomplete operator information.** The brief's §3 (as run) stated that combining two lists element-wise
> was unavailable. It is available, in REI-best's stage. "with_A1" answers (none occurred) would mean expressible. The
> "no" and "uncertain" concepts are being re-classified with the corrected §3 (custodian).
>
> **Reassessment done** (custodian; `reassess_summary_F.json`, counts only). Two fresh classifiers ran with the
> corrected §3 on the 11 concepts previously "no" (9) or "uncertain" (2). Agreement 11 / 11.
> - New readings: no 10, with_other 1.
> - Transitions: no → no 9, uncertain → no 1, uncertain → with_other 1.
> - **None becomes expressible with REI-best's operators.** The not-expressible set (about 10) is robust to the brief
>   error and belongs to LANG-3 (long-term research).

**Status: verified** against `classify_summary_F.json`, `aggregate3.log` and `classify_ops_size_F.json` (counts only,
copied by the custodian to `D:\Repos\rei-build\classify\`).

**Method** (`CLASSIFY-BRIEF.md`):
- two fresh classifier subagents, then a tiebreak run on the 9 ids where they disagreed;
- all 48 F concepts, shuffled and blind to group and diagnostics;
- fixed taxonomy; expressibility judged against REI's verbatim operator inventory;
- labels and counts only reach the implementation sessions.

**Integrity:** fake self-check passed (10/10 expressibility, 0 invalid). Agreement between the first two runs: primary
45/48, expressibility 41/48. 0 invalid records.

**Calibration passes:** all 12 ever-held concepts were classified expressible ("no": 0 of 12). EXPR-2's automated search
failed this same check.

| concepts | expressible now | not expressible (even with A1 / A2) | only with A2 | only with A1 | uncertain |
|---|---|---|---|---|---|
| F, never held (36) | 21 | 9 | 4 | 0 | 2 |
| F, the 29 reached by nothing (CPS / CPS-FULL) | **15** | **9** | 3 | 0 | 2 |

Primary construct of the 29:

| construct | count |
|---|---|
| WINDOW | 5 |
| MULTI_PASS | 5 |
| STAT_IN_ELEM | 4 |
| INDEX_BEYOND | 3 |
| FILTER_PRED | 3 |
| SORT_KEY | 2 |
| INDEX_SIMPLE | 2 |
| MAP_ARITH, STRUCTURAL, GROUP_RUNS, SCAN_SMALL, COND_ELEM | 1 each |

**Reading** (the LANG-2 doc's reading, fixed before the run: mostly "current" → LANG-2b first; mostly A1/A2 → those
additions get a screen; otherwise characterize):
- **About half the untouched F concepts (15 of 29) are expressible in REI's language today,** mostly through operators
  REI already has: neighbour windows, index-aware operators, filters. REI's search does not find them even presented
  alone at 4× the allowance. **The larger lever is LANG-2b**: constructing bodies for existing higher-order operators.
  It is a search and induction gap, not a language gap.
- **9 of 29 need constructs outside REI's language even with A1 and A2.** By primary label these are likely
  multi-pass and position-beyond-index patterns: an element compared with the others, positions relative to the
  length. They are long-term language research, not a near-term addition. Characterizing them by operator names
  waits for the summary's `rei_ops` / note counts.
- **Statistic broadcast (A2) adds 3 of 29** (4 of 36 never-held). That is real but small.
- **Reconciling zipWith (A1).** At concept level no F concept needs A1: each concept is a function of one list. EXPR-1's
  24 zip tasks are *task-level compositions* that combine two concepts' outputs element-wise. A1 is therefore a
  **composition** gap for multi-concept tasks, not an acquisition gap.
  - EXPR-2's 3 "A1 only" concept readings came from pairing a concept's input with a pre-stepped copy of itself (for
    example a reversed copy). The cross-tab confirms that the classifiers judged all 3 expressible without A1.
- **Cross-tab with EXPR-2** (the 29): classifier yes / EXPR-2 none 9, yes / current 3, yes / A1-only 3; no / none 9;
  A2 / none 3; uncertain / none 2. So 9 concepts are expressible beyond EXPR-2's bounded spaces.
- **What the 15 expressible-now concepts would use** (operators named by any run): `e_mapw` 5, `h_filter` 5, `d_init` 4,
  `e_mapi` 3, `h_map` 3, `reverse` / `concat` / `e_filterw` / `d_ifn` 2 each, and single uses of `adjacent`,
  `d_every2`, `d_tail`, `e_filteri`, `e_scan2`, `e_scan2h`, `d_snoc`, `length` and `delta`.
  - **Estimated sizes:** 6, 7, 8 ×5, 10 ×3, 11, 12, 15, 18, 22 nodes (median 10). That is beyond deduce's induction
    families (one core, one-constant bodies, no window bodies), and plausibly beyond bidir's depth within the
    allowance.
  - The 3 A2 concepts: `e_filterS` / `e_mapS`, sizes 8-9. The 9 "no" concepts: no operators named.
- **Ever held (12), for comparison:** primary STRUCTURAL 7, WINDOW 3, SCAN_SMALL 2. REI acquires structural concepts
  readily and window concepts sometimes.
- **Next, before Astra:** CLASSIFY-V (`CLASSIFY-BRIEF.md` section 8, `verify_programs.py`). The classifier writes the
  actual REI program for each expressible concept, and the kernel verifies it on visible and hidden inputs. That turns
  the judgement and the size estimates into existence proofs. One custodian run, local, minutes.

## 5e. CLASSIFY-V: kernel-verified witnesses (custodian; final: original programs under the corrected verifier)

**Run.**
- A fresh classifier wrote one REI program per concept resolved `yes` / `with_A2` (37, including 12 ever-held).
- The verifier from 13a1a16 checked them, with REI-best's operators installed: kernel execution on the CPS task,
  visible then hidden.
- The custodian added 300 independent random probes against the reference function for every verified witness.
- Three program sets were kept separate: original, first revision, naming-only correction. The original set is the best
  and is reported here. The first, incomplete-environment verification is preserved in `verify_summary_F.json`.
- Files (counts only, `D:\Repos\rei-build\classify\`): `verify_summary_F_v2.json`, `verify_errs_F_v2.json`,
  `verify_v2b_summary_original.json`. Verified here.

**How to read it (Astra's wording):**
- a verified witness establishes **finite-example realizability**;
- probe-equivalence is **additional evidence, not proof**;
- failures are **unresolved, not inexpressible**.

| group | submitted | verified witness | probe-equivalent (300 probes) | not verified |
|---|---|---|---|---|
| **never held, reached by nothing (CPS / CPS-FULL)** | 18 | **9** (sizes 6, 8, 9, 9, 10, 10, 11, 11, 11) | **8** | size/depth 3, fuel 1, failed visible 3, invalid construction 1, other 1 |
| never held | 25 | 15 (sizes 6-22; 1 uses an A2 probe operator) | 13 | size/depth 3, fuel 1, failed visible 4, invalid 1, other 1 |
| ever held (calibration) | 12 | 9 (sizes 2-13) | 8 | invalid construction 2, size/depth 1 |
| all | 37 | 24 | 21 | size/depth 4, fuel 1, failed visible 4, invalid 3, other 1 |

- **Sizes.** Counted with constants as one node. With REI's digit-built constants expanded, verified never-held
  witnesses reach 6-28 nodes.
- **Error kinds** (the verifier's own labels; all 37): size/depth 4, unknown operator 3, fuel 1, "number required" 1.
- **Stage caveat (CAPABILITY-0):** 2 verified witnesses use `d_div`, which exists only in REI-best's stage. They are
  realizable but, today, not storable or reusable by REI.

**Readings:**
- **At least 9 of the 29 untouched F concepts have verified witnesses** in REI's current language, 8 of them
  probe-equivalent: mostly window, filter and index bodies after a structural step, of 6-11 nodes. **LANG-2b's target
  is real.** This is a lower bound.
- **Resource caps reject 5 witnesses** (size/depth 4, fuel 1; 4 of them among the never-held). Digit-built constants
  are part of the cause.
- **CAP-1A (custodian, 4c9fa18): caps are rarely the binding limit.** Relaxing them adds only 2 verified witnesses of
  37: one never-held via fuel 512, and one calibration concept under a combined relaxation. Size-only, depth-only
  and expansion-depth-only relaxations add none.
  - The widest profile (96 nodes / depth 18 / fuel 1024 / expansion depth 48) verifies 26.
  - 11 still fail for reasons other than caps.
  - Untouched-18 group: 9 verified, +1 with fuel 512.
- **Calibration: 9 of 12** ever-held witnesses verify (8 probe-equivalent). Below "nearly all", and reported as is. The
  failures are the classifier's reconstructions, not REI's own programs. Verifying REI's actually held programs is a
  custodian follow-up.

## 6. Endpoint for ACQUIRE-1 (proposed, per the owner's priority)

- **Primary:** hidden-valid exam solves (cold, L3, controls), compared directly with historical ACT and with
  DECOMPOSE if it is validated.
- **Secondary:** acquired concepts that are probe-supported and reused by later hidden-valid solves; wrong
  generalizations; work units on tasks both arms solve.
- **Ceiling reference:** injected-concept results are an upper bound, not a target. On F, K_TASK at 1× solves 43 of
  206 and at 16× solves 105.
