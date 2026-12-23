# Development tracks: verified state, prior evidence, and four draft designs (CURRICULUM-1, FAIL-1, DOMAIN-0, EDEN-0)

Draft, 2026-12-20. Design only: nothing here has been built, frozen or run. It answers Astra's note proposing three
tracks (A: the core; B: different reasoning domains on one shared framework; C: development itself) and the
CURRICULUM-1 arms C0-C5. Every claim about the code was checked on `main` at `faa9458` (file:line given; v7 accounting and NATIVE-3 are merged there). Every
claim about results cites a committed RESULT.md. Where this document disagrees with Astra's note, it says so and
gives the source.

The parallel literature review (`docs/research/lit-review-development.md`, in progress) comes before any
irreversible commitment. Everything proposed for "now" below is reversible: runners, diagnostics and dev material,
with no kernel change and no change to REI's living lineage.

## 0. Summary

| proposal | what prior REI results say | recommendation |
|---|---|---|
| "REI barely learns from failure" | True of the default loop (`rei/solver.py:550`, `rei/life.py:92`). But a failure-driven study queue was built and tested: STUDY-1, **−3**, not adopted | Do not rerun STUDY-1. Test something different: FAIL-0 (a headroom diagnostic), then FAIL-1 (fragments, not solutions) |
| CURRICULUM-1, fixed orders (C0-C3) | Never tested in REI. Cheap: runner-only | Run as **Phase 1** now, with a no-learning control, a retry control and three random orders as the noise floor |
| CURRICULUM-1, adaptive arms (C4, C5) | Close relatives were negative: M4A (deficiency-targeted sub-goals, not supported), S1 (learned schedule controller, no-go), STUDY-1 arm B (more time per task, −5) | Build only if Phase 1 shows that order matters beyond random-order spread |
| Track B, shared framework | The kernel's types are structural (`list` carries no element type). Grids fit as values but most grid operations are missing or mistyped. Graphs are effectively out of reach. State machines are expressible today | First non-list domain: **state machines** (sequences with latent state). Grids second, after a typed-list change |
| EDEN-0 | Not new. EDEN E0-a (2026-12-05) built this kind of world ("Garden of Causes") and **failed its headroom gate** (part B usable in 1 of 12 worlds) | Narrow EDEN-0 to one question: does disagreement-driven intervention identify hidden transition rules in fewer steps? Pass a headroom gate first |

## 1. Verified current state

### 1.1 What REI retains from an attempt

| attempt outcome | what is kept | where |
|---|---|---|
| solved (program fits visible cases) | the program and the visible cases in `Rei.pool` | `rei/solver.py:552` |
| solved | the program in `Rei.solutions`, the material for library consolidation (unless retention is `procedural`/`episodic`) | `rei/solver.py:563-564`, consolidation reads `self.solutions` at `rei/solver.py:620` |
| solved | usage counts of library entries the program calls; component credit (deduce, bidir, REI-best) | `rei/solver.py:565-567` |
| solved | a semantic memory (macfac / concept graph recall), if `memorable(p)` | `rei/solver.py:568-571`, `memorable` at `:186` |
| solved, CTX on | the CTX procedural store instead of the engine memory | `rei/solver.py:554-560` |
| **unsolved** | **nothing from the learning path**: `learn()` returns at once when the program is `None` | `rei/solver.py:548-551` |
| unsolved | an episode (source, `solved_visible: False`, seconds) in the lineage's development partition, if the caller calls `observe` | `rei/solver.py:315-319` |
| unsolved | a study-queue item (visible cases only) **only if `observe(..., task=...)` is passed** | `rei/solver.py:320-322`, `rei/study.py:38-46` |
| unsolved, in REI's living lineage loop | an episode only: `life.study` calls `observe` without `task=`, so no queue item | `rei/life.py:92` |
| either | Genesis's backward-witness statistics (inside bidir). CARRY-1 found them nearly inert: 0-4 recorded solution paths per session, 99 % of witness applications rejected | `experiments/CARRY-1-carryover/RESULT.md` |

Astra's two code claims are correct. What the note leaves out is that the queue path is not dead code: STUDY-1
passed `task=` for its study arms (`experiments/STUDY-1-studying-mode/run.py:106`) and ran `study.study`
(`run.py:118`). Since STUDY-1, `study.judge` labels a single unchallenged fit `tentative`, not `supported`
(`rei/study.py:68-69`), and only `supported` findings are learned (`rei/study.py:107-109`).

Two more silent losses matter for any "learn more" proposal (overnight summary, STORE-GAP):
- programs built with REI-best-only operators (`e_map`, `e_mapn`, `e_filter`, `e_scan0`, folds, `d_div`,
  `d_floor`) are solved but cannot be stored or reused, and the library filter rejects them without a counter;
- consolidation drops 16-64 candidates per trajectory as "unknown operator", because they call activated memories
  that are not installed at consolidation.

The library also holds only list → list entries: candidates must infer as `list` from a `list` input
(`rei/solver.py:590`). Number → number abstractions cannot be kept.

### 1.2 Kernel value types and nested lists

The kernel has six structural kinds: `bool`, `number`, `text`, `list`, `record`, `null`
(`engine/exnihilo/cosmos.py:19-26`). The comment at `cosmos.py:71` says it plainly: "Types are structural JSON
categories, not an unrestricted type system." A list's kind does not record its element type, so a list of lists
is a valid value of kind `list`. Values may nest to depth 8, with at most 256 items per collection and 65,536 bytes
in total (`cosmos.py:10, 27-38`). Programs are capped at 48 nodes and depth 9, with 256 fuel per execution and
expansion depth 24 (`cosmos.py:10, 148-152`).

How the operators behave on a list of lists. Checked by a short local probe on `g = [[1,2,3],[4,5,6]]` in REI's
language (A3 + h_map/h_filter + language v2 + the typed row layer); every line below is an observed result:

