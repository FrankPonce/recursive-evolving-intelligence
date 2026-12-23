# P3 VERIFIER run 2: KEEP OFF, P3 PARKED (Verda Turin 16V, commit cbd631f, 2026-12-21)

Raw outputs: `results/run2/` and `results/run2-smoke/`. Model v2 (`rei/verifier_model.json`, sha256 15a7e67f...; v1 weights,
contested-only abstention, PREREG2.md). VERIFIER stays an off-by-default single-shot extra (`REI_SS_EXTRAS=VERIFIER`).
Under the agreed limit, a second miss ends the dev iterations.

## Frozen rule (PREREG2.md): rules 1 and 2 fail, 3 and 4 pass, 0 errors
| work 10 s | B hidden-valid / wrong | V | M (diagnostic) |
|---|---|---|---|
| dev592 | 175 / 2 | 173 / 2 | 174 / 2 |
| dev83 | 20 / 10 | 20 / 10 | 20 / 10 |
| SM55 | 12 / 0 | 12 / 0 | 12 / 0 |
| total wrong fits | 12 | 12 | 12 |

## Counts from row fields (no per-task inspection of hidden tests)
| set | abstained, B correct | abstained, B wrong | reranked ok -> ok | reranked wrong -> wrong | reranked wrong -> ok |
|---|---|---|---|---|---|
| dev592 work | **2** | 0 | 10 | 0 | 0 |
| dev83 work | 0 | 0 (1 abstention on a task without hidden tests) | 2 | 1 | 0 |
| dev83 wall | 1 | 2 | 5 | 2 | 1 |

- **dev83, work 10 s:** contested-only abstention removed none of the 10 wrong fits. Neither MULTIHYP's Occam arm nor
  the verifier reranked any of them. At 10 s these wrong fits have no fitting competitor that behaves differently on
  REI's probes: they are uncontested single explanations, or the alternatives agree with them on the probes.
- **dev592, work 10 s:** both losses are contested abstentions on correct fits. Contested correct fits are common on
  dev592 (MULTIHYP OFFLINE.md: 75 of 126 correct fits are contested). Of B's 2 wrong fits, M reranked 1, and it stayed
  wrong.

## What the evidence says for any future attempt (runs 1 and 2 together)
1. **Hypothesis generation is the bottleneck, not ranking.**
   - Reranking was harmless in both runs: 0 hidden-valid losses. At work 10 s it was also useless: every swap kept the
     outcome, mostly equivalent forms such as a literal vs its digit-built constant.
   - On generated data the same reranker fixed 22 to 28 net tasks per 748. There, the hypothesis sets contain real
     alternatives; dev's do not.
   - A verifier needs a richer candidate set first: several BEHAVIORALLY DISTINCT visible fits per task. Possible
     sources: strategies continuing past their first fit for k distinct probe behaviors, probe-discriminating search,
     the COND / COVER synthesizers, and extended compute.
2. **The wrong fits that remain at 10 s are uncontested.** Only judging a single hypothesis on its own can remove them,
   as run 1's abstention did (8 wrong removed on dev83). That judgment cost correct fits at 12 correct per 8 wrong
   across sets. Its calibration came from generated families and did not transfer to dev.
   - Any future single-hypothesis abstention needs training data from a distribution close to the benchmark's:
     generators modeled on dev's task categories, string tasks included (v1 had integers only). It also needs a
     calibration check on a frozen, dev-like but non-evaluation split before any benchmark run.
3. **Abstention is costly under this rule.** "Hidden-valid not lower on any set" means abstention needs near-perfect
   precision. Observed on dev: run 1, 12 correct lost for 8 wrong removed; run 2 (contested only), 2 correct lost for
   0 wrong removed. Contested is not a safe gate on dev592.
4. **Reranking alone** (abstention off) is a safe passenger, with 0 losses in both runs. It is worth a new frozen rule
   only together with a hypothesis-generation upgrade that produces distinct alternatives at 10 s.
5. **Reusable as is:**
   - families.py, gen.py (REI's own hypotheses labeled by held-out cases), train.py, summary.py, verda_verifier.sh
     (SKIP_TRAIN / OUT);
   - the MULTIHYP literal-runner fix (8e91bd0), which is independent of the verifier and stays.
