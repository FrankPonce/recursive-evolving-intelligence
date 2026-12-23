# LANG-2: what REI's language and search must express to acquire F-style concepts (design for Astra, 2026-12-20)

**Status.** Design only. **No change to REI's language, search or living lineage is made or proposed for adoption
here.** Every addition below needs its own preregistered development screen and confirmation. Merges the
concept-presentation screens (CPS, CPS-FULL) with the expressibility probe (EXPR-1).

**Evidence:** `experiments/MBX-A0-S0-diagnostics/ACQUIRE-1-EVIDENCE.md` (sections 5 and 5b) and `ZIPWITH-GAP.md`.
LABELLED DIAGNOSTIC, spent F and development material, custodian-run.

## 1. Why LANG-2 comes before ACQUIRE-1's mechanisms

- REI lacks reference concepts in 96 of the 99 knowledge-recoverable F failures, and supplying them recovers the tasks.
- Every missing concept had been met in a task that used it alone, and REI failed that task.
- Presented alone again, from the family's own state, REI's **whole ordinary solve finds 2 of 36** never-held F
  concepts even at 4× the allowance. Counting deduce and probe-only extensions as well, **29 of 36 are reached by
  nothing tested**.
- By the reading fixed before the run, the lever on F is representation or abstraction, not search time.
- Development diverges (9 of 19 found by 4×), but F is the independently authored material.

A mechanism for acquiring concepts is pointless while REI cannot form the concepts.

## 2. What the 29 untouched F concepts need, and what REI already has

Construct audit of the authors' definitions (shares of the 29): comprehension 0.69, integer literals 0.69, slice 0.45,
filter clause 0.34, `len` 0.31, arithmetic body 0.31, loop with state 0.24, `sum` 0.21, statement conditional 0.21,
indexing / `range` 0.17, zip 0.14, statistic inside an element body 0.10. 25 of 29 involve at least one of filter,
conditional, index, statistic, zip or loop. The most frequent combinations are filter + statistic (5), zip (4),
conditional + index + loop + statistic (3) and filter alone (3).

Against REI's language in the solver's context (`language()` + `ab_ctx()` + REI-best's extended operators):

| need | in REI's language today? | so the gap is |
|---|---|---|
| element-wise map / filter with arithmetic bodies and constants | yes: `h_map`, `h_filter`, typed `e_map` / `e_filter`; bodies over add, subtract, `d_mul`, `d_mod`, `d_fdiv`, `d_gt`, `d_ifn`, `abs` | **search / induction** |
| index-dependent bodies and predicates | yes: `e_mapi`, `e_filteri` (body sees `[i, x]`) | **search / induction** |
| neighbour-dependent bodies (`zip(xs, xs[1:])`-style) | yes: `e_mapw`, `e_filterw` (body sees `[left, x, right]`); `delta`, `adjacent` | **search / induction** |
| loops with running state | partly: `e_scan2` (two-number state), `e_scan0`, `e_fold0`, `e_reduce`, `e_fold2` | search, or state shapes beyond two numbers |
| conditional element bodies | yes: `d_ifn` inside a map body | **search / induction** |
| **whole-list statistics inside element bodies or predicates** (`[v for v in xs if v > sum(xs) / len(xs)]`, `[v - max(xs) for v in xs]`) | **no:** bodies see only the element, its index or neighbours, or the scan state; LANG-1 classified the same gap by hand | **language** |
| element-wise combination of two derived lists (`[a + b for a, b in zip(f(xs), g(xs))]`) | **yes (corrected):** `e_mapn(body([u, v]), zip(a, b))` in REI-best's stage (typed row operators); kernel-verified | **search / composition** (EXPR-1's 24 tasks) |

**Two tracks follow:**
- **LANG-2a, language additions:** statistic broadcast and zipWith.
- **LANG-2b, body induction for constructs REI already has:** witness functions for `e_mapi`, `e_filteri`, `e_mapw`,
  `e_filterw`, `e_scan2` and `d_ifn` bodies. That is a search problem, but CPS shows that today's enumerators and
  deduce do not reach these bodies.

