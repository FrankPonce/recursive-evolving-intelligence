# VOCAB-P7 (COMPASS-1 C): compression admission into the working vocabulary

**Status:** plan, with the rule frozen before any result (2026-12-21). Development material only.
**Code:** `rei/compress.py`. Switch: `REI_COMPRESS=1`, which also turns on P6's `REI_VOCAB`; never under
`REI_LEGACY_DEFAULTS=1`.
**Base:** `claude/vocab-p6` (8d4c8f1, the same content as 4168682 with LF line endings) with main b3c76dc merged.
Measured against the b3c76dc default: COVER-4, MH2V, and TEACH's taught store loaded by default.
**Source:** DreamCoder (ellisk42/ec @ cb0e63f, MIT). Only the scoring idea is adapted (`third_party/README.md`); no
DreamCoder code or runtime is used.

## Mechanism

### Three levels

| level | contents |
|---|---|
| episodic archive | everything solved (`rei.pool`, task inputs, MH2's grouped alternatives when a solve recorded them) and every fragment ever proposed, with its last score, status and round; never deleted (`rei._p7`, pickled) |
| procedural library | executable named list → list entries (`rei.library`) |
| active grammar | entries with positive admission benefit. They are home: the context vocabulary in CTX, P6's home set otherwise. Other library entries are reached only through P6's gated per-task offer (specialist retrieval) |

### Fragments
A fragment is a body `b = q[h := input]`: `q` is a subterm of a solved program, and `h` is a list-valued descendant of
`q`. Every occurrence of `h` is replaced, and the fragment is valid only if `h` was `q`'s only route to the input.
- `h = input` gives REI's closed subtrees (AB-1).
- Deeper `h` gives typed one-parameter abstractions: the shared outer pattern of programs that differ inside.
- Calling the entry on `t` equals the original subterm, so rewriting is exactly semantics-preserving (tested).

### Benefit (DreamCoder's MDL objective, in AST nodes)
**G(f) = Σ_p [L(p) − L(p | f)] − L(f) − λ · C_search(f)**
- λ = 2.
- **C_search** = 1 + 2 × the fraction of applications to a probe value pool that yield a new value. The pool holds the
  task inputs plus two levels of unary list operators. New values survive observational deduplication and multiply later
  enumeration levels.
- **Corpus:** the context's solutions in CTX, all solutions otherwise. When MH2 recorded alternatives, a task's valid
  alternatives are weighted 1 / (1 + alternatives).
- **Scoring is approximate first:** savings come from match counts during fragment generation, and support in at least
  2 programs is required. The best 24 are then re-scored exactly, with true top-down rewriting and the measured burden.
- **Admission is greedy:** positive G only, at most 8 per consolidation, and the corpus is rewritten after each
  admission.
- **Behavioural equivalence:** a fragment whose probe outputs equal an existing library entry's or a built-in unary
  operator's is not added. It is recorded as an alias.
- **Other fragments:** those with support ≥ 2 and G ≤ 0 join the library outside the active grammar.

### Hooks
- `Rei.consolidate` → `compress.consolidate`, in both CTX and non-CTX mode. This replaces count × (size − 1) ranking and
  the top-k vocabulary.
- `Rei.learn` → `compress.observe`.
- `vocab.choose`: the non-CTX home set includes the active grammar. Promoted entries are still offered only with
  behaviour score ≥ 1.

### Versioned and serializable
`compress.export(rei)` produces format `rei-vocab-p7-v1`.

### TEACH
When TEACH's taught store lands on main, it plugs in as a P6 provider (`vocab.register(vocab.teach_provider(store))`).
Taught entries then sit in the library and are gated per task. P7 proposes fragments only from REI's own solutions.

## Run (`verda_vocab7.sh`; SMOKE=1 first)

1. Native build and unit gate (`REI_BACKEND=python`).

2. Archives. Built with `prelearn.py`, arm NEW, 10 s per task. Ten builds run in parallel with explicit-PID waits:

   | archive | consolidation |
   |---|---|
   | A6 | current |
   | A7 | P7 |

   Each comes as ALL (all of dev592 + lf_train; used for dev83 and SM55) and NOT<k> (the other groups + lf_train; used
   for group S<k>).

3. Single shot, arm NEW+ALL+M2r+W2 (the current main default). Arms:

   | arm | configuration |
   |---|---|
   | BASE | no archive |
   | P6 | A6 + P6 |
   | P7 | A7 + P7 |

   Sets: dev592 S0, S1, S2 and S3, dev83 and SM55 at work 10 s; dev83 at wall 10 s.

4. Lifelong (`cascade.py`): 8 dev592 streams (S0-S3 × 8 orders), 8 sessions, work 10 s, native3. Arms: BASE, P6 and P7.

5. `verdict_p7.py`.

## Frozen rule (P7 vs BASE; written before results)

Sets and groups:
- the seven single-shot sets: dev592 S0, S1, S2 and S3, dev83 and SM55 at work 10 s, and dev83 at wall 10 s;
- the lifelong stream groups: the four families S0–S3, aggregated over the 8 streams.

Lifelong hidden-valid = learning hidden-valid + cold + eval L3 + controls.

**ADOPT (P7, with P6, on by default)** only if all of these hold:
1. hidden-valid is not lower on any single-shot set or lifelong family group;
2. hidden-valid is higher in total (single-shot sets + lifelong total);
3. wrong fits are not higher, for single shot and lifelong separately;
4. the unit gate passes.

Otherwise **KEEP OFF**. P6 is reported alongside for attribution.

## Caveats

- The dev592 streams are rotations of the same families.
- The constants λ = 2, novel weight 2, top 24 and at most 8 admissions are frozen here, not tuned.
- MH2 alternatives exist only for single-shot-profile solves, so lifelong corpora usually hold one program per task.

## Revision after P6's result (2026-12-21, before any P7 run)

P6's Verda run (`experiments/VOCAB-P6/RESULT.md` on `claude/vocab-p6`) found the following:
- Every dev592 wrong fit P6 added calls a library entry.
- In 4 of the 7 lost tasks, a gated archive entry fit the visible cases before the default's correct program did.

Two changes are made, frozen before any P7 result.

### 1. Archive fits are alternatives, never the first incumbent (`vocab.Config.fallback`, on under P7)
- **Phase 1** runs the home vocabulary only: the active grammar plus promoted entries in single-shot, the context
  vocabulary in CTX. It gets the allowance minus a 0.3 fallback share, or minus the reserve when the home was cut.
- **Phase 2** adds the gated away entries, only if phase 1 found nothing.
- With nothing gated, the solve is the solve without a library, as in P6.

### 2. TEACH's taught store is subsumed, not gated twice
- With P6 / P7 on, `rei/defaults.py` turns TEACH's own activation off: `teach_enabled` returns False when
  `solver.VOCAB` is set.
- The store joins the P6 archive as a provider (`vocab._taught`, which honours REI_TEACH=0, `taught=False` and
  NO_TEACH).
- Taught entries then pass the same gate, cap and fallback phase as REI's own archive entries. With P6 / P7 off,
  TEACH runs exactly as on main.

### Baseline and rule
The baseline is the b3c76dc default, which includes TEACH. The frozen rule above is otherwise unchanged.