| program | type inference | result | source |
|---|---|---|---|
| `reverse(x)` | list | `[[4,5,6],[1,2,3]]` (a vertical flip) | `cosmos.py:73` |
| `flatten(x)` | list | `[1,2,3,4,5,6]` (one level) | `cosmos.py:77` |
| `zip(a, b)` | (list, list) → list | pairs: `[[a0,b0], ...]`; only two lists, no n-ary zip, so no transpose | `cosmos.py:89` |
| `e_map(reverse(x), x)` | list | `[[3,2,1],[6,5,4]]` (a horizontal flip); **REI-best only** | `engine/exnihilo/typed.py:48` |
| `e_mapn(sum(x), x)` | list | `[6, 15]` (row → number); element must be a list (`_need_row`, `typed.py:28`); **REI-best only** | `typed.py:48` |
| `e_mapi(body, x)` | list | body gets `[i, element]`; elements may be lists at run time (`e_mapi(d_last(d_tail(flatten(x))), g)` = `[3, 6]`); only the body's output must be a number | `engine/exnihilo/positional.py:37, 79` |
| `e_mapw(d_head(x), x)` | list | run-time error: the window body returned a row, not a number | `positional.py:79` |
| `reverse(d_head(x))` | **type mismatch** | `d_head` is declared to return `number`, so a row cannot be selected and then used as a list; same for `d_nth` | `engine/exnihilo/substrates.py:27, 34` |
| `sum(x)`, `d_max(x)` | number | run-time error: "numeric list required" | `cosmos.py:58-60`, `substrates.py` A2 |
| `h_map(add(x, x), x)` | list | **`[[1,2,3,1,2,3],[4,5,6,4,5,6]]`**: `add` is typed number × number, but on list elements Python's `+` concatenates. Declared types are not enforced at run time | `cosmos.py:85`, `substrates.py:57` |
| `graph(edges)` | record | adjacency with **text** keys (`{'1': ['2'], ...}`); no operator turns them back into numbers and no higher-order operator walks a record | `cosmos.py:46-51, 76` |

Two structural limits apply to every domain:
1. **Higher-order bodies see only the element.** There are no closures: a map or filter body cannot refer to the
   outer input (another row, a whole grid, an edge set). `e_mapw` gives a 1-D window of 3, and that is the only
   neighborhood.
2. **REI's own stages and REI-best see different languages.** Deduce, bidir, store, recall and consolidate share
   66-70 operators with 9 higher-order operators (`h_map`, `h_filter` and the 7 of language v2); the row operators
   `e_map`/`e_mapn`/`e_filter` exist only in REI-best peers (CAPABILITY-0; `rei/solver.py:93-104` installs language
   v2 and A3, not the row layer). The row-over-`zip` programs now translate exactly into `e_mapi`/`e_filteri`
   (STORE-GAP amendment); `e_map` does not.

The study probes assume flat numeric lists: `study.probe_inputs` collects numbers from the visible inputs and
returns nothing when there are none (`rei/study.py:49-54`). Deduce's core finds number → number map bodies and
filters over number elements (`rei/deduce.py:9-22`).

### 1.3 How tasks are represented

- **A task** is a JSON object: `id`, `level` (0-3 in the AB-style curricula; controls are marked separately),
  `cases` (visible: `[{"input": ..., "output": ...}]`) and `hidden` (cases the operator scores with; REI never
  sees them). Validated families also carry a `reference` program (`engine/examples/validate_family.py:27-35`).
- **The solver sees only the visible cases:** `_solve` replaces the task with `{'cases': task['cases']}`
  (`rei/solver.py:500`; also `:471` on the CTX path). Scoring is `r['ok'](t['hidden'])`, outside REI
  (`rei/life.py:95`).
- **A family** is two files: the author's source with `concepts` (Python reference functions, executed only by the
  evaluator to measure concept acquisition) and an I/O file with `tasks`
  (`experiments/STUDY-1-studying-mode/run.py:91-92`).
- **The standard curriculum** (AB-1 brief): lists of 3-9 integers in 0..99; L0 12 single steps, 6 hidden concepts,
  L1 12 single-concept tasks, L2 20 two-concept compositions, L3 20 tasks with 3-4 concepts, 10 controls
  (`experiments/AB-1-recursive-abstraction/PREREG.md:22-31`).

Nothing in the format restricts inputs to flat lists: any bounded JSON value fits. The restriction is in the
operators, the type system, the probes and the generators.

## 2. What prior REI results imply for Astra's proposals

### 2.1 Learning from failure

| prior result | what it found | implication |
|---|---|---|
| **STUDY-1** (`experiments/STUDY-1-studying-mode/RESULT.md`) | Studying unresolved L0-L2 tasks with screened strategies and up to 2,400 s per family, then keeping supported solutions: D − A = **−3** (0 wins, 3 losses); D − E = −3. Studying found solutions for 9 of 36 queued items; concept acquisition unchanged (15 of 18). Compute-matched inline reasoning, B − A = **−5** | Revisiting failures and storing what fits is a tested negative. The loss came from task-specific programs crowding memory and library. Longer budgets let a less general program fit first |
| **LIFE-1** (`experiments/LIFE-1-lifelong-transfer/RESULT.md`) | An ever-growing library across 7 curricula: below fresh in 5 of 6, sum **−21**, and wall time per curriculum doubled | Anything that adds library material must show it does not reproduce this crowding |
| **LIFE-2** | Relevance (top 24, forgetting after 3 unused rounds) recovers +44 but stays −8 against fresh. Named entries make the loss worse (−52), because 200 entries become a 200-operator language | Selection per task is mandatory once material grows |
| **ADMIT-1** | Admission and probation halve the lifelong damage (−16 → −7) but do not beat random activation (0) | Admission gates help against bloat; they do not create transfer |
| **M4A** (EX NIHILO, `docs/imported/exnihilo/STATUS.md`) | Self-generated education, including **deficiency-targeted sub-goals**, did not beat external practice (−0.9 to −1.6 of 40); sub-goal views were rarely easier than the task (0/52, 0/51 solved) | Astra's challenge-driven loop ("identify unresolved subproblems, generate prerequisite exercises") was tested in its generative form and failed. C5 differs only if it *selects* existing easier tasks rather than generating sub-goals |
| **DEV-4** | decompose-v2 never solved anything inside the 10 s pipeline (0 solves in 12 streams): the stage runs last and is starved | Sub-goal decomposition is not exercised by the default schedule; DECOMPOSE did help inside cascade-DEV's schedule (+7 fits at fewer units) |
| **Overnight, CPS/ANALYST** (`docs/status/2026-12-20-overnight.md`) | 96 of 99 knowledge-recoverable unsolved F tasks lack a reference concept; every unsolved exposure of a missing concept includes a failed task that used that concept alone. REI's whole solver reaches 2 of 36 never-held F concepts even at 4× the allowance | On F, failures are about missing representations, not missing time. A failure mechanism must produce *structure*, not more attempts |

