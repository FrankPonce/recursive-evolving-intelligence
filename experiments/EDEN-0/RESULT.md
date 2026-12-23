# EDEN-0 / ACTIVE-1 / WORLD-1: first deliverable (2026-12-21)

What exists:
- `eden/`: EDEN-0 microworld, independent of rei. reset(seed) / observe() / available_actions() / step(action),
  snapshot / restore / replay, text render. Levels E0 movement, E1 walls, E2 a persistent switch bit that opens gates.
  Each family has private permutations of action meanings and cell codes, so nothing is named and nothing carries over
  except structure.
- `rei/worldmodel.py`: WORLD-1 + ACTIVE-1, environment-independent (typed grid-agent observations in, action ids out;
  it never imports eden). Transition records; a factored executable model (displacement per action, blocking,
  per-scalar update, per-cell update, goal), with each component synthesized by REI's own synthesizers (LANG-2b, COND,
  COVER, COVER-4 rank) as competing hypotheses. Contradicted hypotheses are eliminated and resynthesized when none
  survive (revision); prediction-error records; ACTIVE-1 actions by hypothesis disagreement plus version-space unseen
  bonuses (a deterministic repeat scores 0); BFS planning over the learned model; replanning on surprise; reuse of
  the model in an unseen layout with no exploration.
- `experiments/EDEN-0/demo.py` (run + transcript), `compare.py` (frozen rule), `tests/test_eden.py` (5 tests).

Demo (family 1, E2, explore layout 1, transfer layout 2): 40 self-chosen interactions, rules identified exactly after
35, goal reached in layout A, then in layout B on the first try (plan [0, 1, 2, 2], 4 steps, model 100% exact there).
Transcript: results/demo_family1.txt.

Measurement (RULE.md, frozen before results; E2, budget 60, ACTIVE vs RANDOM with the same learner):

| run | families | median interactions to identify (61 = never) | mean F | goal A | transfer B | verdict |
|---|---|---|---|---|---|---|
| RULE-1, pre-fix code | 11-22 | ACTIVE 31 / RANDOM 61 | 0.75 / 0.58 | 9 / 3 | 9 / 2 | PASS (all 4 criteria) |
| RULE-2, fixed code | fresh 23-34 | ACTIVE 25 / RANDOM 61 | 1.00 / 0.56 | 12 / 1 | 12 / 0 | PASS (all 4 criteria) |

RULE-1 ACTIVE failures (families 12, 14, 19) came from two model defects, fixed before RULE-2 and recorded in
RULE.md: (1) gate rows were labeled with a displacement guess that was later revised (fix: rows only from observed
displacements, rebuilt when that model changes); (2) an action never seen to move kept a wrong generalized
displacement that navigation trusted forever (fix: no simulation of ungrounded actions). With both fixes all three
families are identified and solved (diagnosis runs, not part of either rule).

Not done yet: E3-E8, stochasticity (epistemic vs aleatoric separation is deterministic-only so far), cross-family
component transfer (transfer here is across layouts of one family), integration with the benchmark solver (untouched).
