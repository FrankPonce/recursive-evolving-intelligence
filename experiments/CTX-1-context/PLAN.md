# CTX-1: can persistent procedural memory and contextual working vocabularies coexist without negative lifelong transfer? (development plan)

Written 2026-12-18 and frozen at this commit, before any full CTX-1 run.
- Approved: the owner and the advisor (Astra), with Astra's 10 amendments of 2026-12-18.
- Design: `docs/research/contextual-library-proposal.md`.
- Code: `rei/context.py`, `Rei._solve_ctx`; REI's default is unchanged (CTX is active only after `context.configure`).
- Tests: `tests/test_context.py` (5 tests), full suite 32/32.

**Milestone: positive lifelong transfer.** Under a fixed 10 s reasoning budget per task, experience from earlier
contexts should make REI better on later ones, new and returning, than a fresh start, and better than keeping
everything active.

## Why

ADMIT-1 found that keeping everything active costs −16 against fresh starts and that admission halves the damage (−7).
Its dependency audit found that the procedural-only arm imported 33 of 87 memories: 30 named dependencies were
missing. CTX-1 fixes the representation first:
- every memory is dependency-complete;
- searchable operators and execution-only dependencies are separate;
- the working vocabulary is local to a context.

It then asks whether context-local vocabularies with persistent memory transfer positively.

## Knowledge representation (`rei/context.py`)

- **W_search:** operators the search may enumerate. This is the context's working vocabulary plus at most r
  temporarily activated memories.
- **W_exec:** W_search plus private dependencies, resolved only through the kernel's `lib` argument of
  `cosmos.execute`. No enumerator, deduce stage or concept graph reads it. A test asserts that private dependencies
  are never in `cosmos.OPS` during or after a solve.
- **Procedural store:** every solved experience is kept as the program plus the bodies of every named entry it calls,
  transitively. That includes a temporarily activated memory the solution called, which becomes a private dependency.
  - Each memory is stored only after replaying on its visible cases.
  - Rejections are counted by reason: kernel limits, missing dependency, fuel, not executable, does not reproduce.
  - Memories persist and reload (tested).
- **Recall:** in-scope memories are run on the task's visible inputs and ranked by behavioral similarity. An exact fit
  is applied directly (via `recall`).
- **Activation:** the top-r recalled memories (ACT), or r memories drawn at random from the same scope (RAND, the
  size-matched control). Each is installed as one searchable `d_m<id>` operator for that task only. r = 4.