**Plainly:** "make unresolved tasks reach the study queue and study them" repeats STUDY-1. Wiring `task=` into
`life.py:92` would only re-enable a mechanism that was measured at −3. A failure-learning experiment is worth
running only if it (1) keeps something other than whole task solutions, (2) spends no extra budget, or charges
it, (3) admits material only on evidence of generality, and (4) first shows headroom on captured trajectories.
FAIL-0 and FAIL-1 (section 4) are built on those four conditions.

### 2.2 Curriculum

| prior result | implication for CURRICULUM-1 |
|---|---|
| **ORACLE-1**: with the task's true concepts REI composes 72 % of L3 chains; current REI 20 %. Acquisition gap +59, selection gap −2 | Order can only matter through what is acquired. If order does not change acquisition, it will not change L3 |
| **CA2** (EX NIHILO, independent): a library from easy tasks raises related held-out solves, +15 pp | Easy-to-hard with a library is the one curriculum effect with independent support. Every REI family already runs C0 |
| **AB-1 / AB-2**: the recursive loop compounds where L1 reach exists (AB-2: +31 of 160, 31-0) | C0 − no-learning should be clearly positive; that is a manipulation check, not a finding |
| **CARRY-1, CTX-1b**: wall-clock speed differences created effects of ±3-7; CTX-1's +10 was an artifact | CURRICULUM-1 must run on v7 work units (Gate 0 passed under v7), with a determinism replicate |
| **STUDY-1 arm B**: more time per task, −5 | Any arm that retries (C5) needs a retry control at the same allowance (C0R below) |
| **Cascade-DEV / S1**: a per-task oracle choice of schedule (119) did not beat the strongest fixed schedule (134); S1 stays closed | Adaptive selection policies have shown little headroom in REI. C4 should not be built before Phase 1 shows order sensitivity |
| **M4A** (above) | C5 must select existing tasks, not generate sub-goals, or it repeats M4A |

### 2.3 Track B and EDEN

| prior result | implication |
|---|---|
| **H28** (sealed, failed): more knowledge made search slower; **LIFE-2**: named entries act as operators; STORE-GAP: a common environment grows deduce/bidir from 66 to 76 operators and needs a branching guard | A shared framework over many domains multiplies operators. Type tags are needed partly to *prune* operators per task, not only to represent data |
| **EXT-2** (EX NIHILO, independent): canonical REI 31.7 % vs qwen3:4b 44.2 % on untouched external tasks; plain search 11.7 % | The language-model comparison the owner wants already has a baseline, on list tasks. A new domain should be chosen so a fair comparison is possible |
| **EDEN E0-a** (`docs/imported/exnihilo/from-other-branches/EDEN_E0A.explore-eden.md` §11): worlds with panels and "mechanisms" (2-4 integers, actions with hidden state → next-state rules, `set` and `act` interventions). Gate G1 **not passed**: part B usable in 1 of 12 worlds; plain search already solved most near items (median 17 of 20); true rules helped only on rules of length ≥ 8 | EDEN-0 as Astra describes it was designed and its instrument failed. The redesign (rules of length ≥ 8, new seeds) was deferred on 2026-12-05. Any EDEN-0 must start with that redesign and a headroom gate |
| **RS1** (sealed, failed): affordance-cell exploration did not beat strong baselines in independently authored stateful worlds | Claims about exploration strategies are fragile. EDEN-0's first question should be rule identification efficiency, which is well defined, not exploration reach |

### 2.4 Points in Astra's note that are wrong or already tested

1. The study queue for unresolved tasks exists and was tested (STUDY-1, −3). The note's code facts are right; the
   implied gap ("never tried") is not.
2. The challenge-driven loop with targeted prerequisites was tested as M4A's deficiency-targeted sub-goals (not
   supported).
3. EDEN-0 (objects, switches, hidden causal rules, learning by intervening) has a design and an instrument run,
   E0-a, which did not pass its headroom gate. The note proposes it as new.
4. Lifelong "better at learning later tasks" has been measured repeatedly (LIFE-1, LIFE-2, ADMIT-1, CARRY-1,
   CTX-1b): negative, or not adopted. The metric is right; it is not untried.
5. Naming collision: `rei/intervene.py` is the experimenter's capture-and-branch harness (frozen-state
   counterfactual re-solves), not REI intervening in a world. EDEN-0 should not reuse that word for module names.

Where the note is right: REI's experiments since 2026-12-17 have mostly diagnosed the last result. Several
developmental mechanisms were tried and failed, which partly explains that pattern. A proactive bet should go
where headroom has been measured: acquisition and representation (ORACLE-1, CPS, CLASSIFY, LANG-2b Stage A).

## 3. CURRICULUM-1: preregistration draft

Status: draft for the owner and Astra. Label when run: **development** (spent dev families).

### 3.1 Question

Does the order in which REI meets a fixed collection of learning tasks change how well she learns subsequent tasks,
at equal compute (selection cost included)? And does any of the learning phase help subsequent learning compared
with no persistent learning?

### 3.2 Material (dev only; nothing sealed)

16 spent dev families: AB-1's development family **G0**, **J0-J2, K0-K2, M0-M2** (DEV-1/2/3, LIFE-1/2, ORACLE-1),
**N0-N2** (DEV-4), **P0-P2** (STUDY-1). Excluded: the new sealed pool G0-G11 (despite the shared name "G0"), H0-H5,
LANG-2b's T, the F families (their session records are private), and everything under `D:\automata-eval\` that is
not already a spent dev family read by an existing runner. The runner reads families as STUDY-1's does; the
implementation session prints counts and hashes only.

Per family (after drops), the split is fixed before the run by position in the I/O file:
- **Learning set** (44 tasks): L0 (12), L1 (12), and the even-indexed half of L2 (10).
- **Transfer block B** (30 tasks): the odd-indexed half of L2 (10) and all of L3 (20), always in file order, with
  **learning on**.
