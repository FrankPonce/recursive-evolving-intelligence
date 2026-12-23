# META-1 v2 in the single-shot default: confirmation result (2026-12-21)

Run: commit 5fe38c4 (claude/meta1-default), Verda CPU-TURIN.16V.64G, 19.7 min incl. smoke. Rule: PREREG3.md (frozen before results). Arms in every invocation, order rotated: new default (META1V2 with the per-Rei work bank) vs current default (-noMETA1).

| measure | current default | new default |
|---|---|---|
| work 10 s total (hidden-valid / wrong) | 243 / 9 | 244 / 9 |
| work 10 s total units | 5.749e14 | 5.698e14 (-0.9 %) |
| dev592 | 182 / 2 | 183 / 2 |
| wall 10 s dev83, 3 runs (hidden-valid / wrong / total s) | 30/11/470.7, 30/11/471.0, 30/11/471.8 | 31/11/456.5, 31/11/456.8, 31/11/457.3 |
| median wall | 471.0 s, 30 correct | 456.8 s, 31 correct |

All five conditions hold: total work not higher, no set lower, wrong fits not higher, median wall not higher, median wall hidden-valid not lower. Verdict: KEEP META1V2 IN THE DEFAULT.

dev592 bank: MH2 skipped 28 times; bonus 92.0 s paid over 525 solves; 16.2 s withdrawn beyond base allowances. The one changed task (S1A:S1-A-L1-12) was solved via conceptgraph-v1 with a 0.133 s bonus after a policy skip.

Meaning: a small, clean gain at matched work and latency. REI now decides per task whether MH2's extra hypothesis generation is worth running, keeps MH2 where it is likely to replace a wrong first answer (the Stage C lesson), and spends the saved work on tasks still searching. Off: NO_META1, REI_LEGACY_DEFAULTS=1.