## 3. Step 0: concept-level expressibility audit (EXPR-2; implemented: `experiments/MBX-A0-S0-diagnostics/expr2.py`, self-check passed; custodian run pending)

Before any design choice, classify each of the 29 untouched F concepts and 8 development concepts, as EXPR-1 did for
tasks:
- **Bounded existence in the current language:** small bodies for `h_map`, `h_filter`, `e_mapi`, `e_filteri`,
  `e_mapw`, `e_filterw`, `e_scan2` and `d_ifn`-in-`h_map`.
  - Bodies are enumerated over the operator's input vector with deduce's constants, after at most one structural step.
  - Hidden-valid hits are kernel-confirmed.
- **The same with counterfactual additions:** statistic broadcast (A2 below) and zipWith (A1).
- **Readings, per concept:**
  - expressible now → LANG-2b;
  - only with A1 or A2 → LANG-2a, with the count per addition;
  - not found → described by its constructs (larger bodies, state beyond two numbers, compound predicates).

The counts fix which additions are worth a screen, before any implementation.

### Step 0 result (EXPR-2, c80127d; `ACQUIRE-1-EVIDENCE.md` section 5c)

Of the 29 untouched F concepts: 23 none, 3 expressible now, 3 zipWith only, 0 statistic-broadcast only.
- The automated probe **fails calibration:** it reaches 5 of 12 ever-held F concepts, against REI's 10 of 12. Its
  "none" is uninformative.
- By the reading fixed before the run ("mostly none" → hand classification before any design), **LANG-2's design waits
  for CLASSIFY** (`experiments/MBX-A0-S0-diagnostics/CLASSIFY-BRIEF.md`): a blind custodian-side classification with
  a fixed taxonomy, an expressibility judgement, and ever-held calibration.
- Meanwhile:
  - A1's support stands at the composite level (EXPR-1: 24 tasks) and is modest at the concept level (3 + 3 of 48 F);
  - A2's concept-level support is 1 of 36, so its case now rests on CLASSIFY.

### Step 0b result (CLASSIFY, blind hand classification; `ACQUIRE-1-EVIDENCE.md` section 5d; verified counts)

Of the 29 untouched F concepts: **15 expressible now**, 9 not expressible even with A1/A2, 3 only with A2, 0 only with
A1, 2 uncertain. Calibration passes: 0 of 12 ever-held concepts classified "no".

### Step 0c result (CLASSIFY-V final: original programs under the corrected verifier) and corrections

- **At least 9 of the 29 untouched F concepts have verified witnesses** (6-11 nodes; 8 probe-equivalent under 300
  independent probes). Verified witnesses establish finite-example realizability; probe-equivalence is extra evidence,
  not proof; failures are unresolved, not inexpressible.
- Resource caps reject 5 witnesses in all (CAP-1A input). Calibration: 9 of 12 ever-held verified.
- 2 verified witnesses use `d_div` (REI-best-only), so per CAPABILITY-0 they are not storable.
- **Correction 1: zipWith is not a gap.** `e_mapn(body([u, v]), zip(a, b))` exists in REI-best's stage. A1 is
  withdrawn, and Astra has cancelled the zipWith primitive.
- **Correction 2:** EXPR-1, EXPR-2, the CLASSIFY brief and the first verification ran with incomplete operator
  environments. They are marked in `ACQUIRE-1-EVIDENCE.md` (sections 5b-5d) and reassessed in
  `experiments/CAPABILITY-0/RESULT.md`.
- **Correction 3 (CAPABILITY-0):** programs built with REI-best-only operators cannot be stored or reused outside that
  stage. Two-branch compositions via `e_mapn ∘ zip` (COMPOSE-1, owned by the const-compose session) need storage
  solved first, or count only as immediate solves.

### Resulting direction for Astra (revised after CLASSIFY-V)

1. **LANG-2b first** (no language change): induction and search for programs REI can already express.
   - Window, index and filter bodies after a structural step: the 9+ verified concepts.
   - Two-branch compositions through `concat` and `e_mapn ∘ zip`: EXPR-1's 46 expressible-now tasks.
   - Measured first on the concept and task probes, then development trajectories with the section 5 guards.