- **Identical in every arm, FRESH included:**
  - the within-context library (consolidation after L0, L1, L2 into the context's vocabulary, no probation);
  - the solver (deduce, bidir, REI-best BESTD);
  - acquired programs never enter the engine's semantic memory (its preloaded corpus is unchanged).

## Material (amendment 8)

Four new two-session families, S0-S3, written blind by Sonnet from `brief-v3`. Each has six hidden concepts and two
complete task sets, A and B. Every B task is genuinely new: a different task over the same concepts. Each session
holds L0 12, L1 12, L2 20, L3 20 and 10 controls, 74 tasks in all. All 8 sessions were materialized with nothing
dropped. The implementer has not read the tasks.

**Stream** (sessions in order; `name:identity`):

S0A:S0, S1A:S1, S2A:S2, **S0B:S0**, S3A:S3, **S1B:S1**, **S2B:S2**

- Unrelated (new) contexts after the first: S1A, S2A, S3A.
- Related (returning) contexts: S0B, S1B, S2B.

## Session protocol

1. Returning identities only: a **cold-start** evaluation of L1-L3 with learning off, before any learning (amendment 2).
2. **Learning:** L0, then L1, then L2. REI learns each solution; consolidation runs after each level.
3. **Evaluation:** L3 and controls with learning off.

REI sees visible cases only; hidden cases only score.

**Oracles (amendment 3):**
- Every lifelong arm is told when a session starts (the context-boundary oracle).
- Only RESTORE is told the context identity (the identity oracle).
- No arm ever receives author concept identities, the `uses` annotations or reference code.

## Arms (amendment 6)

| arm | vocabulary | recall scope | activation | oracles |
|---|---|---|---|---|
| FRESH | a new REI per session: local | session | none | — |
| ALL | everything ever learned is searchable (REI before CTX-1) | all | none | boundary |
| MEM | **no named library at all** | all | none | boundary |
| LOCAL | per session | session | none | boundary |
| RESTORE | per context identity, restored on return | session | none | boundary + identity |
| LOCAL+MEM | per session | all | none | boundary |
| **LOCAL+MEM+ACT** (**primary**) | per session | all | top-r recalled | boundary |
| LOCAL+MEM+RAND | per session | all | r random from the same scope | boundary |

- **MEM, clarified:** a memory-only learner. It has no named library even within a context: persistent,
  dependency-complete recall and nothing searchable. It is the one arm whose within-context mechanism differs, on
  purpose: it asks whether memory alone is enough. LOCAL+MEM is the arm that adds memory to the local library.
- **LOCAL+RESTORE** (amendment 1) is the RESTORE arm: a local vocabulary that is saved per context and restored when
  the context returns.

## Pre-freeze checks (done; amendments 4, 5, 7)

**Binding check, local:** tuned-on G0(X), J0(Y), K0(Z), G0 again(X); 1 s per task; full-size families.

| check | result |
|---|---|
| ACT vs RAND activate different memory sets | **340 of 344** eligible tasks differ |
| in-scope memories at session starts (ACT) | 0, 18, 26, 29 (store sizes are realistic, unlike ADMIT-1's 14 vs topk 24) |
| RESTORE vocabulary at each session's first task | 0, 0, 0, **12** at the return of X (a local arm has 0) |
| "missing dependency" rejections | **0** in every arm |
| solutions that called an activated memory, stored with it as a private dependency | ACT 5, RAND 1 |
| fuel failures | 0 |
| remaining rejection | 1 per arm in ACT and RESTORE, the same task: a macfac-v1 program using `e_mapn` / `adjacent`, which exist only in macfac's own substrate. It is correctly not storable; the effect is identical across arms. |

**Two defects were found and fixed by these checks before freezing:**
1. **A prefix test for named entries.** `store` treated every name beginning with `d_l` as a library entry. The base
   operator `d_last` shares that prefix, so every solution using `d_last` was rejected as a missing dependency. Names
   are now matched exactly: `d_l` + 8 hex digits for library entries, `d_m` + 10 hex digits for activated memories.
   `d_max`, `d_min`, `d_mod` and `d_mul` share the `d_m` prefix. Regression test: `test_store_names_exact`.
   - The ADMIT-1 dependency audit (`audit/depaudit.py`) uses the same prefix test, but none of its 87 pool programs
     uses `d_last`. With the prefix test and with exact matching it finds the same 44 referencing items and the same
     30 names, so the ADMIT-1 numbers are unaffected.
2. **Activated memories could not be stored.** A solution that called a temporarily activated memory was replayed
   after the activation ended and rejected as not executable. This biased the experiment against the activation arms
   (ACT lost 5 of its own solutions). The activated memory is now stored as a private dependency (tested).

**Runner smoke (local):** S0A, S1A, S0B at 1 s, 2 tasks per level, all 9 jobs:
- 0 errors, 0 soft errors, 0 rejections;
- ACT vs RAND activated sets differ on 23 of 35 tasks even with tiny stores.

## Measures

Per arm and session:
- L1-L3 hidden-valid solves (learning phase L1-L2, plus evaluation L3);
- cold-start L1-L3 on returning sessions;
- controls;
- mean W_search and mean W_exec;
- recalled memories applied directly; solutions that used an activated memory;
- store size; rejections by reason;
- realized compute (reasoning, which includes recall and activation; consolidation); retrieval time; fuel failures;
- the ACT-vs-RAND manipulation check on the full run.

Definitions:
- **Lifelong transfer:** Σ(arm − FRESH) over sessions after the first, reported separately for unrelated (new)
  contexts and for related (returning) ones.
- **Recurrence** (amendment 2): Σ over returning sessions of (lifelong_B − fresh_B), on the identical B tasks.
- **Cold-start recurrence:** the same comparison on the cold-start evaluation.

## Decision rule (frozen; amendment 9)

The primary arm is **LOCAL+MEM+ACT** (P). Sums are of L1-L3 hidden-valid solves over the six sessions after the first.

**P is adopted** as REI's knowledge architecture (for new forks; the living lineage only after a separate commit)
**only if all four hold:**
1. **Positive lifelong transfer:** Σ(P − FRESH) > 0, with more sessions positive than negative.
2. **Recurrence:** Σ over S0B, S1B, S2B of (P − FRESH) > 0.
3. **Better than keeping everything:** Σ(P − ALL) ≥ +3.
4. **No control degradation:** P's controls (all 7 sessions) ≥ FRESH's controls − 2.

**Attribution:**
- Relevance-based activation is credited only if Σ(P − LOCAL+MEM+RAND) ≥ +2. Otherwise a pass is credited to bounded
  activation of memories in general, not to relevance.
- The other arms are descriptive readings:
  - ALL vs LOCAL: does locality alone reduce negative transfer?
  - RESTORE vs LOCAL: what does the identity oracle buy on return?
  - MEM vs LOCAL+MEM: is the local library needed?
  - LOCAL+MEM vs P: what does activation add to direct recall?

A negative result is recorded as such, without tuning on S.

## Scope (amendment 10)

No MBX, no multihole, no learned context inference (CTX-2 and CTX-3 follow only if CTX-1 shows that context helps).
The solver is unchanged outside CTX mode, and the living lineage (`lineage/rei/`) is not touched.

## Execution

- **Verda,** within the owner's $50 for the day. On-demand only, deleted after the run, with the `verda_reaper.py`
  watchdog armed.
- **One machine:** CPU.16V.64G, 14 workers, one job per arm or FRESH session (7 + 7). All arms compare on the same
  hardware.
- **Verda smoke first:** the same archive and command with `--smoke --secs 1`. It must return complete outputs with
  0 errors before the full run.
- **Full run:** the same archive and `--secs 10 --r 4`. If CPU.16V.64G is unavailable, the same type is used at
  another FIN location, and any deviation is recorded before the run.

Command (in the archive root; `data/` holds the eight I/O files):

```
python3 -I experiments/CTX-1-context/run.py results/ctx1/ctx1.json --secs 10 --r 4 --workers 14 \
  --stream S0A:S0=data/S0A-io.json,S1A:S1=data/S1A-io.json,S2A:S2=data/S2A-io.json,S0B:S0=data/S0B-io.json,S3A:S3=data/S3A-io.json,S1B:S1=data/S1B-io.json,S2B:S2=data/S2B-io.json
```

## Material hashes (I/O files, sha256)

| session | sha256 |
|---|---|
| S0A | `88e6da94da728dd0c6416a36a75c0bd73421d97339a0ac0cee80100ceb9924a1` |
| S0B | `83c2555f05f458c3a7de85d22785d7d5576f752b8fc2b300e9c1f5ad9c9eef18` |
| S1A | `bb806864066653d9a3f7a8f5b9101a6fabe0eb43e42850a6741ebaea4844e3c0` |
| S1B | `946ac95419f5667f0aa4215730f4ade5de8482328fb685e1d89d2305b166facc` |
| S2A | `b26f4dd1fb4766c352074e381711012f4c1217de6cda2776d4ef13c1b2c88704` |
| S2B | `8322d077bd874c8c64b3192b102ffd040546dac10e9f4cdcaddcb6fffdebc5a4` |
| S3A | `b997d32e4f0ce93f783cc50dfbe830e671076b69a10a5727d931085920bc6c56` |
| S3B | `b36f3fb91b11355e486ca821dee96b8dd40e1db4ac213a988e5fdab21ffe1a6f` (materialized; not in this stream) |
