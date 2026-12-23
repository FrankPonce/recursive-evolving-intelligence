# CAPABILITY-0: what REI can actually use, per solver stage (2026-12-20; LABELLED DIAGNOSTIC, development state)

**Why.** Several earlier diagnostics wrongly concluded that something was unavailable, because they did not exercise
REI's complete operator environment. Astra asked for a machine-generated inventory, and for one question in
particular: can REI learn a program using one stage's operators and invoke it outside that stage?

**How.**
- `stages.py` enters each stage's environment through the same context managers the solver stage uses. It doubles as
  the shared, stage-aware installation helper for future probes. The union environment is for labelled
  expressibility diagnostics only.
- `capability.py` records each stage's operator tables. For every operator it generates a witness program from the
  signature and checks it executes in the operator's home stage. It then probes the witness through:
  - execution in every stage;
  - `context.store` on a private copy of a captured development REI;
  - recall (`context.run`);
  - activation, called from deduce and from decompose-v1;
  - the library type filter (consolidation);
  - a checkpoint pickle and restore;
  - the native kernel.
- Self-check passes.
- Outputs: `results/capability_inventory.json` (every operator: signature, defining module and line, stages, witness,
  per-stage results) and `results/capability_matrix.md`.

## Results

**Stage environments (machine-recorded):**

| stages | operators | strict semantics | higher-order operators |
|---|---|---|---|
| deduce, bidir, store, recall, consolidate | 66 | none | `h_map`, `h_filter`, `e_mapi`, `e_filteri`, `e_mapw`, `e_filterw`, `e_scan2`, `e_scan2h`, `e_fix` |
| REI-best: macfac-v1, conceptgraph-v1, decompose-v1, decompose-v2, decompose-v2-nd | 76 | **strict-v1** | the 9 above + `e_fold0`, `e_reduce`, `e_scan0`, `e_fold2`, `e_fold2h`, `e_map`, `e_mapn`, `e_filter` |

**Operators that exist only in REI-best's stage** (10): `d_div`, `d_floor`, `e_fold0`, `e_reduce`, `e_scan0`,
`e_fold2`, `e_fold2h`, `e_map`, `e_mapn`, `e_filter`.
- These include the folds and scans, and the row operators that make element-wise combination of two lists possible
  (`e_mapn` over `zip`).
- REI-best also runs every operator under strict-v1 checks, so operator semantics can differ between stages.

**The cross-stage answer: no.** A program built with a REI-best-only operator:

| path | result |
|---|---|
| executes in the stage that built it | yes |
| `context.store` (procedural memory) | **rejected: "not executable in REI context"** (validation runs in the base environment) |
| recall (`context.run`) | **unknown operator** |
| activated, called from deduce or bidir | **unknown operator** |
| activated, called from decompose-v1 | works (but it could never have been stored) |
| library type filter (consolidation) | **rejected** (unknown operator), silently, with no counter |
| checkpoint restore | n/a: nothing was stored |

This holds for every REI-best-only operator with a list witness (`e_scan0`, `e_mapn`, `e_fold2`, `e_fold2h`). The
others (`e_fold0`, `e_reduce`, `e_map`, `e_filter`, `d_div`, `d_floor`) share the same installation, so the same
outcome follows.

**Programs built with base-stage operators survive every path:** store, recall, activation from either stage, library
filter and checkpoint restore. That covers all 9 base higher-order operators (`h_map`, `h_filter`, `e_mapi`,
`e_filteri`, `e_mapw`, `e_filterw`, `e_scan2`, `e_scan2h`, `e_fix`) and the structural operators.

**It happens in real trajectories.** The trunk checkpoints of the A0/S0 runs record store rejections:
- the two spent-F streams: 2 and 1 solved programs rejected;
- the development stream: 4 rejected;
- all 7 found by REI-best's macfac-v1 peer using `e_scan0`, and rejected as "not executable in REI context".

REI solved those tasks and could not keep the solutions. Library candidates containing such operators are excluded
silently, with no count.

**Native support:** 72 operators run natively where installed. 5 are Python-only: `d_div`, `d_floor` (REI-best) and
3 text operators (`words`, `lines`, `lower`).