2. **LANG-2c, kernel resource caps and constant encoding** (new; its own guard): 8 concepts exceed 48 nodes / depth 9 /
   256 steps.
   - A screen would test raised caps, and a compact constant form such as a literal integer leaf, against the
     branching and safety guard.
   - The caps bound search and protect against runaway programs, so raising them is a language-level change and needs
     preregistration.
3. **A2 (statistic broadcast): unresolved, low priority.** It is possibly constructible today (large), and 1-3
   concepts depend on it.
4. **A1 (zipWith): withdrawn.**
5. **The 9 not-expressible concepts** (likely multi-pass and position arithmetic): long-term research.
6. **Nothing changes in REI** until Astra approves a preregistered LANG-2b screen. Material allocation is §7's
   question.

### Direction as first written (superseded by the revision above)

1. **LANG-2b first** (no language change): witness-function induction of bodies for operators REI already has.
   - **Targets:** the 15 expressible-now concepts, mostly windows (`e_mapw` / `e_filterw`), index-aware operators
     (`e_mapi` / `e_filteri`) and filters.
   - **Measurement:** first on the concept tasks (CPS / CPS-FULL: does the induction find them, at what allowance?),
     then in development trajectories with the section 5 guards.
   - This is ACQUIRE-1's M1 with a measured target: REI must find a concept when it is presented, and these are the
     concepts it can express but does not find.
   - **Target profile:**
     - skeletons named by the classifiers: `e_mapw` 5, `h_filter` 5, `e_mapi` 3, `h_map` 3, `e_filterw` 2, `d_ifn` 2,
       often after one structural step (`d_init` 4);
     - estimated sizes 6-22 nodes, median 10.

     Induction must reach window and index bodies with several operations, which deduce does not attempt today.
   - **Before this goes to Astra:** CLASSIFY-V turns the 15 judgements into kernel-verified programs, with real sizes
     and skeletons.
2. **A1 (zipWith) as a composition experiment, not an acquisition one.**
   - No F concept needs it; EXPR-1's 24 unresolved composite tasks do.
   - Screen it separately with the §5 guard, judged on multi-concept tasks.
3. **A2 (statistic broadcast) at low priority:** 3 of the 29 (4 of 36). Screen it only together with, or after, A1,
   using the same machinery.
4. **The 9 not-expressible concepts** (likely multi-pass comparison and position arithmetic beyond `e_mapi`): long-term
   language research. They are recorded, not addressed now.
5. **Nothing changes in REI** until Astra approves a preregistered LANG-2b development screen. Material allocation for
   confirmation is §7's open question.

## 4. LANG-2a: candidate language additions (each separately)

### A1 zipWith

