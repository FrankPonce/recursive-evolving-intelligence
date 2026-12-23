# VOCAB-P7 result: KEEP OFF (total up, but one single-shot set, one lifelong family and single-shot wrong fits fail)

**Run:** code 794fbdb (`claude/vocab-p7`, main b3c76dc + P6 + P7).
- Machine: Verda Turin 16V.
- Duration: 87 minutes including the smoke.

**Records:** `results/` holds the verdict, environment, data hashes, unit log, run log, all ten archive build summaries and
the cascade analyses of the three lifelong arms. Raw rows are at `D:\Repos\rei-build\vp7\out\results\vocab-p7` (and
`-smoke`).

**Rule:** frozen in `PLAN.md` before the run.

## Verdict (P7 vs BASE = the b3c76dc default)

Cells are hidden-valid / wrong fits.

| set | BASE | P6 | P7 |
|---|---|---|---|
| dev592 S0 | 49 / 2 | 52 / 2 | 52 / 2 |
| dev592 S1 | 40 / 0 | 37 / 3 | **39 / 1** |
| dev592 S2 | 43 / 0 | 40 / 4 | 46 / 2 |
| dev592 S3 | 49 / 0 | 52 / 0 | 49 / 0 |
| dev83 | 24 / 6 | 25 / 6 | 25 / 6 |
| SM55 | 36 / 1 | 36 / 1 | 36 / 1 |
| dev83, wall 10 s | 30 / 11 | 30 / 11 | 31 / 12 |
| lifelong total | 1240 / 86 | 1294 / 88 | 1299 / 81 |
| lifelong S0 | 388 | 399 | **381** |
| lifelong S1 | 250 | 256 | 253 |
| lifelong S2 | 299 | 307 | 321 |
| lifelong S3 | 303 | 332 | 344 |

| rule | outcome |
|---|---|
| no set or family group lower | **FAIL** (dev592 S1 −1, lifelong S0 −7) |
| total higher | PASS (1511 → 1577) |
| single-shot wrong fits not higher | **FAIL** (20 → 24) |
| lifelong wrong fits not higher | PASS (86 → 81) |
| unit gate | PASS |

**KEEP OFF.**

## What compression admission changed

### Archives (prelearn, the same curriculum)
- P7's archives are less than half the size: 88–95 entries against 181–216.
- REI also learned more during the curriculum itself: ALL 200 fits / 186 hidden-valid, against 186 / 168.
- Admitting only positive-benefit abstractions makes later curriculum tasks easier.

### Single shot (P7 vs BASE, per task)
- **Wins:** 12, including fallback-phase library solves on S0 and S2 (S0-A-L1-07, S0-B-L1-08, S2-B-L1-07).
- **Losses:** 5.

The archive fits are not where the remaining wrong fits come from. All 4 new wrong fits contain no library call:

| task | stage | phase |
|---|---|---|
| S1-B-C-06 | macfac-v1 | home |
| S2-B-L2-15 | macfac-v1 | none gated |
| S2-A-L1-08 | macfac-v1 | home |
| list_functions/c222 (wall) | conceptgraph-v1 | none gated |

All four come from REI-best's memory-driven peers (macfac / conceptgraph). These use the semantic memories that the
pre-learned REI carries with its archive (`prelearn.py` remembers every learned solution), not the library. Most of the
wins also come through macfac / conceptgraph.

So disabling single-shot archive (library) fits would not remove these wrong fits. The lever is the pre-learned semantic
memory: what single-shot retrieval offers from it, or MH2V-style selection over its fits.

P7 versus P6 on single shot: wrong fits 27 → 24, hidden-valid S1 37 → 39 and S2 40 → 46. The fallback phase removed most
of the library-entry wrong fits P6 had.

### Lifelong
| arm | learning hidden-valid | exams | wrong fits | library |
|---|---|---|---|---|
| BASE | 861 | 379 | 86 | 364 |
| P7 | 915 | 384 | 81 | 532 |

- Learning gains as much as LIB-BOUND did (+54), but exams gain only +5, against LIB-BOUND's +30.
- In CTX, P7 adds every supported proposal to the library: active entries join the context vocabulary, the others go into
  the archive behind P6's gate.
- S0 falls by 7 while S2 and S3 rise by 22 and 41.

## Next (main session, 2026-12-21)

No P7 iteration on its own. LIB-BOUND alone is stronger in lifelong (1324 / 65). After LIB-BOUND (v1 or v2) is merged as
the lifelong default, P7's one remaining iteration is **P7 on top of LIB-BOUND**:
- LIB-BOUND's caps inside P7's home-only phase;
- P7's fallback kept;
- single-shot handling of pre-learned fits: per the finding above, the semantic-memory side, not only library entries;
- the frozen rule as before, with any wall gate judged on the median of three runs.
