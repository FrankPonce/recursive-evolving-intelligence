# COMPOSE-1: two-branch synthesis by complement lookup (design and development preregistration)

**Status:** design and development prototype. The dev-screen rule in §6 was frozen on 2026-12-20, before any screen
result existed (the only runs before freezing were a 15-task mechanics smoke and the switch-off identity check).
Development material only. No living-lineage change, no confirmatory run, sealed families untouched. Approved as P1.
Measured separately from CONST-1 (`const-1-proposal.md`).

**Scope against LANG-2b (MBX session):**
- LANG-2b (`docs/research/lang-2b-prereg.md` on `claude/mbx-ii-proposal`, `rei/induce.py`) owns higher-order *body*
  induction (windows, index, filters).
- COMPOSE-1 owns *two-branch composition* with existing operators.
- They meet at one interface, `compose1.BODY_SYNTH(rows, targets) -> body | None`: synthesize a row body from local
  constraints (a_i, b_i, y_i). LANG-2b's synthesizer can be installed there without changing either search (§8).

## 1. Problem

EXPR-1: 46 of 98 unresolved F tasks are expressible now, 24 of them via `e_mapn` over `zip` (REI-best's typed row
operator) and 22 directly. They are search or composition failures, not language gaps. A two-branch program
`COMBINE(A(x), B(x))` is out of reach of bottom-up enumeration once |A| + |B| + the combinator exceed about 3 levels.

Unrestricted pairing tries |pool|² pairs: with a pool of about 8,000 small list programs, that is 64 M pairs per
combinator.

## 2. Audit of what exists (reused, not rebuilt)

