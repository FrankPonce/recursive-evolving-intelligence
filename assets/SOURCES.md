# Sources for the README graphics

All graphics are built by `assets/make_graphics.py` (`py -3.12 assets/make_graphics.py`), in a light and a dark
variant, as hand-written SVG with no external fonts or scripts. Checked against main `f362b45` on 2026-12-22.

## Network ("How REI thinks", `brain-*.svg`)

Status comes from `rei/defaults.py` (what each profile switches on). "Single shot" is `Rei(mode='single-shot')`, the
profile the scoreboard is measured with; "lifelong" is the default `Rei()`. Unmarked nodes are always on.

### Nodes

| node | file | mark |
|---|---|---|
| Examples | `rei/solver.py` (`Rei.solve(task, seconds)`: `task['cases']`) | |
| Types, routing | `rei/seqtypes.py`, `rei/lang_str.py`, `rei/sm_router.py` | |
| 1 Composition | `rei/compose1.py` | single shot |
| 2 Deduction, incl. relative comparisons | `rei/deduce.py` (`RELATIVE`, on via `rei/defaults.py`); body induction `rei/induce_sm.py`, constants `rei/const1.py`, witnesses `rei/witness_deduce.py` in single shot | |
| 3 Bidirectional, acquired witnesses | `rei/solver.py` (`bidir`), `engine/exnihilo/backward.py`, `engine/exnihilo/pulsar.py`; witnesses of checkpoint 14 (`rei/solver.py` docstring) | |
| 4 Recall (MAC/FAC) | `engine/exnihilo/macfac.py` (peer `macfac-v1`) | |
| 5 Concept graph | `engine/exnihilo/concept_graph.py` (peer `conceptgraph-v1`) | |
| 6 Decomposition | `engine/exnihilo/decompose.py` (peer `decompose-v1`) | |
| State machines | `rei/cover.py` (COVER-4) via `rei/sm_router.py`, `DEFAULT_SPECIALISTS` | single shot |
| Textbook | `rei/textbook.py`, `rei/knowledge/`, placement `last` in `rei/defaults.py`; tried after the stages when nothing fits | single shot |
| Operand scorer | `rei/neuro_c2.py` (`stage`), model `rei/neuro_c2_model.json`, `DEFAULT_NC2` | single shot |
| Policy | `rei/meta1.py`, model `rei/meta1_mh2_policy_v2.json`, `DEFAULT_META1` | single shot |
| Verifier | `rei/verifier.py`, model `rei/verifier_model.json` | single shot |
| Alternatives | `rei/multihyp.py` (MH2V: keeps alternatives after the first fit, verifier rerank only), `DEFAULT_SELECTION` | single shot |
| Check | `rei/solver.py` (`r['ok']`), kernel `engine/exnihilo/cosmos.py` | |
| Program | `rei/solver.py` (`{'program', 'via', 'ok'}`) | |
| Taught store | `rei/teach.py` (`teach_ctx` in `rei/defaults.py`, both profiles) | |
| Library | `rei/solver.py` (`lib_name`: `d_l` + SHA-256 prefix), bounded in lifelong by `rei/libbound.py` | |
| Consolidation | `rei/solver.py` (`Rei.consolidate`, `candidate_counts`) | lifelong |
| Solution memory | `rei/solver.py` (`Rei.learn` -> `semantic_memory.remember`), `engine/exnihilo/semantic_memory.py` | lifelong |
| Context memory | `rei/context.py` (active only after `configure(rei, ...)`) | opt-in |
| Lineage | `rei/life.py`, `engine/exnihilo/lineage.py` (`Rei(persistent=True)`, `Rei.commit`) | opt-in |
| Work meter | `rei/work.py` | |
| Rust core | `native/`, `rei/native_enum.py`, `rei/native_exec.py`, `rei/native_factorial.py` | when built |
| Kernel | `engine/exnihilo/cosmos.py`, limits `rei/limits.py` | |

### Edges

