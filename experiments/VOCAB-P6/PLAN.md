# P6 VOCAB: archive vs working vocabulary

**Status:** plan, with the decision rule frozen before any result (2026-12-21). Development material only.
**Code:** `rei/vocab.py`. It is wired into `rei/solver.py` (`VOCAB`) and is off unless `REI_VOCAB=1`.

## Problem

Every named library entry adds one operator to every search, so a larger vocabulary dilutes search.

Evidence (EXT-3, docs/status/2026-12-20-day.md §4.2), NEW at work 10 s on dev83:

| configuration | dev83 |
|---|---|
| no library | 20 |
| naive pre-learned library | 12 |
| library + LIFE-2 relevance top-8 | 21 (neutral) |

The goal is that learning more never makes REI slower to find answers.

## Mechanism (`rei/vocab.py` docstring has the full rule)

### Archive

The archive holds every named entry REI can execute:
- REI's own library (quarantined entries are excluded);
- entries from registered providers. TEACH's taught store plugs in through `register(teach_provider(store))`.

Nothing is ever deleted from the archive.

### Home

- **CTX (lifelong default):** the context's own vocabulary.
- **Non-CTX (single shot):** entries promoted by lifetime use, meaning at least 2 fitted solutions called them. The count comes from P6's ledger, or from `Rei.uses` for an archive learned without P6.

### Working vocabulary

The working vocabulary is chosen per task from the task's visible cases only.

**Home entries:**
- uncut up to `k_home = 12`;
- beyond that, the 12 best by score, with a 0.3 reserve for the full home vocabulary. The reserve applies only when something was cut;
- in non-CTX mode, a promoted entry is offered only if its behaviour score is at least 1.

**Away entries** are offered only if they pass TEACH's gate, at most `k_gate = 4`:
- the entry's outputs on the visible inputs equal the targets, or are one element-wise map, filter or reordering away (`Rei.one_step >= 1`);
- demoted entries pass only on an exact match.

**Score:** behaviour (as `Rei.select`) plus a lifetime bonus.

If nothing qualifies, nothing from the archive is offered, and the solve is exactly the solve without a library.

### Lifetime ledger

The ledger lives on the Rei object, so it is pickled with it.
- **Hit:** a fitted solution calls the entry, transitively.
- **Miss:** the entry was offered and not called.
- **Demotion:** 3 consecutive misses with no hit ever. Demotion is not deletion. A hit or an exact match brings the entry back.

Nothing is recorded inside `Rei.exam()` or when `rei.learning` is False.

### Cost

Gate executions go through the module's `execute`, which work mode replaces with the charged one. The gate's cost is therefore inside the allowance (test: `TestCharged`).

### Plug-ins

| module | how it plugs in |
|---|---|
| STORE-1 / CTX memories | keep their bounded activation (`rei.context.activation_set`; LIB-BOUND's caps when on) |
| TEACH | `register(teach_provider(store))` puts the taught store under P6's gate and ledger |
| POLY | retrieves by type from the same archive (`rei.pool`, CTX store); `vocab.bonus(rei, name)` exposes the lifetime term for its ranking |

## Run (`experiments/VOCAB-P6/verda_vocab.sh`; SMOKE=1 first)

1. Native build and unit gate (`REI_BACKEND=python`).

2. Archives. Pre-learned libraries are built with `prelearn.py`, arm NEW, 10 s per task, P6 off:
   - **ALL:** the dev592 sessions plus the list_functions training split, used for dev83 and SM55;
   - **NOT<k>:** the other three groups plus lf_train, used for dev592 group S<k>. An archive never contains the tasks it is evaluated on.

3. Single shot, work 10 s, arm NEW+ALL+M2r+W2 (the single-shot default). Six sets: dev592 S0, S1, S2 and S3, dev83, and SM55. Four arms:

   | arm | configuration |
   |---|---|
   | BASE | no archive (the current default) |
   | LIB | archive, naive |
   | REL8 | archive, relevance top-8 |
   | P6 | archive, `REI_VOCAB=1` |

4. Lifelong (`cascade.py`): 8 dev592 streams (S0-S3 × 8 orders), 8 sessions, work 10 s, native3.
   - Arms: BASE (the current default) and P6.
   - LIB-1's arms LB, LBS, CM and ALL then run on the same streams (`experiments/LIB-1/PLAN.md`, rules unchanged).

5. `verdict.py`.

## Frozen default-on rule (P6 vs BASE; written before results)

**Sets:** the six single-shot sets, plus the lifelong total over 8 streams. Lifelong hidden-valid = learning hidden-valid + cold + eval L3 + controls.

**ADOPT (P6 on by default)** only if all of these hold:
1. hidden-valid is not lower on any set;
2. hidden-valid is higher in total;
3. wrong fits are not higher in total, for single shot and lifelong separately;
4. the unit gate passes.

Otherwise **KEEP OFF**.

**If adopted:**
- `rei/defaults.py` sets `solver.VOCAB = vocab.Config()` in both modes;
- `REI_LEGACY_DEFAULTS=1` keeps the old path, because `VOCAB` stays None under the legacy switch.

**LIB and REL8 are context only.** They show the dilution, and how much of it P6 recovers.

## Caveats

- The dev592 streams are rotations of the same families, so they are not independent samples.
- Single-shot archives are cross-fitted by group. The list_functions training split is disjoint from the evaluation sets (`lf_eval_ids.json` guard).