- **Controls** (10): exam mode (state restored after each task) at the end.

### 3.3 Arms

One fresh REI per family per arm (no cross-family carry-over, which would import LIFE-1's confound).

| arm | learning-phase order | phase | infrastructure |
|---|---|---|---|
| **N** (no persistent learning) | C0 order; every learning task is attempted at the same allowance, but `learn`/`consolidate` are off and state is restored after each task (exam mode). B then starts from a fresh state, learning on | 1 | exists (exam mode, flags) |
| **C0** easy to hard | L0 → L1 → L2-even, file order | 1 | exists (every current runner) |
| **C0R** C0 plus retry | C0, then one second pass over its unsolved learning tasks using leftover learning allowance only | 1 | runner change |
| **C1** hard to easy | L2-even → L1 → L0 | 1 | runner change |
| **C2a, C2b, C2c** random | three seeded permutations (seeds 1, 2, 3) of the 44 learning tasks | 1 | runner change |
| **C3** interleaved | round-robin over levels: L0[0], L1[0], L2[0], L0[1], ... ; when L2 is used up, L0/L1 alternate | 1 | runner change |
| **C4** adaptive by learning progress | regions = the three levels (curriculum labels, which C0 also uses). Start with one task per region; then pick the region with the largest absolute change in solve rate between its last 4 and previous 4 attempts (ties: lower level); seeded ε = 0.2 exploration; next task in a region in file order | 2 | **new code** (selector; charge its work) |
| **C5** hard first, then targeted prerequisites | each L2-even task first; on failure, select up to 3 unattempted L0/L1 tasks most similar to it by visible-output similarity (`SM.similarity`, as `rei/context.py:122` ranks recall), attempt them (learning on), then retry the failed L2 task once if allowance remains; leftover L0/L1 tasks at the end in C0 order | 2 | **new code** (selector, retry, charging of similarity work) |

Consolidation happens after every 11 attempts in every arm (4 times in fixed-order arms; C0R and C5 count retries as
attempts, and their consolidation count is reported).

C5 selects existing tasks; it does not generate sub-goals (that would repeat M4A). A teacher-labelled variant (true
concept membership as the prerequisite signal) may be run as an evaluator-side upper bound, labelled oracle and not
adoptable.

### 3.4 Compute accounting (fixed v7 work units)

- **Accounting:** v7 (exact candidate-level stop, atomic across Python and native), merged into `main` with
  NATIVE-3 at 8e1269c (`8cb096e`). If Gate 0 under v7 did not cover REI's default (non-CTX) path, a 16-stream
  determinism pre-check on that path is required before the freeze.
- **Per task:** 10 reference seconds, in every phase.
- **Learning-phase allowance per family:** W_L = 44 × 10 = 440 reference seconds. **All selection work, retries and
  probes come out of W_L.** C4's bookkeeping is charged as `structural` units; C5's similarity computations are
  charged as `retrieval` units. `work.CLOCK_COUNTER` charges retrieval only for clock reads in `rei.context`
  (`rei/work.py`), so C5 must charge similarity explicitly (new code). When W_L is spent, the learning phase ends
  and any unattempted tasks are recorded.
- **Fixed-order arms** cannot use leftover W_L (C0R exists to measure exactly that).
- **Consolidation** is recorded, not budgeted, under v7. Guard: no arm's consolidation work exceeds 1.25 × C0's.
- **B and controls:** identical allowances and order in every arm.
- **Configuration:** REI's default at the freeze commit (named abstractions, recursive library, semantic memory on,
  CTX off), native3 where its coverage is complete. If LANG-2b's I1 has been adopted by then (Stage A passed; Stage B pending), it is on in every arm.

### 3.5 Metrics

- **Primary:** hidden-valid solves in block B (30 tasks per family, 480 in total), learning on.
- **Secondary:**
  - B's second half (tasks 16-30): the closest proxy for "better at learning later tasks";
  - work units per B solve;
  - concept acquisition (raw / wide, evaluator-only, as DEV-4 measured it);
  - library size and entries built on earlier entries;
  - controls (exam);
  - wrong generalizations (visible fit, hidden fail).
- **Descriptive:** learning-phase solves per arm (order changes what gets solved during learning), selection
  work, retries, unattempted tasks.

### 3.6 Sample-size reasoning

- **Determinism.** Under v7, REI is deterministic for a fixed configuration and order, so replicates add no
  information beyond an integrity check. The variation that matters is across tasks and families. Random orders
  (C2a-c) give the empirical spread caused by order alone.
- **Expected base rate.** DEV-4 solved 43 % of L2 and 27 % of L3; ORACLE-1, 39 % and 20 %. B (10 L2 + 20 L3)
  should give about 8-9 solves per family, about 136 of 480 for C0.
- **Discordance.** Earlier paired contrasts moved 1-12 % of tasks (DEV-4 1 of 156; STUDY-1 B − A 7 of 59). Assume
  5-10 % of 480, that is 24-48 discordant tasks.
- **Detectable effect** (exact one-sided sign test on discordant tasks):

  | discordant tasks | wins needed for p ≤ 0.05 | net | wins needed for p ≤ 0.025 | net |
  |---|---|---|---|---|
  | 20 | 15 | +10 | 15 | +10 |
  | 30 | 20 | +10 | 21 | +12 |
  | 40 | 26 | +12 | 27 | +14 |
  | 50 | 32 | +14 | 33 | +16 |

  So the design detects a net change of about +10 to +14 B solves (7-10 % relative). Smaller order effects are
  not distinguishable, and will be reported as such.

### 3.7 Decision rules (fixed before the run)

**R0, manipulation (learning helps later learning at all):** C0 − N on B ≥ +10 and sign test p ≤ 0.05. If R0 fails,
the learning phase is not measurably useful for later tasks in this setup and the order contrasts are recorded as
uninformative.

**R1, order sensitivity (decides Phase 2):** RS = max − min of B over C2a, C2b, C2c. Phase 1 is
**order-insensitive** if |X − C0| ≤ max(6, RS) for every X in {C1, C3, C2a, C2b, C2c} and C0R − C0 < +6. Then C4 and
C5 are not built, and curriculum ordering is deprioritized in favor of acquisition work. Otherwise Phase 2 is
built and run on the same material and freeze rules.