| edge | where in the code |
|---|---|
| Examples -> Types, routing (solving route) | `rei/solver.py` `Rei.solve`; `rei/seqtypes.py`, `rei/lang_str.py` |
| Types -> 1 Composition, then 1 -> 6 (solving route) | `rei/scheduler.py` (baseline stages in order: COMPOSE when on, deduce, bidir, the REI-best plan's peers) |
| 1 -> 2 -> 3 -> 4 -> 5 -> 6 (plan order; unused budget passes on; drawn as part of the solving route) | `rei/scheduler.py`; `rei/solver.py` docstring ("first fitting program wins; unused time passes on"); schedules in `rei/defaults.py` |
| Types -> State machines ("routes") | `rei/sm_router.py` (declared type or visible structure) |
| Search -> Alternatives -> Check -> Program (solving route) | `rei/multihyp.py` (alternatives after the first fit), `r['ok']` in `rei/solver.py` |
| Operand scorer -> Check ("candidates") | `rei/neuro_c2.py` `stage`: proposes programs on leftover allowance, accepted only if they fit |
| Policy -> Alternatives | `rei/meta1.py` (decides per task whether MH2 runs) |
| Verifier -> Alternatives | `rei/multihyp.py` (selector `verifier`: `rei/verifier.py` "reranks the kept groups, never abstains") |
| Program -> Solution memory ("remembered", learning route) | `rei/solver.py` `Rei.learn` -> `SM.remember` |
| Program -> Consolidation (learning route) | `rei/solver.py` `Rei.learn` appends to `solutions`; `Rei.consolidate` |
| Consolidation -> Library (learning route) | `rei/solver.py` `Rei.consolidate` (`self.library += new`) |
| Library -> the search region ("named entries, offered to every stage", learning route) | `rei/solver.py` (`lib` offered to the search; named entries `_named`) |
| Solution memory -> stages 4 and 5 ("recalled") | `engine/exnihilo/macfac.py`, `engine/exnihilo/concept_graph.py` read semantic memory |
| Taught store -> Library ("gated") | `rei/teach.py` `select_with_teach` |
| Context memory -> search ("activated", opt-in) | `rei/context.py` `activated`, used in `rei/solver.py` |
| Library -> Lineage ("saved", opt-in) | `rei/solver.py` `Rei.commit` (writes the library, memories and solutions as a checkpoint); drawn from the Library |
| Work meter, Rust core, Kernel (base layer) | `rei/work.py` (charges every stage), native enumerators, `cosmos.execute` |

The moving dots along the two routes are a CSS animation inside the SVG; they stop under `prefers-reduced-motion`, and
the still image carries the same information.

**Overlap check.** `make_graphics.py` records every line, border, node and text box it draws and stops if a text box
(approximate width) crosses a line or border, overlaps another text, or straddles a node. Edge labels sit on background
plates, so their own line may pass under them.

## Detailed block diagram (`components-*.svg`)

The same components as boxes, in the README's collapsed section. Status as in the node table above.

| node | file | status in the map |
|---|---|---|
| Examples in | `rei/solver.py` (`Rei.solve(task, seconds)`: `task['cases']`, visible input-output pairs) | default |
| Types and routing | `rei/seqtypes.py`, `rei/lang_str.py`, `rei/sm_router.py` | default |
| Search plan, shares of the budget | `rei/solver.py` (module docstring, "search plan"), `rei/scheduler.py`, schedules in `rei/defaults.py` | default |
| Deduction (incl. body induction, constants) | `rei/deduce.py`; `rei/induce_sm.py` (I1 + state-machine hypotheses), `rei/const1.py`, `rei/witness_deduce.py` in single shot | default (the extras single shot) |
| Relative comparisons | `rei/deduce.py` (`RELATIVE`, on by default in both modes via `rei/defaults.py`; `REI_RELATIVE=0` turns it off); `experiments/RELATIVE-1/RESULT.md` | default |
| Composition | `rei/compose1.py` | single shot |
| Bidirectional search with acquired witness functions | `rei/solver.py` (`bidir`), `engine/exnihilo/backward.py`, `engine/exnihilo/pulsar.py`, `rei/native_enum.py`; witnesses: checkpoint 14's certified PROP-1A witnesses (`rei/solver.py` docstring) | default |
| Recall (MAC/FAC) | `engine/exnihilo/macfac.py`, `engine/exnihilo/semantic_memory.py` (peer `macfac-v1`) | default |
| Concept graph | `engine/exnihilo/concept_graph.py` (peer `conceptgraph-v1`; graph reused uncharged since PEER-METER, `rei/defaults.py` `PEER_SHARE_DEFAULT`) | default |
| Decomposition | `engine/exnihilo/decompose.py` (peer `decompose-v1`), `rei/decompose2_patch.py` | default |
| State-machine specialist | `rei/cover.py` (COVER-4) via `rei/sm_router.py` (`DEFAULT_SPECIALISTS = ('D_COVER4',)`) | single shot, routed tasks only |
| Operand scorer | `rei/neuro_c2.py`, model `rei/neuro_c2_model.json` (`DEFAULT_NC2`) | single shot |
| Verifier | `rei/verifier.py`, model `rei/verifier_model.json`, used by `rei/multihyp.py` as MH2V (`DEFAULT_SELECTION`; "rerank only, never abstains") | single shot |
| Scheduling policy | `rei/meta1.py`, model `rei/meta1_mh2_policy_v2.json` (`DEFAULT_META1 = ('META1V2',)`) | single shot |
| Check | `rei/solver.py` (`r['ok']`), kernel `engine/exnihilo/cosmos.py` | default |
| Program out | `rei/solver.py` (`{'program', 'via', 'ok'}`) | default |
| Consolidation | `rei/solver.py` (`Rei.consolidate`, `candidate_counts`: subtrees scored count x (size - 1), list-to-list only) | lifelong (called by the learning loop) |
| Library | `rei/solver.py` (`lib_name`: `d_l` + SHA-256 prefix; named entries call earlier ones), bound in lifelong by `rei/libbound.py` | default |
| Solution memory | `rei/solver.py` (`Rei.learn` -> `semantic_memory.remember`), recalled by MAC/FAC and the concept graph | lifelong (learning off in single shot) |
| Context memory (dependency-complete) | `rei/context.py` ("active only after `configure(rei, ...)`; REI's default is unchanged") | opt-in |
| Taught store | `rei/teach.py` (`teach_ctx` in `rei/defaults.py`, both profiles) | default |
| Lineage | `rei/life.py`, `engine/exnihilo/lineage.py` (`Rei(persistent=True)`) | opt-in |
| Work meter | `rei/work.py` (virtual clock, counters, rates; native components charge identically) | default |
| Rust core | `native/`, `rei/native_enum.py`, `rei/native_exec.py`, `rei/native_factorial.py` (zero mismatches in differential tests, `native/README.md`) | default when built |
| Kernel | `engine/exnihilo/cosmos.py` (size, depth and fuel limits; `rei/limits.py`) | default |
| Search inside the learning loop | `rei/onerei.py` (ONE REI; failed its rule, opt-in) | off |
| Asking for lessons | `docs/research/when-to-ask.md` (ASK-1 design) | goal |
| A model of its own competence | `docs/research/self-1-brief.md` (SELF-1 design) | goal |
| EDEN world learner | `eden/`, `rei/worldmodel.py`, `rei/inhabit.py` (separate; nothing learned there reaches the solver) | separate, experimental |

## Banner (`banner-*.svg`)

The program on the right is the later task's answer in `assets/scripts/learning_loop.py`:
`h_filter(d_gt(x, d_k6(x)), d_l9238e22e(input))`, with `d_l9238e22e = h_map(d_mul(x, d_k3(x)), input)`, an entry REI
stored from its own earlier solutions (constants written as numbers).

## Worked example and learning loop

Made-up tasks only, run for real on 2026-12-22 (Python backend, deterministic work budget of 10 reference seconds; re-run on main `07eff90` with the same output):
`assets/scripts/worked_example.py` and `assets/scripts/learning_loop.py`, whose docstrings record the output. Both are
illustrations, not measurements. Under 5 s of wall time instead of the work budget, the learning loop's later task was
solved in one run and not in another.

## Results chart (`results-*.svg`)

Each value is checked by `make_graphics.py` against the record below (the run stops if the string is missing).

| value | record |
|---|---|
| 190 / 11, 207 / 12 (724 tasks, corrected recount) | `experiments/EXT-3/P0_ERRATUM.md` |
| 243 / 9 (after the audit fixes) | `experiments/AUDIT-FIXES/RESULT.md` |
| 246 / 9 (accounting `v8+graph0`, PEER-METER) | `experiments/PEER-METER/RESULT.md` |
| 259 / 10 (RELATIVE-1) | `experiments/RELATIVE-1/RESULT.md` |
| 300 / 10 (build 2, with the textbook) | `docs/build-log.md` |
| 34, 3, 3 of 160 (AB-2) | `experiments/AB-2-search-reach/RESULT.md` |
| 61 vs 93 of 127 (ARENA-1) | `experiments/ARENA-1/RESULT.md` |
| lifelong negative transfer | `experiments/LIFE-1-lifelong-transfer/RESULT.md` |
| +7 where +20 was required (ONE REI) | `experiments/ONE-REI/RESULT.md` |
| 18 vs 15 (CURRICULUM-2) | `experiments/CURRICULUM-2/RESULT.md` |
| 1 of 23, 5 required (SMALLER-LESSONS) | `experiments/SMALLER-LESSONS/RESULT.md` |
| most solves from developer-written stages | `docs/audit/2026-12-22-full-audit.md` (section 1, item 1) |

**Updating the scoreboard** (as was done for RELATIVE-1's 259 / 10): add one entry to `SCOREBOARD` and its
check to `DATA` in `make_graphics.py`, rerun it, and change the one scoreboard line in `README.md`.

## README text sources not in a chart

| statement | record |
|---|---|
| teaching hard concepts through small steps opened 1 of 23 that REI could not already solve; 5 needed; stopped | `experiments/SMALLER-LESSONS/RESULT.md` (on main since `f362b45`; K = 1 of 23, 2 chains completed, the control acquired one of them) |
