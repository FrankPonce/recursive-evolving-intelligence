# STORE-GAP: knowledge REI constructs but cannot keep (2026-12-20; LABELLED DIAGNOSTIC; design only)

**Origin.** CAPABILITY-0 found that programs built with REI-best-only operators cannot be stored, recalled, activated
outside REI-best, or consolidated. This diagnostic sizes the loss in real trajectories and evaluates three remedies on
the actual lost programs. **No solver behavior changes.** The only code change is a recorded-only hook,
`rei.solver.LIBRARY_REJECT_HOOK` (default `None`), that makes the consolidation filter's silent rejections countable.
The test suite passes: 119 OK.

**Data.** The final-session checkpoints of the three A0/S0 trunks (LOCAL+MEM+ACT, native2, 8 sessions each): two
spent-F streams and one development stream. REI's own programs and visible cases only.

**Method** (`store_gap.py`, self-check passes; output `results/store_gap.json`):
- A lost program is one in REI's experience pool (`Rei.pool`: program, component, visible cases) that is not in the
  procedural store.
- For each lost program, every remedy is tested by validation on the program's own visible cases, plus equality with
  the original on 60 probe inputs.
- Library rejections are counted by replaying `candidate_counts` on the final solutions with the hook set.

## Results

**1. Lost programs (store rejections).**

| trajectory | experience pool | store | recorded store rejections | distinct lost programs |
|---|---|---|---|---|
| F0-F3 (spent F) | 101 | 69 | 2 | 1 |
| F4-F7 (spent F) | 89 | 55 | 1 | 1 |
| S0-S3 (development) | 108 | 64 | 4 | 3 |

- **All 5 distinct lost programs are macfac-v1 solutions using `e_scan0`**, running maximum or running sum variants
  (sizes 4-5).
- In development, the same running-maximum concept was solved in three sessions (S2A, S1B, S2B) and kept none of the
  times.
- The loss is small in count, but it is REI repeatedly re-deriving a concept it cannot retain.

**2. Library candidates rejected silently by consolidation's type filter** (now counted):

| trajectory | type mismatch | unknown operator | unknown names: activated memory (`d_m…`) | unknown names: REI-best-only operator |
|---|---|---|---|---|
| F0-F3 | 25 | 43 | 50 | 1 |
| F4-F7 | 26 | 17 | 16 | 1 |
| S0-S3 | 25 | 54 | 64 | 3 |

- "Type mismatch" covers subtrees whose output is not a list. That rejection is expected.
- **A second silent gap: most "unknown operator" rejections are candidates that call an activated memory.** Activated
  memories are installed only while a task is solved, not at consolidation. Abstractions built on top of recalled
  memories therefore never enter the library vocabulary.
  - The procedural store does keep the whole solution, with the memory as a private dependency.
  - But library-level recursive abstraction over memories is blocked.
  - This bears directly on recursive acquisition, and is reported as a finding for design. It is not assumed to be
    unintended: CTX keeps memories private by design.

**3. Remedies, evaluated on the 5 lost programs.**

| remedy | keeps | evidence | what it changes | risk / guard |
|---|---|---|---|---|
| **translation** into base-stage operators (exact rewrites of the scan / fold family: `e_scan0` → `e_scan2`, `e_fold0` / `e_reduce` → `d_last` of `e_scan2` / `e_scan2h`; amended: `e_mapn` / `e_filter` over pairs → `e_mapi` / `e_filteri`) | **5 / 5** | every translation validates in the store environment and equals the original on probes; exact also on empty and negative lists | only `context.store`: a rejected program is translated and stored. Search, recall and activation are unchanged | sizes grow from 4-5 to 12-13 nodes (within caps). Covers the scan / fold family and (amended) pair-row operators; no exact base form for `e_map`, `e_fold2(h)`, `d_div`, `d_floor` |
| **stage-tagged memories** (store the constructing environment; execute the memory in it at recall and activation) | 5 / 5, and every operator | all 5 validate in `reibest:macfac-v1` | recall and activation enter REI-best's context, including strict-v1 semantics, per memory call | per-call cost; semantics differ by stage; native-kernel path changes. Needs a guard on recall cost and determinism |
| **common environment** (base stages get REI-best's operators) | 5 / 5, and every operator | all 5 validate in the union environment | deduce, bidir, store, recall and consolidation tables grow from 66 to 76 operators and from 9 to 17 higher-order operators | changes search branching everywhere; strict-v1 mismatch. Needs the full branching guard; the largest risk |

**Amendment (later on 2026-12-20): pair-row operators also translate exactly.** The const-compose session (a0c6084)
observed that `e_mapn(f, zip(A, B))` equals `e_mapi(f[input := d_tail(flatten(input))], zip(A, B))`. COMPOSE-1 emits
that form by default.
- **Verified here independently** (`store_gap.py --check`): 0 output or error mismatches over 6 row programs × 203
  random inputs, including empty, singleton and negative lists. The 6 programs cover:
  - `e_mapn` over `zip` and over `adjacent`;
  - `e_filter` over `zip` (to `e_filteri`);
  - a nested program combining the scan translation and the row translation.
- **Restricted to row-producing arguments** (`zip`, `adjacent`). On a list of plain numbers the original raises and the
  rewrite would not, so no translation is offered there.
- **Not covered:** `e_map` (row → row; an `e_mapi` body must return a number), `e_fold2` / `e_fold2h` (pair-valued
  result), `d_div`, `d_floor`.
- **One semantic caveat:** REI-best runs under strict-v1, the base stages do not. A translated program can return a
  value where the strict original would abort on a resource check. That divergence lies outside both programs'
  successful outputs.

**Translation therefore covers everything observed so far:** the 5 lost `e_scan0` programs, and COMPOSE-1's
`e_mapn ∘ zip` compositions. Stage-tagged memories are needed only for `e_map`, the pair-valued folds and
`d_div` / `d_floor`.

**Recommendation (design; for the owner and Astra; revised by the amendment):**
1. **Translation first:** the cheapest remedy with a clear guard. With the switch off, REI is byte-identical. With it
   on, only stores that would have been rejected change. The guard measures downstream reuse of the recovered concepts
   at equal work. It recovers everything observed so far.
2. **Stage-tagged memories only for what translation cannot express:** `e_map`, `e_fold2(h)`, `d_div`, `d_floor`.
   *(Originally recommended for COMPOSE-1's `e_mapn ∘ zip` programs, which the amendment shows are translatable, and
   which COMPOSE-1 already emits in base form.)*
3. **The activated-memory library gap** is a separate design question for recursive acquisition. One option mirrors
   the store: a library candidate may carry the memories it calls as private dependencies. Needs its own preregistered
   test.
4. **A common environment last,** and only behind the full branching guard.
