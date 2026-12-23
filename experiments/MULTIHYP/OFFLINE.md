# MULTIHYP step 0: offline measurement on existing development outputs (2026-12-20)

**Script:** `experiments/MULTIHYP/offline.py`.
- **Hypotheses:** for each task, the distinct visible fits that any arm of a run found at the same allowance. That is
  an upper bound on what independent strategies could produce within one allowance.
- **Scoring:** rules are scored against the base arm's own first fit, the incumbent.
  - Fixes: incumbent hidden-wrong → pick hidden-valid.
  - Breaks: incumbent hidden-valid → pick hidden-wrong.
- **Probes:** REI-generated inputs (`rei/study.py` `probe_inputs`). Their outputs are never known; they only measure
  disagreement.
- **Counts:** `results/offline.json`.

| run | base | arms | fits | correct / wrong | wrong with a correct alternative | contested (probe disagreement): wrong / correct | Occam | Occam + constant penalty | agreement |
|---|---|---|---|---|---|---|---|---|---|
| dev 592 (CONST-1 Stage A, v6) | B1 | 18 | 133 | 126 / 7 | **5** | 5/7 vs 75/126 | **+5, 0 breaks** | +1, 0 | +1, 0 |
| dev 592 | B0 | 18 | 121 | 114 / 7 | 5 | 5/7 vs 75/114 | +5, 0 | +1, 0 | +1, 0 |
| EXT-3 dev (benchmark mode) | NEW+ALL | 2 | 29 | 15 / 14 | 0 | **7/14 vs 0/15** | 0 | 0 | 0 |
| EXT-3 dev, library run | NEW+ALL | 2 | 22 | 10 / 12 | 1 | 6/12 vs 1/10 | +1, 0 | +1, 0 | +1, 0 |
| COMPOSE-1b dev (v7) | B1 | 7 | 133 | 126 / 7 | 0 | 0/7 vs 2/126 | 0 | 0 | 0 |

## Readings

- **Dev:** when strategies differ (18 arms), most wrong first fits (5 of 7) have a correct alternative at equal budget.
  The simplest fitting program (expanded nodes) picks it every time, with no break among 126 correct fits.
  - All 5 are the same failure: deduce picked an arbitrary threshold inside the valid interval (52, 57, 45, 49, 35)
    where a round one was intended (50, 60, 40, 30). CONST-1's constraint stage produced the round ones.
- **EXT-3:** only two arms ran, so there were almost no alternatives to choose from. But probe disagreement there is
  highly discriminative: 7 of 14 wrong fits are contested, against 0 of 15 correct. MULTIHYP has to generate
  alternatives itself, by letting the strategies keep searching.
- **Disagreement alone is not a selection rule on dev** (75 of 126 correct fits are contested there). It is a signal
  for where to spend alternative search, and the learned verifier (PRIORITY 3) can use it.

## Step 1: working result in ordinary solving (local, 1 worker, 10 s, Python, accounting v7)

**Setup:** `rei/multihyp.py` (switch S; cross1 plugin `rei.multihyp:plugin`; PARALLEL-B `rei.multihyp:member`), on 47 dev
tasks: every 15th task plus the 7 known wrong-first-fit tasks. The sample is biased towards wrong fits on purpose: it
checks fixes and breaks.

| arm | fits | hidden-valid | wrong fits | losses vs B1 |
|---|---|---|---|---|
| B1 | 18 | 11 | 7 | – |
| B1 + MULTIHYP | 18 | **16** | **2** | **0** |

**What happened:**
- All 5 threshold tasks were fixed: the round-constant alternative from the CONST-1 constraint stage or a constant
  re-solve replaced deduce's arbitrary threshold. The other 2 wrong fits had no competing alternative.
- Exam fingerprints were unchanged and overshoot stayed bounded.

**A guard was needed.** Without it, the alternatives phase could cross the strict allowance, and work_mode then
rejects the whole solve, incumbent included: 2 losses in the first run. Alternatives and selection now run under a
lower work limit with a 5 % reserve. If that limit is exhausted, the incumbent is returned; that happened once.
