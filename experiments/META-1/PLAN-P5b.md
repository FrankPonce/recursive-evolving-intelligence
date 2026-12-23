# META-1 P5b: broader reflexes (P5's one remaining iteration), sized by a census of real solutions

**Status:** census done, and the plan's rule frozen before any P5b result (2026-12-21). Development material only.
**Branch:** `claude/meta1-reflex`. Main 9f087dd is merged in before the run.

## Census (`census_p5.py`; output in `results-p5/census.json`)

Source: P5's REFLEX run rows (8 lifelong streams) plus each stream's final checkpoint, whose `rei.solutions` holds every
learning solution's program. No new run was needed.
- There are 321 hidden-valid search solves (after a recall miss) that call a familiar memory: 973 of 2,163 reference
  seconds (45 %) of all hidden-valid lifelong work.
- 199 of them are learning solves with a known program (606 ref s). The other 122 are exam solves, whose programs are not
  stored, so the census covers learning solves only.

Form families. A solution may match several; shares are of all hidden-valid work (2,163 ref s).

| family | solves | ref s | share |
|---|---|---|---|
| at most 2 nodes outside the memory call (a depth-2 search seeded with the memory) | 149 | 401.6 | 18.6 % |
| memory with a changed argument `[m, Q]` | 123 | 362.8 | 16.8 % |
| `m(adapter(x))`, any adapter | 108 | 267.4 | 12.4 % |
| ... adapter built-in | 52 | 175.2 | 8.1 % |
| ... adapter another memory | 50 | 64.1 | 3.0 % |
| ... adapter library entry | 6 | 28.2 | 1.3 % |
| `adapter(m(x))`, any adapter | 55 | 81.1 | 3.7 % |
| ... adapter built-in | 18 | 14.4 | 0.7 % |
| ... adapter another memory | 32 | 35.8 | 1.7 % |
| two memories composed, `m1(m2(x))` | 44 | 63.3 | 2.9 % |
| memory inside a higher-order body | 39 | 178.2 | 8.2 % |
| **one-step forms, any adapter (union)** | **137** | **324.5** | **15.0 %** |

**Ranking instead of threshold** (the applicability model replayed on the development io files, visible cases only).
For the one-step solutions, the used familiar memory ranks:

| rank | solves | ref s | share |
|---|---|---|---|
| first | 53 | 132.4 | 6.1 % |
| **top 3** | **93** | **220.9** | **10.2 %** |
| top 5 | 110 | 249.3 | 11.5 % |

**Readings:**
- P5's threshold (score ≥ 0) was the binding filter.
- P5's forms with built-in adapters cover 70 of these solutions (189.6 ref s). P5 fired on 2, because the right memory
  was rarely among its candidates.
- With ranking (top 3) and adapters widened to other familiar memories and library entries, one-step reflexes reach
  about **10 % of all hidden-valid work** on the learning solves alone.
- This is a ceiling before the reflex's own cost. A reflex attempt runs only on recall misses. On the 948 hidden-valid
  ones, at roughly 0.05 s per attempt, it would cost about 2 % of that work.
- The larger families need broader search and stay out of this iteration: depth-2 seeded search (18.6 %) and memories
  inside higher-order bodies (8.2 %). A reflex is meant to be cheap.

## The change (only this): `REI_REFLEX=v2` (`reflex.Config.parse('v2')`)

- **Candidates:** the 3 best familiar memories by rank. There is no absolute threshold (`rank_only`).
- **Adapters:** the built-in unary list operators (as P5); the 8 best-ranked other familiar memories (`mem_adapters`);
  and the context vocabulary's library entries (`lib_adapters`).
- **Forms:** `adapter(m(x))` and `m(adapter(x))`, checked on the visible cases. The first fit is returned, and the
  program inlines memory adapters with merged dependencies, so it executes and stores like any solution.
- Everything else is P5's: familiarity, model, failure skip, charging, learning only in `Rei.learn`, fallback.
- **Tests** (`tests/test_reflex.py`, 12 OK), new ones:
  - memory–memory composition;
  - the memory-adapter path alone (with no built-ins, v1 finds nothing and v2 fits);
  - rank-only ignores the threshold;
  - `v2` parsing.

  P5's 8 tests are unchanged.

## Run (`verda_reflex_v2.sh`; SMOKE=1 first)

As P5, against the main 9f087dd default:
- **lifelong** BASE vs REFLEX (`REI_REFLEX=v2`) on 8 dev592 streams;
- **single shot** BASE vs REFLEX on dev592, dev83 and SM55 at work 10 s.

## Frozen rule (P5's, unchanged; written before results)

**ADOPT** only if all of these hold:
1. lifelong hidden-valid is not lower in total, nor on any family group;
2. lifelong wrong fits are not higher;
3. work on the commonly hidden-valid solves is at least 5 % lower;
4. incorrect activations are at most 5 % of activations;
5. single shot is not lower on any set, and its wrong fits are not higher;
6. the unit gate passes.

Otherwise **KEEP OFF**, and META-1 P5 stops there. There is no wall gate (if one existed, it would be judged on the
median of three runs).
