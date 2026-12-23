# VOCAB-P7 on top of LIB-BOUND: the one remaining P7 iteration

**Status:** plan, with the rule frozen before any result (2026-12-21). Development material only.
**Branch:** `claude/vocab-p7-lb`, from main 6e268f6 (LIB-BOUND v1 in the lifelong default) with `claude/vocab-p7`
(f0b05de) merged in.
**Script:** `verda_p7lb.sh`, with `verdict_p7lb.py`.

## Why

P7 alone (`RESULT.md`) scored a higher total (1511 → 1577) but failed on three counts:
- dev592 S1 (40 → 39);
- lifelong S0 (388 → 381);
- single-shot wrong fits (20 → 24).

LIB-BOUND alone is stronger in lifelong (1324 / 65) and is now the default. Two findings shape this iteration:
- P7's 4 new single-shot wrong fits contain no library call. They come from macfac / conceptgraph using the
  pre-learned archive's semantic memories.
- In lifelong, P6/P7's path ran before LIB-BOUND's, so the two never combined.

## Changes (only these)

### 1. Lifelong: LIB-BOUND's selection is P7's home-only phase (`vocab.solve_ctx_lb`)
This path is used when `rei.context.LIB_BOUND` is set (the default) and P7's fallback is on.
- **Phase A:** LIB-BOUND v1's bounded selection, taken over P7's home vocabulary:
  - abstractions from the home entries (cap 4, probation, demotion);
  - procedures from recall's ranking (cap 8, probation, redundancy).

  It gets (1 − 0.4) of the allowance, and LIB-BOUND records its usage as before.
- **Phase B** runs only if A found nothing. It is LIB-BOUND's reserve widened by P7's fallback: the full context
  vocabulary, the gated away (archive) entries and the default activation, with what is left.

### 2. Single shot: the archive's learned semantic memories are alternatives too (`vocab.masked`, `Config.mask_acquired`)
- The semantic memories REI learned herself are recorded by `Rei.learn` in `rei.learned_semantic`. The lineage
  checkpoint's own `acquired` entries and the base corpus are excluded: they are part of the default.
- These memories are hidden from REI-best's retrieval during the home-only phase, which also excludes library archive
  entries, and restored for the fallback phase. The mechanism is a status toggle on REI's own state, restored in a
  `finally`; no engine code changes.
- MH2V's selection then applies inside each phase as in every solve. A memory-driven fit is reached only when the
  memory-free solve found nothing.
- A REI without learned semantic memories gets exactly the solve without an archive (tested).

### Switch
`REI_COMPRESS=1` turns on P6, P7's fallback and `mask_acquired`. It is never on under the legacy switch.

### Tests
`tests/test_p7lb.py`, 4 tests:
- the LIB-BOUND phase is at most 4 abstractions with 6 of 10 s, never shows an archive entry, and its reserve holds the
  full vocabulary plus the away entries;
- masking hides and restores the memories;
- a single-shot solve hides them in phase 1 and restores them in phase 2;
- with no learned memories there is no extra phase.

Related suites: 63 tests OK.

## Run

1. Unit gate.
2. Archives A7 (P7 consolidation, `REI_COMPRESS=1`): ALL and NOT0..3, cross-fitted by group, 5 builds in parallel.
3. Single shot, arm NEW+ALL+M2r+W2. Arms: BASE (no archive) and P7LB (A7 + `REI_COMPRESS=1`).
   - Work 10 s on dev592 S0, S1, S2 and S3, dev83 and SM55.
   - Wall 10 s on dev83: **three independent runs per arm**, interleaved.
4. Lifelong (`cascade.py`): 8 dev592 streams, 8 sessions, work 10 s. Arms: BASE (the LIB-BOUND default) and P7LB.
5. `verdict_p7lb.py`.

## Frozen rule (P7LB vs BASE = main 6e268f6; written before results)

These are P7's conditions, unchanged. The wall set is judged on the **median of the three runs** (hidden-valid and wrong
fits separately; owner, 2026-12-21).

**ADOPT** only if all of these hold:
1. hidden-valid is not lower on any single-shot set (dev592 S0, S1, S2 and S3, dev83 and SM55 at work 10 s; dev83 at wall
   10 s by median) or lifelong family group (S0–S3);
2. hidden-valid is higher in total;
3. wrong fits are not higher, for single shot and lifelong separately;
4. the unit gate passes.

Otherwise **KEEP OFF**. This is P7's last iteration.
