# MULTIHYP-2 (COMPASS-1 item E): progressive widening of candidate generation. Preregistration, frozen 2026-12-22
# before any benchmark result

## What is tested
`rei/widen.py`, a source of MH2 (rei/multihyp.py), adapted from PCCoder's Complete Anytime Beam search (MIT, pinned
5bb19f8; third_party/README.md). It runs after REI's first fit (the protected incumbent), inside MH2's reclaimed source
slot and under MH2's lowered work limit.

How it works:
- **Behavioral distinctness:** the enumerators run on the visible inputs plus K_OE = 8 of MH2's disagreement-aimed
  probes. Visible fits that differ on a probe stay distinct behaviors; under observational equivalence on the visible
  inputs alone, every fit collapses to one behavior.
- **Rounds (CAB):** round r spends BEAM[r] / sum(BEAM[r:]) of the remaining widening time, with BEAM = 4/8/16/32/64
  x 256 candidates per enumerative source and a harvest cap SHORTLIST = 4/8/12/16/24.
- **Reuse:** every source resumes across rounds, so no expression is executed twice:
  - COMPOSE-1b with its forward pool resumed (one new composition per call, EXCLUDE growing; a repeat ends the source);
  - REI's forward space (bidir's language);
  - decompose-v1's typed space.
- **Kept from MH2:** behavioral grouping (visible + probes2), source reservation (`widen` gets 2 reserved groups),
  the arbitrary-constants cap, MAX_GROUPS 8, the protected incumbent (no abstention), and the P3 verifier rerank (MH2V).
  The other MH2 sources (backward/bidir, decompose/deduce, conditional/COVER, composition, constants) run as before.
- **Unguided path:** every widening source is unguided, so an unguided path always remains.
- **Recorded per task** (bench rows, `mh.sources.widen`; the oracle is judged only after the solve and kept as counts):
  rounds reached, candidates generated, fits harvested by source, distinct behaviors, oracle ceiling (`mh_oracle`).

Parameters are the directive's starting point, unchanged. On generated data, only sanity checks and source design were
done (below); nothing was tuned on dev material.

## Generated-data checks (P3 families; laptop, Python backend, work 10 s)
- **Ambiguous families:** 10 to 16 tasks of threshold, range, conditional and clamp families. The enumerative sources
  harvested no distinct fit: all depth-3 fits agreed on the probes. This led to adding the composition source.
- **Hard set:** 16 generated tasks where REI's earlier answer was wrong (P3 run-1 ids).

  | arm | found | held-out valid | wrong | oracle ceiling (a kept group passes held-out) | tasks with more than one behavior | fits harvested |
  |---|---|---|---|---|---|---|
  | MH2V | 16 | 8 | 8 | 9 | 11 | 0 |
  | MH2W | 16 | 8 | 8 | 10 | 12 | 54 |

  Widening raises the candidate-set ceiling. The verifier did not pick the new correct group, so selection is now the
  limit on this set.
- Found while testing: COMPOSE-1b's forward-pool shortcut returns a fitting pool program without consulting EXCLUDE.
  The widening source stops on a repeat. MH2's own two-pass composition source has the same gap: noted, not changed.

## Arms
- B = `NEW+ALL+M2r+W2`, the current main single-shot default (D_COVER4 + MH2V).
- W = `NEW+ALL+M2r+W2+MH2W` (MH2V + widening).

## Frozen default-on rule
Run on Verda: native3, fresh state, every task in its own exam(). Sets: dev592 (S0A..S3B), dev83, SM55.

MH2W replaces MH2V in the single-shot default if and only if ALL of the following hold:
1. work 10 s: hidden-valid(W) >= hidden-valid(B) on EACH of dev592, dev83 and SM55;
2. work 10 s: total hidden-valid(W) > total hidden-valid(B);
3. work 10 s: total wrong fits(W) <= total wrong fits(B);
4. wall 10 s on dev83: hidden-valid(W) >= hidden-valid(B);
5. the unit gate passes (test_widen, test_mh2, test_multihyp, test_profiles, test_sm_router, test_cover,
   test_const_compose, test_v7, test_work);
6. a replicate of W on dev83 at work 10 s gives identical rows; 0 errors.

Otherwise it stays an off-by-default extra (`REI_SS_EXTRAS=MH2W`). REI_LEGACY_DEFAULTS=1 is unaffected.

## Projection (stated before the run)
- **Generation goes up:** more contested tasks and a higher oracle ceiling, with the widening source harvesting fits on
  a minority of tasks.
- **Hidden-valid** changes only where the verifier picks a harvested alternative over the incumbent. On generated data
  that never happened, so the most likely outcome is a tie with B, which fails rule 2.
- **Wall 10 s:** the extra Python enumeration runs only after a fit, so wall solves should not drop.
- Rough chance of passing all six: 20 to 30 %.
