# SELF-1: does a persistent learner know what it knows? (design brief, 2026-12-22; not frozen)

Direction: the owner, through Astra's review of 2026-12-22. Purpose: a controlled test of REI's knowledge about herself, for the
Cambridge proposal (deadline 31 January 2027) and for ASK-1, curiosity and strategy choice. No claim about consciousness,
experience or self-modification.

## Question
Before solving, can REI predict (a) whether she will solve the task within her budget, (b) at what cost, (c) whether a given piece
of knowledge, another strategy, more budget, more examples or a lesson would change the outcome? Do the predictions follow changes
in HER, not only the difficulty of the task? Do better predictions give better decisions at the same total work?

## The control that decides whether this is self-knowledge
A predictor can score well by learning which tasks are hard for anyone. So the main measure is **within task, between forks**: two
checkpoints of REI that differ only in what they were taught get the same task. An outside predictor that sees only the task must give
both the same answer. Credit for self-knowledge is only what is gained over it, on tasks where the two forks really differ.

## Predictors, same training data and same charged cost limits
1. Base rate. 2. Task only (the outside observer). 3. Today's internal signals (stop reasons, partial fits; known to be weak:
FAILURE-PROFILER, ASK-SPEC, when-to-ask). 4. Learned self-model: task plus a compact description of her state (what she has learned,
applicability, past record per procedure and strategy, remaining work). 5. Self-model plus detailed search state, as an upper reading.
Small models only (counts, logistic regression, small trees, a tiny network at most). No language model. No hidden answers as inputs;
training labels are outcomes she could observe or that come from development forks, and each is named.

## Interventions (each with its prediction written down before the run)
Remove a skill; teach a skill; teach an irrelevant one; cut or raise the budget; disable a strategy; a misleading lesson; restore an
earlier checkpoint. A good self-model moves where the outcome moves and stays still where it does not. Report both.

## Measures
Calibration and a proper score (Brier or log), gain over the task-only observer on tasks where forks differ, accuracy of "which
knowledge helps" against an ablation, error of predicted cost, and the decision test: solved per total work when the model picks the next
step, against today's fixed order and against the task-only picker.

## Order
1. **Offline pre-test, no new run:** saved development rows already hold forks on the same tasks: CURRICULUM-2 BASE against TAUGHT on
   dev592 (28 lost, 5 gained), ORACLE-2's arms, ASK-RETRY's budgets, PEER-METER's arms. How many tasks differ between forks, is that
   enough to train and test anything, and does state add anything over the task? If too few tasks differ, say so and design the forks.
2. Plan with sizes, power, bars in the adoption score where a default is concerned, cost.
3. Material: development first. The confirmatory run needs fresh sealed families, and the owner's approval.

## Limits to state
The signals are built by the developers; REI does not volunteer them. Development material so far, written by same-vendor models. Results on
one small symbolic learner say nothing direct about large models; what it offers is ground truth and causal access.
