# WHEN-TO-ASK offline check: plan (committed before anything is computed, 2026-12-22)

**Question.** Among REI's failed dev592 tasks, can a signal she can compute herself tell which failures her own missing
concepts would open, better than asking after every failure? Asking after every failure is right 73.3 % of the time
(300 of 409).

**Data, all existing; nothing new is run.**
- Rows and traces of the FAILURE-PROFILER run: freeze `2a61703`, Verda, dev592, work 10 s, native3, observation
  DETAILED. The rows are `D:/Repos/rei-build/fpr/out/results/failure-profiler/dev592/rows-w*.jsonl` and the traces
  `trace-w*.jsonl`.
- ORACLE-2's outcome labels (`D:/Repos/rei-build/fpr/oracle2_ids.json`): 300 failed tasks solved with the task's own
  concepts (arm D), 109 not. They are used for scoring only.
- No concept or family files are opened.

**Unit.** The 409 listed failures; one task that failed in the profiler run but is not in ORACLE-2's lists is
excluded. Label y = 1 if arm D opened the task.

**Folds: by task family.** The family is the id prefix S0, S1, S2 or S3 (sessions A and B together), giving 4 folds,
leave one family out. A signal's direction, and the combination's weights, are fitted on 3 families and scored on the
fourth. Family identity is never a feature.

**Signals (eight).** Each uses only what REI can see: the visible cases, her own search statistics in the trace, and her
record on other tasks of the same run.

1. **near miss.** The largest fraction of visible cases matched by any kept behaviour, over all stages
   (`partial_best / partial_cases`). Missing if no stage measured it.
2. **unusual repetition.** The main stage's new-behaviour share, divided by the run's median for that stage (C1's
   measure).
3. **compose1 ended early.** 1 if compose1 stopped with `space` (it ran out of candidates before its allowance), else 0.
4. **depth reached.** bidir's `level_done`.
5. **structure.** The number of relations in the visible signature (`rei/relate.py`, recorded on TASK_RECEIVED).
6. **own record on the signature.** Among the run's other tasks with the same visible signature, the share REI solved,
   computed without the task itself. Missing if the signature is unique.
7. **kind change.** 1 if the visible output kinds differ from the input kinds (for example list in, number out), from
   TASK_RECEIVED's `input_kinds` / `output_kinds`. The trace carries no case contents at DETAILED, and task files are
   not opened.
8. **combination.** Logistic regression on signals 1 to 7 (missing values filled with the training-fold median), fitted
   on 3 families.

**Measures.** All are computed out of family and pooled over the 4 folds.
- **AUROC**, pooled, and per held-out family.
- **Precision at the top 50:** of the 50 failures the signal ranks most likely to be opened, the share opened. The
  base rate is 0.733.
- **The reverse, "when not to ask":** precision at the top 50 for *not* opened, ranked by the lowest scores. The base
  rate is 0.267.

**Bar, fixed now.** A signal counts as a lead for "whether to ask" only if all three hold:
- pooled out-of-family AUROC >= 0.65;
- precision at the top 50 >= 0.85, which is 12 points over the base rate;
- AUROC > 0.5 on each of the 4 held-out families.

It counts as a lead for "when not to ask" if its reverse precision at the top 50 is >= 0.45 and its pooled AUROC is
>= 0.65. Every signal is reported, the failures included.

**Caveats, stated in advance.**
- These rows were looked at before (FAILURE-PROFILER RESULT), so any success is a lead, not a result.
- Four families is a small number of folds.
- The cluster split was already seen (73.3 % vs 74.1 %). Signal 6 is a different measure, REI's solve rate on the
  signature, but it was suggested by that table.

**Execution.** `offline_check.py` in this folder: one local process, about a minute, counts only. It prints the
measures and writes `offline_check.json` (aggregates only).

**Out of reach of this data, so not checked here:**
- "Which lesson first": how many failures each concept opens needs the concept-to-task mapping, which is custodian data.
- "When more search would have done it": no run at a larger budget exists.

Both are described in when-to-ask.md as checks for the custodian or for a Verda run.