**Resource limits (from code):**
- at most 48 nodes and depth 9 per program;
- 256 node visits of fuel per execution;
- expansion depth 24.

REI builds constants from digits: 10 costs 5 nodes, 13 costs 8, 25 / 37 / 99 / 100 cost 11, 128 / 250 cost 17, and
999 costs 20.

## Reassessment of earlier findings affected by incomplete operator installation

| finding | affected? | status |
|---|---|---|
| EXPR-1 "24 tasks need zipWith" | yes (base context only) | **retracted**: `e_mapn ∘ zip` exists in REI-best's stage (`ZIPWITH-GAP.md`) |
| EXPR-2 "A1 only" readings (3 F never-held) | yes | reclassified as expressible, in REI-best's stage only, and therefore **not storable** |
| CLASSIFY brief §3 | yes (said two-list combination unavailable) | corrected; the classification's "with_A1" answers mean expressible via `e_mapn ∘ zip` |
| CLASSIFY-V verifier | yes (base context only) | fixed; custodian re-verification done: 24 / 37 verified (ACQUIRE-1-EVIDENCE §5e) |
| CLASSIFY "no" / "uncertain" readings (11) | possibly (old brief §3) | re-classified with the corrected §3 by two fresh classifiers (11 / 11 agreement): none becomes expressible with REI-best's operators (no 10, with_other 1) |
| CPS-FULL (full solver) | no | runs the real solver in every stage |
| CPS (deduce + probes) | no | deduce-stage by design |
| analyst K_TASK injection | no | injected concepts are first-order operators, installed in every stage |
| A0 / S0 / cascade | no | real solver |
| acquirability coverage matching | no | REI's store cannot hold REI-best-only programs anyway |

## What this means

1. **A construction-consolidation gap.** REI's strongest reasoning stage can build programs that REI cannot store,
   recall, activate in other stages, or consolidate.
   - Today this costs few programs: 7 in 3 trajectories.
   - It caps any mechanism that constructs with REI-best's operators. COMPOSE-1's `e_mapn ∘ zip` compositions, folds
     and scans would all be lost at storage.
   - Candidate remedies (design only, each needing a guard):
     - **stage-tagged memories:** store the constructing environment with the program, and execute it in that
       environment at recall and activation, as `reasoning.executor(peer, g, program)` already does for verification;
     - **a common environment:** install REI-best's operators in the base stages too. This changes deduce's and bidir's
       branching and semantics (strict-v1), so it needs the branching guard;
     - **translation** into base-stage operators where an equivalent exists.
2. **LANG-2b's targets are safe.** Window, index, filter, map and two-number-scan programs use base-stage operators,
   which survive store, recall, activation, consolidation and checkpoint restore. Programs induced at deduce time
   will be storable and reusable. That is a precondition of the preregistered reuse measures, now verified.
3. **COMPOSE-1 must solve storage first** if it constructs with `e_mapn ∘ zip`. Otherwise its programs can count only
   as immediate solves, never as acquisition. This is recorded for the COMPOSE-1 design.
4. **Future probes use `stages.py`.** A probe states its stage. Union results are labelled as diagnostics and never
   read as any stage's capability.

## Additions from other sessions (2026-12-20)

- **Native-support column and cap table** (native session, a8f5233 on `claude/native-factorial-fd3a1f`;
  `experiments/CAP-1/native_support.py`). They are generated from the live environments under the native3
  configuration (EXTENDED_HIGHER).
  - Counts: REI's own stages see 70 operators and REI-best peers 80 (here: 66 and 76, from a different extension
    configuration).
  - **The same 10 operators exist only in REI-best.**
  - The Rust kernel is native for every operator except `d_div`, `d_floor`, `lines`, `lower`, `words` (Python
    fallback). Learned entries called by name are always Python functions in the kernel.
  - Strict-v1 pre-call checks abort to the exact Python path.
  - Caps per operator are configurable per stage (`rei/caps.py`).
- **CAP-1A** (custodian, 4c9fa18): relaxing the kernel caps adds only 2 of 37 classifier witnesses. Caps are rarely
  the binding limit, so the construction-consolidation gap (STORE-GAP) and representation remain the main levers.

