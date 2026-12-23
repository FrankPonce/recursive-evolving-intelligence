# STORE-1 preregistration: translation-first storage of REI-best-only programs

**Status: frozen 2026-12-20, before any STORE-1 trajectory result.**
- **Approval:** Astra approved translation first (STORE-GAP, `experiments/STORE-GAP/RESULT.md`). The order of remedies
  is (1) exact translation into existing base operators; (2) stage-tagged storage only for programs without a base
  equivalent; (3) activated-memory consolidation as its own experiment.
- **No global expansion of the operator environment.**
- **Material:** development only (spent F only through the custodian, descriptive).

## Mechanism (`rei/translate.py`; switch `rei.context.STORE_TRANSLATE`, default False)

- **Where it acts.** When `context.store` fails to validate a program in the store stage (not a fuel failure), it
  tries `translate(program)`.
- **What translates.** Exact rewrites of the scan / fold family, and of `e_mapn` / `e_filter` over pairs. Nothing else
  translates: `e_map`, `e_fold2(h)`, `d_div`, `d_floor` remain unstorable.
- **What gets stored.** If the translation validates, the translated program is stored as an ordinary memory and
  counted (`ctx['translated']`, `ctx['translated_ids']`).
- **Untouched:** search, recall, activation and consolidation.
- **Stage-tagged storage (level 2) is not part of STORE-1.** Every program lost so far is translatable. It is
  prepared only if a future trajectory loses a program without a base equivalent.

## Integrity checks (all must pass; any failure is a FAIL)

1. **Switch-off identity:** a development cascade smoke with the switch off is identical to the incumbent in every
   deterministic field.
2. **Semantic equivalence** (`tests/test_store1.py`): every translation rule gives identical outputs and identical
   errors to the original, on exceptional inputs (empty, singleton, zero, negatives) and on 150 random inputs.
   - The strict-v1 caveat is recorded, not tested: a translated program can return a value where REI-best's strict
     original aborts on a resource check, outside both programs' successful outputs.
3. **Accounting:**
   - a translated program is charged its real expanded cost when executed (node visits of the expanded tree);
   - expanded size and depth are reported per translated store, within the kernel caps (`within_limits`);
   - store validation of the translation is charged like any store validation.
4. **Persistence and retrieval:** a translated memory survives a checkpoint pickle and restore. It executes through
   recall and through activation, called from the base stage.
5. **Determinism:** the STORE-1 arm repeated in a fresh process gives identical rows and records.

## Trajectories (development: 4 rotations S0-S3:XYZW / ZWXY / YZWX / WXYZ × 8 sessions, 10 reference s, native2, v7)

Arms: **B0** (incumbent FIXED) and **S** (FIXED with `--store-translate`). Same streams, code and accounting.

**Measures:**
- translated stores per stream;
- their expanded sizes;
- later retrieval and use: later hidden-valid solves calling a translated memory (`reuse_translated`);
- exam hidden-valid solves (cold, eval L3, controls) and learning hidden-valid solves, per stream and family;
- store rejections by reason.

**Verdicts** (computed by `experiments/STORE-1/store1_gate.py`):
- **inconclusive:** fewer than 3 translated stores in total across the 4 streams (too little to measure).
- **fail:** any integrity check fails; or exam solves S − B0 < 0 overall; or any stream more than 1 below B0.
- **safe to adopt:** integrity passes, and exam solves S − B0 ≥ 0 overall, with no stream more than 1 below B0.
- **improvement** (additionally): S − B0 ≥ +2 exam solves, and ≥ 2 later hidden-valid solves reusing translated
  memories.

## Reported regardless of outcome

- Every translated store (count, rule, expanded size, depth).
- Untranslatable rejections by operator.
- Charged units per arm.
- Any deviation from this document.
