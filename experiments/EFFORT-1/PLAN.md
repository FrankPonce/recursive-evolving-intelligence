# EFFORT-1: when does extra effort change the outcome enough to justify its cost? (frozen plan, one iteration)

**Status:** frozen 2026-12-22. The decision rule and the benefit measure below were committed before any benefit
number was computed. Branch `claude/effort-value`, from main ddfa933. Next-cycle item 5.

Material and validity: INVENTORY.md. Estimates are made **only where both alternatives were actually run on the same
task in the same run** (work budget, deterministic). They say nothing about tasks or configurations where the
alternative was not run.

## Decisions estimated

From INVENTORY.md:
- **mh2**: alternatives after an incumbent;
- **nc2**: NC2 after a failure;
- **sel**: MH2V.1 support;
- **budget-up**: a larger allowance from the start;
- **budget-retry**: retry at 60 s after a failure at 10 s;
- **spec**: COVER-4 activation.

## Benefit measure (in correct-answer units)

For each applicable task i of a pair, with arm A taking the action and arm B not:

  V_i = (hv_A − hv_B) − (wrong_A − wrong_B) − λ · (units_A − units_B)

- **hv:** hidden-valid (the task's held-out cases).
- **wrong:** fits the visible cases but fails the hidden ones. A wrong answer costs as much as a correct one gains.
- **λ = 1.65e-13 correct answers per work unit:** the default's marginal gain per unit of work, measured on
  generated tasks between 10 and 12 s (META-1 RESULT-AB). It is a prior number from a different experiment, used only
  to price work.
- **budget-retry:** the action's cost is the retry's own units (the 10 s already spent is sunk). Its hv / wrong are
  the retry's outcome against "no answer".

Per decision, on a split S:
- **fixed best** = max(Σ V_i, 0): always act, or never act, whichever is better;
- **oracle** = Σ max(V_i, 0);
- **headroom H** = oracle − fixed best;
- **recoverable R** = Σ over the tasks where the predictor says act, of V_i, minus fixed best.

## Fit and evaluation on separate tasks

- **Split:** a task goes to FIT or EVAL by sha256(task id) mod 2. The same task is in the same split in every run and
  at every budget.
- **Predictor (one family, fixed here):**
  - logistic regression, class-weighted, L2 (META-1 `analyze.fit_logistic`);
  - label V_i > 0; act if and only if P ≥ 0.5;
  - trained on FIT samples of that decision (every source and budget), evaluated on EVAL.
- **Features:** decision-time information only.
  - Every decision: the visible-case task features (META-1 `analyze.task_features`).
  - mh2 and sel add the incumbent as seen without the action: work fraction, route, searches, size, route one-hot
    (META-1 `row_features('mh2')`).
  - nc2 and budget-retry add the failed solve's work fraction and route.
  - budget-up and spec add only the route, because the decision precedes the solve.
- **Dev labels are used for measurement only.** A predictor fitted on dev outcomes is never shipped. The test
  designed for the chosen decision trains on generated tasks only.

## Decision rule (which ONE decision gets a test)

1. A decision qualifies only if it has at least 20 applicable EVAL samples.
2. Pick the qualifying decision with the largest **R on EVAL**, summing dev and generated sources (both reported
   separately). Ties go to the larger H on EVAL.
3. If no decision has R > 0, pick the one with the largest H on EVAL. Its test must then begin with a predictor stage
   on generated tasks.
4. Design a frozen test for that decision only (TEST-PLAN.md, with an LF Verda script if it needs a run).

**Reported regardless, per decision:** applicable samples (FIT and EVAL), gains / losses / wrong +/−, mean work cost,
fixed best, oracle, H and R on both splits, and dev vs generated separately.

## One iteration

This plan, one estimate (`estimate.py`, light log parsing, one process on the laptop), one designed test.