**R2, adoption of an adaptive policy (C4 or C5; the two primaries, Holm-corrected):**
1. X − C0 on B ≥ +10, with the exact one-sided sign test p ≤ 0.025 for the first and ≤ 0.05 for the second;
2. X − max(C2a, C2b, C2c) ≥ +6;
3. for C5 also C5 − C0R ≥ +6 (it must beat plain retrying);
4. X − C0 ≥ 0 in at least 9 of 16 families, with at most 3 families at −2 or worse;
5. controls: X − C0 ≥ −3 (of 160);
6. every integrity count is 0.

**Fixed orders (C1, C3; secondary):** the same thresholds against C0, at p ≤ 0.05. A fixed order is never adopted
on a family-concentrated gain.

**Integrity (must all be 0):** exam state changes; differing determinism pairs (one arm per family re-run on a second
machine with a different process history, 16 pairs); over-allowance accepts; errors; contamination; learning-phase
work above W_L.

### 3.8 Expected Verda cost

One CPU.16V.64G, 8 workers (one per physical core, pinned; CARRY-1's rule), at $0.40 per hour (the stated rate;
STUDY-1, CARRY-1 and CTX-1b actually paid about $0.14-0.21 per machine-hour).

| run | streams | tasks per stream | wall per stream (native3 typical / Python worst) | machine time | cost at $0.40/h |
|---|---|---|---|---|---|
| Verda smoke (1 s allowance, 2 tasks per level) | 8 | 16 | under 1 min | about 10 min | about $0.07 |
| Phase 1 (N, C0, C0R, C1, C2a-c, C3 × 16) + 16 determinism replicates | 144 | 84 (+ retries in C0R) | about 2.5 min / 14 min | about 0.75 h / 4.2 h | **about $0.30 / $1.70** |
| Phase 2 (C4, C5, optional oracle C5 × 16) + 8 replicates | 56 | 84 + retries | the same | about 0.3 h / 1.7 h | about $0.12 / $0.70 |

Basis: native3 ran 25 tasks at 10 reference seconds in about 6.3 s on the laptop and the 2-session trajectory 4.3×
faster than Python on Verda. The "Python worst" column assumes every task exhausts its allowance at about one wall
second per reference second. Total well under $3, far inside the $50/day cap.

### 3.9 Feasibility

| arm | existing infrastructure | new code |
|---|---|---|
| N, C0, C0R, C1, C2a-c, C3 | yes: STUDY-1 / CTX-1b runners, exam mode, v7 work mode | one runner (reorder, learning switch, retry pass, split rule), about 200 lines plus tests |
| C4 | no | learning-progress selector and its charging, about 100 lines |
| C5 | partly (`SM.similarity`) | selector, retry logic, explicit `retrieval` charging, about 150 lines |

## 4. FAIL-1: learning from incomplete solutions (preregistration draft), with a FAIL-0 gate

### 4.1 How it differs from STUDY-1

| | STUDY-1 | FAIL-1 |
|---|---|---|
| extra compute | up to 2,400 s per family of studying | none: a reflection reserve is carved out of the same per-task allowance |
| what is kept | whole programs that fit a failed task (task-specific solutions) | fragments of failed searches (partial fits, chain prefixes, near-misses), never a task solution |
| when it reaches search | at once (memory) and at the next consolidation (library) | only after it recurs across at least two distinct failed tasks; then it competes for the same K library slots |
| bloat guard | none beyond dedupe | capped store, recurrence gate, shared K, probation and forgetting, wide-probe totality |
| what it tests | does studying failures pay? (no) | do failed searches contain recurring structure that solved tasks do not supply? |

### 4.2 What is retained (from failed attempts only, visible cases only)

At most 3 fragments per failed task, each list → list, at least 3 nodes, error-free on every visible input, and
total on REI's own probe inputs (`rei/admission.py:41`, `probes`; out-of-range probes per DEV-4's lesson):