| infrastructure | what it already does | reuse |
|---|---|---|
| `exnihilo/backward.py` | Forward behaviour table (behaviour → smallest program) from an enumerator's value cache (`build_table`). Goal-directed search with certified witnesses: inverse, decompose, and one-sided (derive the other argument from y and one argument, then look it up). Fused pool scans, a length-indexed retrieval (`Selective`, `index=True`), operation budget (`tick`, charged as `witness_ops`). | `build_table` for the pool. The complement-lookup pattern is exactly the one-sided witness pattern. `Backward.solve(B, 1)` resolves complements that are not in the table (switch `witness`). |
| REI's active witnesses (checkpoint 14) | 15 certified: add / subtract / pair / d_cons / d_snoc one-sided, d_cons / d_snoc / pair decompose, reverse / d_single inverse | used through `Backward` (no witness covers `concat` or `e_mapn ∘ zip`, hence COMPOSE-1) |
| `exnihilo/concept_graph.py` | Typed reachability over unary concepts, chain checks, one-hole macros | not used for two-branch structure (unary chains only); learned concepts enter COMPOSE-1's pool directly (§3) |
| `exnihilo/typed.py` | `e_map` / `e_mapn` / `e_filter` row operators (REI-best stages) | `e_mapn(body, zip(A, B))` under `rep='typed'` only, installed only while COMPOSE-1 verifies or executes |
| `exnihilo/positional.py` (language v2, REI's own stages) | `e_mapi` (body sees [i, x], any element) | default carrier of the element-wise combination (§3) |
| `exnihilo/decompose.py` | Map / filter / aggregate goals over a forward table, element-body synthesis | unchanged; COMPOSE-1 adds the binary combinators it lacks |
| `rei/solver.py` named abstractions, `rei/context.py` activation | Library entries and activated memories as named operators during a solve | pool entries (switch `concepts`) |

## 3. Mechanism (`rei/compose1.py`)

A REI-side stage before REI's plan (share `SHARE` = 0.10; unused time passes on to the unchanged plan):

1. **Pool.** A forward `search.Enumerator` (REI's bidir enumerator class, in REI's own substrate, with the offered named
   abstractions as operators) runs for `FORWARD` = 0.5 of the stage.
   - A fitting trial is returned directly (route `forward`).
   - The behaviour table comes from `backward.build_table`.
   - Learned concepts (offered library entries; under CTX, the working vocabulary plus activated memories) are
     executed on the inputs and added as entries (switch `concepts`).
2. **Output-signature index.** List entries are bucketed by per-case length vectors. A branch is visited only if its
   lengths fit:
   - concat: len(A_c) ≤ len(y_c), and A must be a proper prefix or suffix;
   - `e_mapn ∘ zip`: len(A_c) = len(y_c), integer elements.
   - Switch `index` off scans the whole pool for the same candidates (the indexing ablation).
3. **Complement lookup.** The other branch's required outputs follow from y and A, followed by one table probe:

   | combinator | required B |
   |---|---|
   | concat (A first) | B_c = y_c[len(A_c):] |
   | concat (A second) | B_c = y_c[:len(y_c) − len(A_c)] |
   | `e_mapn(sum, zip(A, B))` (a + b) | b = y − a |
   | `e_mapn(d_head∘delta, zip(A, B))` (b − a) | b = y + a |
   | `e_mapn(d_head∘delta, zip(B, A))` (a − b) | b = a − y |
   | `e_mapn(d_product, zip(A, B))` (a · b) | b = y / a, only when exact and a ≠ 0 |

   The row bodies are 2-3 nodes (`sum`, `d_product`, `d_head(delta)`) instead of 5-node head/last forms.

   **Representation (switch `rep`, default `base`).** CAPABILITY-0 / STORE-GAP (main 5376b38, 5635915) found that
   programs using REI-best-only operators (`e_mapn` among them) cannot be stored, recalled, activated or kept in the
   library. COMPOSE-1 therefore emits the element-wise combination in REI's own language:

       e_mapi(f[X := d_tail(flatten(X))], zip(A, B))

   `e_mapi`'s element is [i, row], and `d_tail(flatten([i, row]))` is the row for every list row. The form is exactly
   `e_mapn(f, zip(A, B))` wherever the latter is defined: a kernel check over 15 program pairs × 200 random inputs gave
   0 mismatches in outputs and errors. It costs 2 more nodes per row read, and needs no stage tag. `rep='typed'` emits
   `e_mapn` (arm P-typed, an ablation). The same rewrite should translate `e_mapn` into `e_mapi`, and `e_filter` into
   `e_filteri`, wherever their bodies return a number or a boolean (`e_filter` silently drops a non-boolean result,
   `e_filteri` raises). That bears on STORE-GAP's translation-first remedy (forwarded to the main session). Only the
   `e_mapn ∘ zip` case was kernel-checked here.
4. **Certified inverse witnesses** (switch `witness`): a complement that misses the table becomes a backward goal for
   `Backward.solve(B, 1)` with REI's active witnesses, at most `WIT_GOAL_OPS` = 400 operations per goal.
5. **Bounded pairing** (switch `pair`; an ablation, never the mechanism): the `PAIR_K` = 12 smallest length-matched
   entries are paired, and `BODY_SYNTH` proposes a row body from (a_i, b_i, y_i). The default vocabulary: +, ·, −,
   max, min, mod and a²−b.
6. **Verification:** every candidate program is executed on all visible cases by the kernel, with `e_mapn` installed.
   The returned `ok` re-installs the same context.

**Work and memory:**
- Enumeration charges `generated` / `executed` as in bidir.
- Index insertions, prefix / suffix checks and table probes charge `witness_ops`. Backward's own ticks are charged by
  the patched `Backward.tick`.
- Complement arithmetic charges `visits_logical` per element.
- Kernel verifications are metered executions; clock reads are charged solver clock reads.
- Memory is recorded per solve: table entries, list entries, buckets, table key bytes. A `--tracemalloc` run adds
  peak bytes; that is real cost only and never affects charged work.

**Integration:**
- A scoped patch of `Rei._solve`. With S off nothing is patched; the switch-off identity is checked in §6.I.
- Learning: with `rep='base'`, every COMPOSE-1 program (concat or `e_mapi ∘ zip`) is in REI's own language, so the
  library, semantic memory and CTX's procedural store accept it like any program. With `rep='typed'`, `e_mapn`
  programs share REI-best's construction-consolidation gap.

## 4. Guards

- **Branching.** No new operator enters any enumerator. `e_mapn` is installed only during verification.
- **Pairing.** The candidate count is linear in the pool (one probe per branch candidate and combinator); bounded pairing is an
  ablation, off by default.
- **Occam.** Branch candidates are visited smallest-first (size, then canonical dump). The first verified program wins.
- **Trivial splits** are excluded: A empty, or A = y.

## 5. Arms (Stage A, same fixed-state protocol as CONST-1 §5)

| arm | switches | role |
|---|---|---|
| B0 / B1 / OFF | as CONST-1 | incumbent / strongest fixed schedule (DECOMPOSE) / identity |
| P-S | S, concat, zipn, index, concepts | the mechanism |
| P-noidx | P-S with index off | indexing ablation (same candidates; more charged scans) |
| P-concat / P-zipn | one combinator each | attribution |
| P-wit | P-S + witness | certified-witness complements |
| P-pair | P-S + pair | pairing ablation |
| P-typed | P-S with rep='typed' (`e_mapn`) | representation ablation (same search; storability differs) |
| B1+P-S | P-S on DECOMPOSE | interaction (reported) |

## 6. Preregistered gates (frozen 2026-12-20)

Material: all 592 development tasks, 10 s allowance; definitions as CONST-1 §6.

**I. Integrity:** as CONST-1 §6.I, with P-S as the determinism replicate.

**II. Verdicts:**

| claim | contrast | pass |
|---|---|---|
| mechanism | P-S vs max(H(B0), H(B1)) | H − max ≥ +3; positive in ≥ 2 of 4 streams; no stream negative by more than 1; WF delta vs B0 ≤ +2; losses vs B0 ≤ max(1, 5 % of H(B0)) |
| indexing pays | P-S vs P-noidx | P-S's median charged units on tasks both solve ≤ P-noidx's, and H(P-S) ≥ H(P-noidx). Reported: visited entries per run |
| witnesses | P-wit vs P-S | net ≥ +1 and no regression (losses ≤ max(1, 5 %), WF delta ≤ +2); else the switch stays off |
| pairing | P-pair vs P-S | reported only (ablation) |
| memory guard | P-S vs B0, tracemalloc subsample (every 4th task) | median peak bytes ≤ 2 × B0's; a failure blocks Stage B until the pool is capped |

**III.** Pass → Stage B (CTX trajectories, LANG-2b §5.2's rules, including downstream reuse before any acquisition
claim). Inconclusive: an integrity failure, or fewer than 500 of 592 tasks completed in every arm.

**IV. Reported regardless:** per-arm tables by stream and level; routes; the `how` of each COMPOSE solve (forward,
prefix, suffix, complement, pair); probes, hits and verifications per run; table sizes and key bytes; the B1 + P-S
interaction.

## 7. Prototype status and smoke (2026-12-20)

`rei/compose1.py` unit checks on synthetic tasks, at 3 s and the default pool of about 9,200 forward trials (7,720 list
entries):
- **x + reverse(x):** found by complement (a + b), 5 probes, 1 verification.
- **running sum − reverse(x):** found by complement (b − a), 12 probes.
- **sort(x) ++ reverse(x):** found by the forward pool itself.
- **tail · delta:** not found. Its zeros block exact division; that is pairing's or LANG-2b's territory.
- **Index off:** visits all 7,720 entries instead of about 6,600 (concat) and probes the same complements.
- **Witness:** finds alternative, larger complements.

Smoke: `experiments/CONST-COMPOSE-1/SMOKE.md`.

## 8. Interfaces kept open, and follow-ups

- **Ownership (main session's table, 2026-12-20):** CONST-1 and COMPOSE-1 belong to this session. LANG-2b and
  CAPABILITY-0 / STORE-GAP belong to MBX, CAP-1 to the native session. Verda, custodian material and merges belong to
  main.
- **Storage path:** with `rep='base'` no stage-tagged memories are needed (§3). Stage B diagnostics count library
  rejections through MBX's recorded-only `rei.solver.LIBRARY_REJECT_HOOK` once it is on main. Stage A does not learn.
  The activated-memory consolidation gap (`d_m…` callers) is MBX's separate question and is not addressed here.
- **Body synthesis:** `default_body_synth` is a stand-in, to be replaced. Switch `synth='induce'` routes the pairing
  ablation through LANG-2b's `rei.induce.synthesize` (MBX 5789b3c): rows [a, b] become variables d_head / d_last of the
  row. It is a no-op until rei/induce.py is merged.
- **CONST-1 as a plug-in to `synthesize`:** `const1.synthesize_with_const(induce.synthesize)` puts C's constraint
  pre-pass (`const1.solve_body`) and B's data constants in front of I1's enumeration. That allows I1 vs I1+CONST to be
  measured with A / B / C still separate switches.

- **Partial-constraint lookup** (wildcards where a = 0 under ·, or where max / min leave b unconstrained): an index over
  partial vectors. A follow-up, not in this screen.
- **Native parity:** the stage uses the Python enumerator. A native pool (NATIVE-2's enumerator) and native probes come
  via the main session, after Stage A.
- **Placement:** the stage runs first. Running it after deduce (deduce solves the easy tasks cheaply) is a pre-named
  variant for Stage B if Stage A passes.
