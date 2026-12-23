# NEURO-C2 run 1 (88f80f7): KEEP OFF by the frozen rule

**Run:** Verda Turin 16V, smoke then full run, 0 errors, launched by the main session. Rows: `results/run1/` (and
`run1-smoke/`).

| set | default (D_COVER4 + MH2V) | + NC2 |
|---|---|---|
| work dev592 | 175 / 2 | 176 / 2 |
| work dev83 | 24 / 6 | 24 / 6 |
| work SM55 | 36 / 1 | 35 / 1 |
| total (hidden-valid / wrong fits) | 235 / 9 | 235 / 9 |
| wall 10 s dev83 | 31 / 11 | 31 / 11 |

**Frozen rule:**
- 1 (not lower on any set): fails, SM55 −1.
- 2 (higher in total): fails, 235 = 235.
- 3 (wrong fits not higher) and 4 (wall not lower): pass.
- Verdict: KEEP OFF.

## Row-level diagnosis

**The specialist itself found nothing.** NEURO-C2 ran on every task the shortened ordinary solve left unsolved (414
dev592, 42 dev83, 15 SM55, 30 wall dev83) and found **0** programs.

**(a) The SM55 loss (SM0-D2-modk53-O) is the 90 % split, but not because the solve needed more than 90 %.**
- The default solves it via deduce at 66.6 % of the allowance.
- The NC2 arm ends exhausted, with no fit and no NEURO-C2 record.
- Giving the ordinary solve 90 % of the allowance shrinks every stage's proportional share, deduce's included, so
  deduce no longer reached the program and the rest of the plan ran to the end.

**(b) The dev592 win (S0-A-L2-11) is not NEURO-C2's either.**
- The NC2 arm solved it via conceptgraph-v1 at 94.3 %; the default ran out.
- It is the same schedule perturbation in the other direction.

**Unused allowance in the default.** A failing default solve typically stops before its allowance: 319 of 415 dev592
failures, 32 of 42 dev83 and 9 of 18 SM55 stop at 80-87 % without exhausting. That allowance is unused today.

**Scorer.** In training, the ground-truth tuple was missing from the beam of 10 about 85 % of the time
(`train_log.txt`), so the scorer is the main limit.

## Next (run 2, `PREREG2.md`)

1. **Placement:** NEURO-C2 runs only on the allowance a full default solve leaves unused. The default is charged and
   decided exactly as without it, so it can only add answers (or wrong fits).
2. **Scorer v2:**
   - six target-relative value features: prefix / suffix of the target, shorter than it, element-wise ≤ / ≥ / = it;
   - more on-policy rounds (6 × 250 generated tasks).
   - TEACH / DREAM-1 generators are added once TEACH lands on main.
