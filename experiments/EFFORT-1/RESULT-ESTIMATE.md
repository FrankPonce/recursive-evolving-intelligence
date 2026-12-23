# EFFORT-1 estimate: result (PLAN.md, frozen in 1a642d1 before any benefit number)

**Choice under the frozen rule:** **budget-up**: give a larger allowance from the start to the tasks a predictor flags.
It has the largest recoverable benefit on the EVAL tasks (R = +16.2 correct-answer units). TEST-PLAN.md designs its
test.

**Validity:** every number below comes from tasks where both alternatives were actually run, in the same run, under a
work budget. budget-up and budget-retry were run only on generated tasks, so they have no dev estimate. Nothing here
estimates a decision on tasks or configurations where its alternative was not run.

`estimate.py` → `estimate.json`. λ = 1.65e-13 correct answers per work unit (META-1 RESULT-AB), so 1 reference second
of work ≈ 0.0165 answers. Split by sha256(task id): FIT for fitting, EVAL for judging.

| decision | EVAL samples (distinct tasks) | gains / losses | wrong +/− | mean work cost (s-eq) | always act ΣV | oracle | H | **R** (EVAL) | R (FIT) |
|---|---|---|---|---|---|---|---|---|---|
| **budget-up** (gen) | 1,270 (254) | 20 / 0 | 0 / 0 | 0.81 | +3.0 | 22.1 | 19.1 | **+16.2** | +14.4 |
| nc2 (dev + gen) | 816 (178) | 9 / 0 | 0 / 0 | 0.79 | −1.7 | 8.9 | 8.9 | +1.4 | +4.6 |
| sel (dev) | 70 | 0 / 0 | 0 / 0 | 0.00 | −0.003 | 0.002 | 0.002 | −0.002 | 0.0 |
| mh2 (dev + gen) | 1,075 (231) | 12 / 12 | 6 / 12 | 3.86 | −62.5 | 23.2 | 23.2 | −0.7 | +11.9 |
| spec (gen) | 444 (74) | 289 / 0 | 12 / 0 | −3.31 | +301.3 | 312.3 | 11.0 | −61.9 | −64.0 |
| budget-retry (gen) | 413 (413) | 59 / 0 | 29 / 0 | 46.38 | −286.1 | 42.3 | 42.3 | −77.2 | −54.0 |

Dev vs generated (EVAL):
- mh2: dev R −1.6 (always act +4.7, 6 gains, 6 fewer wrong fits); gen R −3.8.
- nc2: dev R +2.4; gen R −1.0.

## Reading

- **spec (COVER-4):** always acting is already best: 289 gains, 0 losses, and cheaper. There is nothing to recover by
  choosing, and the predictor only loses.
- **budget-retry** (60 s after a failure at 10 s) finds 59 more answers but costs about 46 s of work each, and 29 of
  its answers are wrong. Priced in work, it does not pay, and the predictor cannot pick the winners.
- **mh2** has the largest headroom (H 23.2), but its gains and losses are rare and balanced: 12 / 12 on 4 distinct
  tasks with a gain. A predictor fitted on FIT (+11.9) does not carry over to EVAL (−0.7). That matches META-1: MH2's
  value is protection against wrong fits that a correctness predictor does not see.
- **nc2** recovers a little (+1.4): skip NC2 where it is predicted useless. That is consistent with NC2 being cheap and
  rarely useful.
- **budget-up** wins on the rule, but on thin evidence:
  - its 20 EVAL gains are **4 distinct tasks**, each counted at up to five larger budgets (10.5–13 s);
  - 7 more tasks have V > 0 because the larger allowance found the same answer more cheaply (stage caps scale with the
    allowance);
  - the predictor acts on 285 of 1,270 samples and recovers 16.2 of the 19.1 headroom. It works on FIT (+14.4) and on
    EVAL, so it generalizes across tasks within the generated material;
  - whether that transfers to dev is exactly what the test must show.

**What the saved runs cannot say** (INVENTORY.md): a second look at a found program, more budget on dev for any
default configuration, stage reallocation inside a solve, and tracker switching (TRACKER-SEL / EDEN lesson 2).
