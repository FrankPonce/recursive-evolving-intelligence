# LIFE-2: does relevance and forgetting fix REI's negative transfer? (development plan)

Written 2026-12-18, before the run. **Development only.**

## Why

LIFE-1: a lifelong REI did worse than a fresh start on 5 of 6 later curricula (−21 L1-L3). Her library grows to 229
entries, every one offered to every task.

## Change (`rei/solver.py`, `Rei(relevance=True)`)

**Relevance.** Before each task, REI scores her active library entries and offers only the top 24 (plus whatever
their bodies call).

Score = behaviour + recency + use:
- **Behaviour** (on the task's visible inputs):
  - output similarity to the targets;
  - macfac's transformation-feature cosine;
  - `one_step`: the targets are one map, filter, reordering or slice away from the entry's outputs.
- **Recency:** +0.25 if the entry was created or used within the last round.
- **Use:** +0.1 × log(1 + uses).

All entries stay installed when programs are checked, so remembered solutions still run.

**Forgetting.** At each consolidation, active entries with zero uses for 3 rounds are archived. They are kept, not
offered, and revived if they recur among REI's solutions.

**Development of the score.** It was developed on toy tasks in `tests/test_solver.py` only. None of the curricula
below were used to tune it.

## Arms (10 s per task)

| arm | how | material |
|---|---|---|
| fresh `rei:named` | the current default, one fresh fork per curriculum (`ablate.py`) | G0, J0-J2, K0-K2 |
| fresh `rei:relevant` | the same with relevance and forgetting | same |
| lifelong `named` | `run.py` in a temporary lineage, the 7 curricula in LIFE-1's order (G0, J0, J1, J2, K0, K1, K2), without relevance | same |
| lifelong `relevant` | the same, with relevance | same |

All of these curricula are development material that has been tuned on. They are reused so that LIFE-2 is directly
comparable with LIFE-1.

## Decision rule (fixed before the run; sums over the 6 curricula after G0, L1-L3 hidden-valid)

1. **Transfer repaired.**
   - lifelong `relevant` − fresh `rei:named` ≥ −3;
   - **and** lifelong `relevant` − lifelong `named` ≥ +6.
2. **No harm when fresh.** Fresh `rei:relevant` − fresh `rei:named` over all 7 curricula ≥ −3.
3. If 1 and 2 hold, `relevance=True` becomes REI's default, and her living lineage studies with it from then on.
   Otherwise the failure is reported.
4. **Descriptive:**
   - lifelong `named` against fresh (does LIFE-1's negative transfer replicate with named abstractions?);
   - active and archived entries;
   - wall time per curriculum;
   - controls.
