# CONST-1 / COMPOSE-1: local development smoke (2026-12-20)

**Labelled smoke, not the screen.**
- Setup: laptop, at most 2 worker processes, Python reference backend, 2 s allowance (the screen uses 10 s), every
  16th development task (37 of 592), accounting v6 (main 219abf0).
- No gate is evaluated: the gates in the two proposals (§6) apply to the full Verda screen only.
- Raw rows stay outside git (`D:/tmp/cc1-*`; they contain visible and hidden case outcomes of dev material).

## Integrity

| check | result |
|---|---|
| Switch-off identity: B0 vs OFF (modules entered, every switch off), separate processes, every 20th task (30) | **0 of 30 differ**: route, fit, hidden validity, program hash, per-solve record, logical counters, wall-free fingerprints |
| The same check across process and task dealings (B0 dealt by task vs OFF dealt by arm), every 50th task (12) | **0 of 12 differ**, fingerprints included |
| Exam fingerprint before = after, every row of every arm (444 smoke rows + replicates) | 0 changed |
| Determinism: K-SABC re-run in fresh processes with a different dealing (37 tasks) | **0 of 37 differ** in routes, programs, units, per-solve records, logical counters |
| Overshoot (max per arm) | 0.21-0.65 × 10⁸ units (≤ 0.00065 s), in B0's range |
| Unit tests (`tests/test_const_compose.py`) | 6 OK |

**Fingerprint fix during the smoke.** `set_session` adds an empty `vocab_of` key for every session a worker visits, so
CARRY-1's fingerprint depended on the order tasks were dealt. The screen's fingerprint now drops empty per-session
vocabularies, as well as wall stamps. Before the fix, replicates matched on every field except the fingerprints.

## Smoke table (37 tasks, 2 s; H = hidden-valid, WF = visible-fit / hidden-wrong)

| arm | fit | H | WF | routes (hidden-valid) | stage statistics |
|---|---|---|---|---|---|
| B0 | 6 | 6 | 0 | deduce 4, bidir 2 | – |
| B1 (DECOMPOSE) | 6 | 6 | 0 | deduce 4, bidir 2 | – |
| K-A | 6 | 6 | 0 | as B0 | median units-to-solve 0.97 × B0 |
| K-S (control) | 6 | **5** | **1** | const1 3/4, deduce 1, bidir 1 | median 928 hypotheses; exhausted its share on 23 of 37 |
| K-SA | 6 | 5 | 1 | as K-S | median 986 hypotheses; exhausted on 17 |
| K-SB | 6 | 6 | 0 | const1 2, deduce 3, bidir 1 | median 824 hypotheses; exhausted on 33 |
| K-SC | 6 | 6 | 0 | const1 4, deduce 1, bidir 1 | **median 0 hypotheses, 77 derivations; never exhausted**; units-to-solve 0.73 × K-S |
| K-SABC | 6 | 6 | 0 | const1 4, deduce 1, bidir 1 | as K-SC |
| P-S | 7 | **7** | 0 | compose1 4 (forward 3, complement 1), deduce 3 | pool median 173 list entries, 273 table entries, 37 kB keys |
| P-noidx | 7 | 7 | 0 | as P-S | same candidates |
| P-wit | 8 | **8** | 0 | compose1 5 (+1 prefix via a witness complement) | 880 witness goals in total, 1 hit |
| P-pair | 7 | 7 | 0 | as P-S | 1,051 pairs, 0 hits |

**Readings** (mechanics only; 37 tasks decide nothing):
- **Generate-and-test overfits.** The stage control (K-S) solved S3-A-L0-05 with a visible-fit, hidden-wrong constant
  and lost the hidden-valid answer. B (data-derived domain) and C (constraint solving) both recover it. C does so
  with no instantiation beyond the solutions, and its stage cost is negligible: never exhausted, units-to-solve
  0.73 × K-S.
- **Dev L0-L3 tasks rarely need constants ≥ 10.** None of the fitting programs in the baseline or CONST arms contains one, so A changes
  sizes by one node (median 6 → 5) and units by about 3 %. A's measured target is construction under larger constants
  (CLASSIFY-V's capped concepts), which the 592-task screen and LANG concept tasks test better.
- **COMPOSE-1's first gain on dev:**
  - S0-B-L0-07 is solved by complement lookup as `e_mapi(sum ∘ d_tail ∘ flatten, zip(d_init(x), d_tail(x)))`, the
    pairwise neighbour sums (B0 and B1 miss it).
  - The witness complement adds S1-B-L1-07.
  - P-S's units-to-solve on easy tasks rise (11.5 ×): the stage runs first and builds its pool before deduce. This
    costs no solves at a fixed allowance, but it is reported, and placement after deduce is the pre-named Stage B
    variant.
- **The base-language representation** (P-S, `e_mapi`) and REI-best's `e_mapn` (P-typed) give the same routes, fits
  and hidden validity on all 37 tasks; only the program text differs.
- **Pool size.** At 2 s the stage's pool is small (median 173 list entries). At 10 s it is about 5× larger: the
  indexing and memory measures are meaningful only in the full screen.

## Commands

```
python -I experiments/CONST-COMPOSE-1/screen.py D:/tmp/cc1-id2 --arms B0,OFF --secs 2 --stride 20 --workers 2 --by-arm
python -I experiments/CONST-COMPOSE-1/screen.py D:/tmp/cc1-smoke --arms B0,B1,K-A,K-S,K-SA,K-SB,K-SC,K-SABC,P-S,P-noidx,P-wit,P-pair --secs 2 --stride 16 --workers 2
python -I experiments/CONST-COMPOSE-1/screen.py D:/tmp/cc1-rep --arms K-SABC,P-S,P-typed --secs 2 --stride 16 --workers 2 --by-arm
python -I experiments/CONST-COMPOSE-1/analyze.py D:/tmp/cc1-smoke --replicate D:/tmp/cc1-rep
```

(The smoke's P arms imported COMPOSE-1 before the switch to the base-language default, so they emitted `e_mapn`. The
replicate re-ran P-S with the base form and P-typed with `e_mapn`.)