`zipwith(body, a, b)`:
- the body sees `[x, y]` (flat numbers, as the positional operators' bodies do) and returns a number;
- the length is the shorter list's.

Evidence: EXPR-1 (24 of 98 unresolved F tasks; development 5) and 4 of the 29 untouched concepts.

### A2 statistic broadcast

`e_mapS(stat, body, list)` and `e_filterS(stat, body, list)`:
- `stat` is computed once over the list, from {len, sum, max, min, first, last};
- the body sees `[s, x]` (or `[s, i, x]`).

Evidence: 14 of the 29 untouched F concepts use a list statistic (`len`, `sum`, `max` or `min`), mostly with a filter, conditional or loop; the CPS
statistics control; LANG-1.

### Implementation rules (both)

- **The pinned kernel stays unchanged.** Operators install REI-side, as `positional.installed()` does, with exact
  semantics and bounds.
- **Coordination:** native work (Rust counterparts, differential tests, the rates bump) goes to the native session
  through the main session, and only after Astra approves LANG-2a.
- **Native parity before any timed run.** The native/ session adds the Rust counterparts, with differential tests
  as in NATIVE-2 and the kernel extension harness. Rates are set for any new charged step (a rates-version bump),
  and Gate 0 determinism is re-run.

## 5. The branching-cost guard

A more expressive language widens every search. Additions are tested so that a loss elsewhere cannot hide.

1. **Placement.**
   - **First: induction-only.** The new operator executes, but no enumerator proposes it. It enters programs only
     through deduce-style witness functions, so the branching factor is unchanged by construction. Cost then appears
     only inside deduce's share.
     - A1: candidate arms a, b come from deduce's chains; the body comes from element triples (a_i, b_i, y_i), as
       `find_body` on pairs.
     - A2: the body comes from (s, x, y) features.
   - **Second, only if the first passes:** the operator becomes enumerable in bidir and REI-best grammars. The
     branching increase is measured statically and behaviorally.
2. **Static measure:** distinct programs per size for each enumerator, before vs after, offline and uncharged.
3. **Behavioral guard (development):** the guard set is every task the baseline solves at 1× in the development
   trajectories.
   - The addition arm may lose at most 1 per stream;
   - the median units-to-solve on commonly solved tasks may rise by at most 10 %;
   - controls must not fall;
   - visible-fit / hidden-wrong programs must not rise by more than 1 per stream. More expressiveness means more
     spurious fits.
4. **Concept-level screens repeated with the addition:** CPS and CPS-FULL on the same concept tasks, and EXPR-1 on the
   composite tasks. Did the addition make the concepts findable, not just expressible?

## 6. LANG-2b: body induction for constructs REI already has

This is not a language change. It extends deduce with witness functions for higher-order bodies:
- `e_mapi` / `e_filteri` bodies from (i, x, y) or (i, x, kept);
- `e_mapw` / `e_filterw` from (left, x, right, y);
- `e_scan2` from consecutive (state, x) transitions, where the state can be read off the outputs;
- `d_ifn` bodies by partition, as CPS's E3.

CPS's probe-only versions of some of these reached 4 of 36. EXPR-2 says how many more a fuller version could reach.
This is ACQUIRE-1's M1 reborn with a measured target, and it falls under ACQUIRE-1's rules once EXPR-2 sizes it.

## 7. Development screen and confirmation

**Order.**
1. EXPR-2 (step 0).
2. Native parity for any addition the counts justify.
3. Concept-level screens (CPS, CPS-FULL, EXPR-1) with the addition, induction-only placement.
4. Development trajectories: P (LOCAL+MEM+ACT, historical) vs P + addition, each addition alone, then the combination,
   with the §5 guards. Development families are easier than F (CPS-FULL), so they measure harm and mechanics; benefit
   claims wait for sealed material.
5. Astra's review.
6. Confirmatory preregistration.

**Confirmatory (outline).**
- Primary: hidden-valid exam solves (cold, eval L3, controls), P + addition vs P, on sealed families never used in
  the design. The family rule and minimum difference are fixed from the development variance.
- Guards as in §5, as stop rules.
- Integrity: determinism, zero overshoot, frozen commit and analysis.

**Material allocation (a decision for Astra; the main session raises it in the morning summary).** Options:
- (a) author a fresh LANG pool of 6-8 families, written in a non-Python authoring style (for example natural-language
  specifications rendered to tasks by a separate generator), to counter the style bias below;
- (b) split G0-G11 with Astra's approval.

Background:
- CTX-2's G0-G11 are reserved for Track R's replication, and H0-H5 for C2-SEALED.
- LANG-2's confirmation needs either a pre-allocated share of them or fresh families from the same authoring brief.
- Any family whose authors wrote concepts in Python style shares F's style. An addition fitted to `len` / `sum` idioms
  could be overfitting authoring style rather than capability. Fresh families should vary the style.

## 8. What would make LANG-2 a dead end

- EXPR-2 finds most of the 29 expressible now, and the induction versions (LANG-2b) still do not find them: the
  problem is then search in a way neither track addresses.
- An addition makes concepts findable at the concept level, but costs more solves elsewhere than it gains (the guard).
- Development gains do not transfer to sealed families. That would indicate style-fitting.