| type | definition | where it comes from |
|---|---|---|
| **PF**, partial fit | a program examined during the attempt that is exactly right on a strict majority of visible cases (at least ⌊n/2⌋ + 1 and at least 2); keep the 2 smallest | the enumerator's evaluated candidates (bidir); deduce's assembled candidates |
| **CP**, chain prefix | a deduce structural chain (0-3 steps) after which the output aligns with the target (same length, or target is a subsequence) but no core body was found in the allowance | deduce's chain states |
| **NM**, near-miss | a program whose outputs relate to every visible target by one uniform residual from a fixed list: constant offset, reversal, one element missing or added at an end, numeric sort | candidates checked against the residual list (the forms of REI's certified witnesses) |
| SG, open subgoal | deferred: needs Genesis backward-search internals and native exposure | |

Each fragment is stored with its provenance (task id, attempt), the visible cases it fit, its size and its
observational signature on the fixed probe set (`rei/admission.py:50`, `signature`).

### 4.3 How it is charged

- **Reflection reserve.** The per-task allowance stays 10 reference seconds. In FAIL arms, search gets 9.5 and
  the reserve 0.5 is used only on failure, for extraction, residual checks and probe execution, charged in v7
  units (`executions`, `visits_logical`, `structural`).
- **The control has the same split.** Arm E (below) has the same reserve and the same extraction, so F − E isolates
  what the fragments do. A − E measures the cost of the reserve itself.
- **Consolidation-time promotion** is not budgeted by v7; it is recorded, with the guard F ≤ 1.25 × E consolidation
  work.
- **Native.** PF needs per-case match vectors from the enumerator. The native enumerator compares whole-output
  vectors, so PF may need a native change (flagged). CP and NM are Python-side and can go first.

### 4.4 How it is guarded against library bloat (LIFE-1's failure mode)

1. **Quarantine store:** fragments are never offered to search while they sit in the store. The store holds at most
   64 fragments; the oldest non-recurring fragment is evicted first.
2. **Recurrence gate:** a fragment is promoted only when its probe signature occurs in at least two distinct failed
   tasks (AB-1's recurrence principle, applied to failures).
3. **No extra slots:** promoted fragments enter the ordinary candidate ranking (count × (size − 1)) and compete for
   the same K = 12 entries per consolidation. Library growth cannot exceed E's.
4. **Probation and forgetting:** promoted entries enter `admission.py`'s probation tier and are archived after 3
   rounds unused (LIFE-2's rule).
5. **Storability:** fragments built from REI-best-only operators are translated (STORE-GAP) or dropped and
   counted, never silently lost.
6. **Measured directly:** library size, entries offered per task, work per control task, control solves.

### 4.5 FAIL-0: headroom gate (diagnostic, before any FAIL-1 code enters the solver)

On captured dev trajectories (the `rei/intervene.py` capture/branch harness; 4-6 dev families):
1. extract fragments from each failed task (offline, same rules as 4.2);
2. count recurring fragments (≥ 2 distinct failed tasks);
3. hindsight check, evaluator-only: how many recurring fragments are subtrees (by probe signature) of later
   solutions, or of CLASSIFY-V witnesses and reference programs of concepts REI never acquired;
4. **oracle injection:** branch each later failed task with the recurring fragments installed as library entries,
   and separately with size-matched random fragments from the same failed attempts.

**Go rule:** FAIL fragments add at least +5 solves over the branches without them, and at least twice the solves of
random fragments. Otherwise FAIL-1 is not built; the result is recorded as "failed searches contain no exploitable
recurring structure at this reach". Cost: local diagnostics or a Verda job under $0.30.

### 4.6 FAIL-1 arms, metrics and decision rules

Material and phases as in CURRICULUM-1 (16 dev families, C0 order, block B with learning on, controls in exam mode),
so the two experiments share a runner.

| arm | description |
|---|---|
| **A** | REI now (10 s search, nothing kept from failures) |
| **E** | reserve and extraction on, fragments stored, nothing ever promoted (identity check apart from the reserve) |
| **F** | E plus recurrence-gated promotion (4.4) |
| **R** | E plus promotion of size-matched random fragments from the same failed attempts, at F's count and timing |

**Primary:** F − E on B (hidden-valid). **Adopted only if all hold:**
1. F − E ≥ +8 with the exact one-sided sign test p ≤ 0.05;
2. F − R ≥ +5;
3. F − E ≥ 0 in at least 9 of 16 families;
4. controls F − E ≥ −2 (of 160);
5. final library size F ≤ 1.10 × E;
6. work per control task F ≤ 1.10 × E;
7. every integrity count is 0.

**Reported:**
- A − E (cost of the reserve);
- solves by fragment type (which promoted fragments appear in B solutions);
- store churn.

**Cost:** 4 arms × 16 families + 16 replicates = 80 streams, about $0.20 (native3) to $0.90 (Python worst) at
$0.40/h.

**Dependencies:** STORE-GAP translation merged (otherwise REI-best fragments are silently dropped); FAIL-0 passed.
(v7 is already merged.)

## 5. DOMAIN-0: feasibility audit for Track B

### 5.1 Per domain

Size scale: **S** under about 200 lines and no kernel change; **M** a new `installed()` operator layer plus native
ports and tests; **L** a kernel or type-system change, native parity and re-running the determinism gates.

| | grids | graphs | state machines |
|---|---|---|---|
| **inputs representable?** | yes: a list of lists is a valid `list` value (≤ 256 rows and cells per row, depth ≤ 8, ≤ 64 KB; ARC's 30 × 30 fits) | as edge lists, yes; as records via `graph`, only with text node ids | yes, with no change: a sequence of integer symbols is an ordinary flat list |
| **operators that exist** | vertical flip (`reverse`), horizontal flip (`e_map(reverse)`, REI-best only), row statistics (`e_mapn`, REI-best only), `flatten`, row filter | `graph`, `keys`, `values`, `items`, `adjacent` | `e_scan2` (two integer registers: a state machine with output), `e_scan2h`, `e_fold0`/`e_reduce`, conditionals `d_ifn`, `d_gt`, `equal`, `d_mod`, constants 0-9 |
| **verified examples** | flips and row sums (1.2) | none useful | parity: `e_scan2(pair(d_mod(add(s, x), 2), 0), x)`, 13 nodes, correct; 3-state counter with reset on symbol 2, 21 nodes, correct (local probe) |
| **missing** | transpose (no n-ary zip), row or cell selection (`d_head`/`d_nth` declared `number`), 2-D neighborhood, cell-wise combination of two grids, crop, tile or scale, recolor maps, connected components or objects, any closure | neighbors of a node set, reachability (`e_fix` exists but its body cannot see the edges), degree, paths, components; numeric node ids from `graph`; record-walking operators; closures | for machines given *as input* (a table plus a string), closures. For hidden machines (the natural task), nothing in the language; the gap is **search reach**: bodies of 9-20 nodes are far beyond the enumerator's 3-operator pools and I1's 7-node bodies |
| **type system** | needs element-typed lists (list of number, list of list of number): today every list operator applies at both levels and fails at run time, and `add` silently concatenates rows | needs a graph or adjacency kind, or index-based adjacency as list of lists plus closures | unchanged |
| **probes, deduce, library** | `study.probe_inputs` returns nothing for nested inputs; deduce's core is number-element only; library keeps list → list (grid → grid fits; grid → number does not) | as for grids | probes, deduce and library work as they are (flat integer lists) |
| **task format** | unchanged (`input` is a grid) | unchanged | unchanged |
| **size of change** | **L** (typed lists) + **M** (about 10-15 grid operators) | **L** (kind + closures) + **M** | **S** (task generator + an `e_scan2` hypothesis for LANG-2b's induction) |

Logic puzzles and simple physics, briefly:
- **Logic puzzles:** rule-induction puzzles fit the list format. Constraint-solving puzzles (Sudoku-like) do not:
  REI's programs are total, fuel-bounded functions with no search primitive. "Solve this instance" is not a
  program REI can synthesize; "induce the rule" is.
- **Simple physics:** 1-D discrete dynamics (a box pushed along a track, gravity in a column) is a state machine
  over a state vector, so it reduces to the state-machine row.

### 5.2 What a shared typed representation would require

1. **Type tags in inference:** `list[T]` with T in {number, list[number], ...}, a grid alias, and polymorphic
   selectors (`d_head`: list[T] → T). `cosmos.py` is pinned for provenance, so this is a kernel version change,
   not an `installed()` layer like `positional` or `typed`. TypedEnumerator's observed fine kinds (`typed.py`,
   S2) are a precedent, at the candidate-building level only.
2. **Run-time enforcement** of declared types in `add`, `subtract`, `d_mul` and the other number operators. Today
   `add` concatenates lists (1.2), so nested values would let programs fit by accident.
3. **Per-domain operator layers,** each with native ports. The native session's next job is already parity for
   approved language additions.
4. **Per-domain probe generators** for wide checks and for `study.judge`.
5. **Type-directed operator activation,** so that a grid task does not pay for list-only operators and vice versa.
   This is the guard against H28/LIFE-2 slowdown.
6. **Re-running determinism and equivalence gates** (Gate 0, the native equivalence suites) after the kernel change.

Estimate: the typed kernel is the largest single change proposed in this document. It touches the trusted kernel,
native parity and every gate. It is irreversible in practice, so it waits for the literature review.

### 5.3 Is ARC-style grid reasoning reachable with a modest extension?

Partly, and only for the geometric and recoloring end of ARC. With typed lists plus about 10-15 grid primitives
(transpose, rotations, cell-wise combine, 3 × 3 neighborhood map, crop to content, tile or scale, color map,
histogram-based recolor), REI could *express* flips, rotations, simple recolorings and tilings. Most ARC tasks need
objects (connected components, properties, relations), counting-driven construction and output-size inference.
Hand-built ARC DSL solvers with hundreds of primitives and heavy search reached only about 20 % on ARC's hidden
evaluation set. REI's binding constraint is already search reach (AB-1; deduce reaches about depth 3 in 10 s), and
grid programs are longer. Expect a small subset, not ARC-style reasoning in general. A "modest extension" would be
an expressibility result, not a capability result.

### 5.4 Recommendation: state machines first

Reasons, in order:
1. **No kernel change.** Inputs stay flat integer lists, so the type system, probes, deduce, the library, native
   coverage and every gate stay valid.
2. **It is genuinely different reasoning.** The output at step t depends on a latent state carried over time, not on
   an element-wise map or a window. With only accept/reject or partial outputs, it becomes latent-state inference,
   which REI has never been asked to do.
3. **It reuses Track A's newest work.** Inducing a transition body from local constraints (state, symbol) → next
   state is LANG-2b's `synthesize` interface (MBX branch, `rei/induce.py`, 5789b3c) with one new hypothesis
   (`e_scan2` with an observed state). I1's dev smoke went from 3/12 to 8/12 on 12 synthetic concepts, and Stage A passed at 1× (4 of 13 target concepts
   recovered against a 30 % threshold; I1 at 1× beat B0 at 4× on F and DEV).
4. **It is the substrate of EDEN-0.** E0-a's mechanisms were state → next-state rules. One generator of hidden rule
   families and one task format then serve Track B and Track C.
5. **It suits the language-model comparison.** Tracking state over long sequences is a commonly reported failure
   mode of language models, and REI's answers are verifiable programs that generalize to any length.

Grids come second, after the typed-list change, as the route toward ARC. Graphs come last.

**First experiment, SM-0 (headroom and expressibility, dev only):**
- Sonnet subagents author 4 state-machine families under a brief: 2-4 states, 2-3 symbols; outputs as state
  traces, final states or accept/reject; levels from visible-state traces up to hidden-state acceptance; plus
  controls.
- Measure three things: reference programs in the kernel (expressibility, node counts); REI at 1× and 4× (CPS-FULL
  style); REI with I1 plus an `e_scan2` hypothesis.
- Go rule for building SM-1: at least 6 of 12 hidden-state concepts expressible within the caps, and a ceiling
  (reference programs offered) − baseline gap of at least +4 of 12.

## 6. EDEN-0: a minimal specification

### 6.1 Scope

One world type and one question. It reuses REI's solver for all learning. The only new components are the world
generator, the step-counting interface, an experiment selector and a tiny forward planner for the downstream check.

### 6.2 State, actions, rules

- **State:** a flat integer vector of 6-10 slots, fully observed in EDEN-0. Slots belong to objects, for example
  switches s1-s3 (0/1), door (0/1), lamp (0/1), box position on a 1-D track (0-4), plate (0/1), container count
  (0-3).
- **Actions:** integers 0..A−1, for example toggle s_i, push box left or right, put or take an item, no-op.
- **Interface:**
  - `observe()` returns the state;
  - `act(a)` applies the hidden rules and returns the next state;
  - `set(slot, value)` is allowed only on slots marked settable (E0-a's experiment operation).
  - Each call costs one step. The interface never reveals a rule or a family name.
- **Hidden rules:** deterministic and Markov, one program per slot (state ++ [action] → next value), drawn from rule
  families. Examples:
  - door = s1 XOR s2;
  - door = plate, with plate = (box = 3);
  - lamp = (container ≥ 2);
  - toggling s3 also toggles s1;
  - a push is blocked at the wall.

  Following E0-a's evidence, rule lengths of at least 8 nodes, so that plain search does not already solve them.
- **Rule family sets** as in E0-a: LIVED and FAR, written by us; SEALED, authored blind, later, and used once.

### 6.3 What "learning by intervention" means for a program synthesizer

- **Every experience is a supervised example.** A step (state, action) → next state becomes, for each slot k, one
  case of an ordinary REI task: `{"input": state ++ [action], "output": next_state[k]}`. Inducing slot k's rule is
  `rei.solve` on the cases REI has collected so far. Induced rules go through `rei.learn` and consolidation like any
  program, so the library carries over between worlds that share rule families.
- **Intervention is choosing the experiment.** REI keeps, per slot, the distinct programs that fit (several solver
  strategies, as `rei/study.py:92-99` collects them).
  - **ACTIVE** chooses the next reachable or settable (state, action) on which those hypotheses disagree most.
    This is `study.judge`'s disagreement computation (`rei/study.py:64-78`), with the environment as the
    verifying channel that `study.py` already names.
  - **PASSIVE** acts at random from the current state.
  - **WATCH** gets the same number of steps as a recorded trajectory of a fixed routine policy that never varies
    some switches independently (observational data with confounded correlations).
- **Identification:** a world's model counts as identified when REI's per-slot programs predict at least 39 of 40
  held-out (state, action) pairs (sampled from reachable states, never shown to REI).
- **Downstream check:** reach a goal state (door open) from a new start in at most 8 actions, by breadth-first
  search over the learned model.

### 6.4 Headroom gate (E0-b; E0-a's lesson)

Before any learning arm is judged, on 12 calibration worlds:
- CEILING (true rules given) must exceed NO-EXP on the downstream goal task in at least 8 of 12 worlds;
- PASSIVE must identify at most half of the rules at the step budget (not at ceiling).

If the gate fails, families or budgets change on new dev seeds, as E0-a's §4 prescribed.

### 6.5 First measurable question

"At equal environment steps and equal solver work per step, does disagreement-driven experiment choice (ACTIVE)
identify hidden transition rules with fewer steps than random intervention (PASSIVE) and than confounded
observation (WATCH)?"

- **Primary:** rules identified at the step budget, summed over 12 dev worlds.
- **Secondary:** median steps to identification (censored at the budget); downstream goal success.
- **Decision:** ACTIVE − PASSIVE ≥ +3 rules identified in total and ≥ 0 in at least 8 of 12 worlds; ACTIVE −
  WATCH reported the same way.
- **Selection cost:** ACTIVE's hypothesis execution on candidate experiments is charged in v7 units against the same
  solver allowance.
- **Not addressed** by EDEN-0: transfer to abstract tasks (E0-a's part D was not usable) and open-ended exploration
  (RS1).

**Dependency:** SM-0 must show that REI can induce transition bodies of this size. Otherwise EDEN-0 measures
search reach again, as E0-a effectively did.

## 7. Sequencing across Tracks A, B and C

### 7.1 Dependencies

```
Track A (now): v7 merged -> LANG-2b Stage A passed, Stage B next -> STORE-GAP translation (Astra's decision)
                    |                     |                         |
Track C:      CURRICULUM-1 Phase 1        |                       FAIL-0 (captures) --go--> FAIL-1
              (runner only) --R1--> Phase 2 (C4, C5) only if order-sensitive
                                          |
Track B:      SM-0 (dev families, I1 + e_scan2 hypothesis) --go--> SM-1
                                          |
Track C:                                  +--> EDEN-0 E0-b headroom gate --pass--> ACTIVE vs PASSIVE vs WATCH
Track B (after literature review):        typed lists (kernel L) --> grid layer (M) --> ARC-subset study; graphs last
```

### 7.2 Order and reasons

| when | Track A | Track B | Track C | reversible? |
|---|---|---|---|---|
| now | LANG-2b Stage A closure (determinism replicate, restore) and Stage B (the measured solve-rate lever: Stage A passed at 1×, 4/13); STORE-GAP decision; CTX-2 Track R freeze (v7 is merged) | SM-0 family brief and authoring (dev) | CURRICULUM-1 Phase 1 (about $0.30-1.70); FAIL-0 design and diagnostic | yes |
| next, contingent | LANG-2b Stage B; STORE-GAP translation merged | SM-1 if SM-0 passes | FAIL-1 if FAIL-0 passes; CURRICULUM-1 Phase 2 if R1 shows order sensitivity; EDEN-0 E0-b after SM-0 | yes |
| after the literature review | adopting any curriculum or failure policy into the living lineage | typed-list kernel change, grid layer, ARC subset | EDEN-0 beyond identification (partial observability, transfer) | no, in practice |

### 7.3 Against the owner's priorities

- **Solve rate.** The levers with measured headroom are acquisition and representation: ORACLE-1's +59 acquisition
  gap; CPS's "representation, not compute"; CLASSIFY's 15 expressible but unreached F concepts; LANG-2b. Track C's
  experiments are scored on subsequent solve rate, but curriculum order is unlikely to move it much, since order
  acts only through acquisition. Track A should keep the largest share near term.
- **Comparison with language models.**
  - The ready path is list functions: the untouched `rule-list-functions` evaluation split (200 tasks, owner
    machine), and the proposed BIG-bench list functions split, against EXT-2's baseline (REI 31.7 % vs qwen3:4b
    44.2 %).
  - State machines (SM-0/SM-1) add a logic domain where a fair comparison is easy to set up: same visible examples,
    no hints, a language model's single answer against REI's verified program, scored on longer hidden sequences.

### 7.4 Effort allocation (a proposal, not an optimum)

Astra proposed core 35 %, cross-domain 20 %, failure and curriculum 20 %, EDEN-0 15 %, literature 10 %. Given the
evidence above, for the next two weeks:

| area | share | main items |
|---|---|---|
| Track A | 50 % | LANG-2b, STORE-GAP, v7, CTX-2 |
| Track C | 25 % | CURRICULUM-1 Phase 1, FAIL-0, EDEN-0 gate design |
| Track B | 15 % | SM-0; grid typing kept as a design note only |
| literature review | 10 % | as planned |

The shares should move toward Astra's once a Track B or C experiment passes its gate.

## Sources read for this document

- Code:
  - `rei/solver.py`, `rei/life.py`, `rei/study.py`, `rei/deduce.py`, `rei/work.py`, `rei/context.py`,
    `rei/admission.py`, `rei/intervene.py`;
  - `engine/exnihilo/cosmos.py`, `typed.py`, `positional.py`, `folds.py`, `substrates.py`, `worlds.py`;
  - `rei/induce.py` on the MBX branch (5789b3c).
- Results:
  - STUDY-1, LIFE-1, LIFE-2, CARRY-1, AB-1, CTX-1b, DEV-4, ADMIT-1, ORACLE-1 (RESULT.md);
  - `docs/status/2026-12-20-overnight.md` at `faa9458` (including LANG-2b Stage A: passed at 1×);
  - `experiments/LANG-2b-custodian/STAGE-A-RUN-NOTES.md`;
  - `docs/results-ledger.md`;
  - `docs/imported/exnihilo/STATUS.md` (M4A, CA2);
  - `docs/imported/exnihilo/from-other-branches/EDEN_E0A.explore-eden.md`;
  - `engine/PREREG_RS1.md`.
- Vision and state: `docs/VISION.md` §17, `docs/STATE-OF-REI.md`, `HANDOFF.md`.
- Two small local probes (kernel behavior on a list of lists; two `e_scan2` state machines). No jobs, no Verda.
  Nothing under `D:\automata-eval\` was opened.
