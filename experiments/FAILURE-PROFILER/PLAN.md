# FAILURE-PROFILER: why REI fails, from her own traces

Priority P1 of 2026-12-22 (HANDOFF "Priorities from 2026-12-22"; brief `rei-build/briefs/failure-profiler.md`).
Development diagnostic, not a decision about a default. Material: dev592 (same-vendor model subagents wrote it),
development label.

## Question

For every task REI fails on dev592 at work 10 s, which of eight causes hold, measured from REI's own trace, and how
many solves could a perfect fix of each cause recover at most?

## What was added to the recorder (rei/observe.py)

Observation stays off by default. With it on, rows are identical (tests/test_observe.py: OFF vs DEEP on the default
backend; tests/test_failure_profiler.py: OFF vs DETAILED on the Python backend; on Verda the identity is checked on the
native3 backend, step 3 below). No per-candidate log: every number is a counter the search already keeps, read at the
end of a stage, or a bounded scan.

| addition | where | for cause |
|---|---|---|
| search statistics on STRATEGY_FINISHED of deduce, bidir, const1, compose1 and every peer: `stop` (`found`, `allowance`: the stage reached its own allowance, `space`: it ended before its allowance, `exhausted`: the solve's allowance ended inside it), `generated`, `executed`, `executions`, `visits_logical` (deltas of the work meter's counters), `level_done`, `level_reached`, `new_behaviours`, `max_size` (size of the last kept behaviour), `enumerators` | `scope(..., stats=True)`; enumerators are noted by wrappers on `run` / `slice` of the Python, native bidir and native REI-best enumerators, which pass everything through | 1, 2, 6 |
| deduce: `depth_reached`, `frontier` | `deduce.PROBE` (a no-op hook, `None` unless recording) | 2, 6 |
| `partial_best`, `partial_cases`, `partial_full`: the most visible cases any kept behaviour matched, and how many behaviours matched them all, compared from the enumerator's own behaviour keys (at most 20,000 per enumerator; nothing executed). Available for Python enumerators and the native REI-best wrappers; the native bidir enumerator keeps no keys, so bidir on native3 is unknown here | `_partial` | 3, 5 |
| library offer: entries, offered names (at most 300), library digest; per distinct digest its names (at most 2,000), and the bodies of entries not recorded earlier in the recording (a growing lifelong library is not re-written) | MEMORY_RETRIEVED `library-offer` (DETAILED), wrapping `scheduler.note_knowledge` | 4 |
| visible signature: `relations` (rei/relate.py on the visible cases) and a 12-hex hash with the input and output kinds | TASK_RECEIVED | 7 |

Cause 8 uses what was already recorded: stage allotments (`seconds`), the scheduler's stage caps (`cap_given_s`) and
skipped stages. Per-stage report over **all** tasks (solved included) and over the failed ones: runs, reference seconds
spent and allotted, finds, finds per reference second spent, runs that overran, stop reasons.

Episodes are keyed on (worker file, occurrence of the episode's TASK_RECEIVED): episode and event ids restart in every
recording and repeat across worker processes (ASK-1 pre-test: 107 of 379 repeated); a test covers two workers sharing an
id and a repeated id inside one file.

## Two outputs, kept apart

- **Developer report** may use hidden outputs of development tasks: the row's `hidden_kernel` and `mh_oracle`, the task
  files' hidden cases (cause 4). It does not read ORACLE-2 (see "Outside check").
- **REI view** uses only what REI could know: her trace events, the visible row fields (`arm`, `id`, `found`, `fit`,
  `via`, `units`, `exhausted`, `error`), the visible cases and the library she held. `rei_view()` accepts only a
  `VisibleRecord` built by `visible()`. tests/test_failure_profiler.py shows that changing every hidden field (and the
  hidden cases) leaves the REI view unchanged, that the record has no hidden key, and that the REI-view code never names
  a hidden field.

## Frozen labels (profiler.py; thresholds are module constants)

A failed task is a row that is not hidden-valid (no program, or a visible fit that fails the hidden cases). Every cause
is `present`, `absent` or `unknown`; unknowns are counted and reported.

| cause | label rule (REI view) | developer report adds | max recoverable (upper bound) |
|---|---|---|---|
| C1 duplicate candidates | the stage with the most work among those reporting behaviours (>= 200 candidates generated) has a new-behaviour share at most 0.6 times the run's median for that stage (medians over every traced task of the run, solved and failed: REI's own traces); unknown if no such stage or no median. The pooled repeated share (1 - new / generated) over failed and over all tasks is reported separately | nothing | present and C2 present (duplicates cost only when work ran out) |
| C2 search ran out (work-bound) | present if the solve crossed its allowance (row `exhausted` true) or any stage stopped `allowance` / `exhausted`; absent if every stage that ran stopped `space`; else unknown. Detail: per-stage work and stop reasons over the failed tasks | nothing | present |
| C3 useful partial solution | some stage's kept behaviours matched at least half, but not all, of the visible cases (n >= 2); absent if measured and fewer; unknown if no stage measured it | nothing | present |
| C4 relevant knowledge not activated | a library entry fits every visible case and was not offered; unknown without an offer record, without the library, or with a truncated offer list | the entry must also fit the hidden cases | present (developer) |
| C5 correct candidate discarded | a visible fit was refused past the allowance (the episode's CANDIDATE_SELECTED found a program, but the row has none and is exhausted: the acceptance guard of rei/work.py runs outside the recorder), or a behaviour matching every visible case was kept by a stage while no program was returned. Recorded, not counted: MH2 alternatives that disagreed | MH2 held a hidden-valid group (`mh_oracle.any`) that was not returned | present |
| C6 missing operator or abstraction | present as `space ended` (C2 absent: every search ended before its allowance); otherwise `search ran out` (C2 present) or unknown | nothing (ORACLE-2 is the outside check, after the freeze) | `space ended` |
| C7 repeated structure | at least 3 failed tasks share the visible signature | nothing | present |
| C8 cost misprediction | a stage **overran its share** (spent more than 1.5 times its allotment; ASK-1 pre-test lead: the memory peers turn seconds into a candidate count and overrun), or a stage stopped at its scheduler cap while the solve left at least 10 % of its allowance unspent, or a stage was skipped for lack of time; unknown without cap records | nothing | present |

### Overlap, primary label, recoverable solves

Every label that applies is kept (per task: the list of causes present). One **primary label** per task is the first
present cause in this frozen order (most specific and actionable first; C2 is the generic "ran out", C7 a grouping
rather than a mechanism):

C5 correct candidate discarded, C4 knowledge not activated, C3 useful partial, C6 missing operator or abstraction
(`space ended`), C1 duplicate candidates (only with C2), C8 cost misprediction, C2 search ran out, C7 repeated structure;
a task with none is "no cause present (unknown)".

The ranked table has one row per cause plus that "unknown" row, with: **tasks** (the cause applies; the most a perfect
fix of that cause alone could recover), **only label** (tasks where it is the only cause present), **primary**, and
**unknown** (the cause could not be judged). Recoverable counts are never added across causes. Each count is an upper
bound; C4 (an existing entry solves the task) and C5's MH2 part are close to exact.

### Coverage: how much of the search each cause sees

Reported per cause and view: for C1, C2, C3, C6, C8 the share of the failed tasks' charged work spent in stages that
report the needed measurement; for C4, C5, C7 the share of failed tasks with the needed record; plus a fixed note of what
each cannot see. In particular C3 (and C5's fitting-behaviour part) does not see native bidir, which keeps no behaviour
keys; C2 / C6 do not see specialists, the portfolio or MH2 (no stop reason); C4 checks single entries only.

### Lifelong runs

The tool reads lifelong rows as well as bench_mode's: any `rows-*.jsonl` and `trace-*.jsonl` in the run folder (for
example ONE-REI's `rows-<family>-<arm>.jsonl`, with `--arm ON`), every episode tagged with a task id (a lifelong task may
solve more than once: offers and libraries are taken over all its solves, allowances added), and the task file through
`--tasks` (ONE-REI writes `tasks.jsonl`). A lifelong runner must open `observe.recording('DETAILED', trace-...jsonl,
append=True)` and set `observe.TAG[0]` to the task id before each solve; ONE-REI does not do this yet.

## Validation before reading real failures

Local check before the freeze (laptop, Python backend, one worker, outside the repository): the real planted set passed
(0 misses of 15 expected labels, with the final `dup` task and the relative C1 rule). The native3 run on Verda repeats it (step 2). The same planted set run with observation OFF gave identical rows
(identity.py: 0 of 7 rows differ). Laptop wall times were too noisy to measure overhead (one task: DETAILED 4.7 to
8.6 s, OFF 5.8 to 7.6 s across repeats); cProfile puts the new statistics at about 0.23 s per 10 s-of-work solve,
mostly the partial-match scan. Step 3 measures it on Verda.


1. Synthetic planted traces, at least one per cause and per outcome (tests/test_failure_profiler.py, TestCauses).
2. Real planted tasks (planted.py) solved through the same harness, arm, backend and budget as the real run; the check
   must pass before the dev592 profile is computed (the Verda script stops otherwise):
   `dup` (all-zero inputs of even lengths) C1 present; `noise` (arbitrary outputs) C2 present and C6 `search ran out`; `partial`
   (sorting fits 3 of 4 cases) C3 present; `cluster-a/b/c` (three arbitrary same-length tasks) C7 present; `control`
   (sorting) solved. Both views must give the expected label. C4, C5, C6 `space ended` and C8 cannot be steered into
   in a real solve on purpose and are validated only on synthetic traces (disclosed).

## Outside check: missing abstraction against ran out of search (after the freeze)

ORACLE-2 found which of its 409 failed dev592 tasks become hidden-valid with their own concepts (300) and which do not
(109). Its rows are not read before the freeze. After the run, the main session gives the two task-id lists and
`agreement.py` compares them with `labels.jsonl` (task ids and labels only). The frozen prediction is the **REI view's**
C6 label (visible material only), so the check asks whether REI could tell by herself that she lacks a concept, the
signal ASK-1 needs in order to ask: `space ended` predicts "D solved" (a missing abstraction), `search ran out` predicts
"D not solved". Reported (REI view first; the developer view is identical for C6):
the C6 x list table, agreement, Cohen's kappa, the precision of `space ended` for solvable against the base rate, the
primary label x list (descriptive), and the overlap with ORACLE-2's 409 both ways (listed but not failed here, failed
here but not listed). The label counts as useful for
finding missing abstractions only if that precision exceeds the base rate by at least 10 points and kappa >= 0.20;
otherwise the report says it does not separate the two.

## Run (Verda, launched by the main session; `verda_profiler.sh`, SMOKE=1 for the smoke)

- Repository at this plan's freeze commit, based on claude/audit-candidate a1f43ba (independent exam tasks, so the
  failed set is today's true one); data staged by the custodian:
  `data/dev/S[0-3][AB]-io.json` (dev592). No ORACLE-2 data.
- Step 1: native build; unit gate (`tests.test_failure_profiler`, `tests.test_observe`, `tests.test_provenance`).
- Step 2: planted validation (native3, work 10 s); stop on any miss.
- Step 3: native identity and overhead: the first 64 dev592 tasks with REI_OBSERVE=OFF and =DETAILED, same workers;
  rows must be identical in `found`, `via`, `program`, `units`, `exhausted`, `fit`, `hidden_kernel`, `mh_oracle`; stop
  otherwise. Overhead reported descriptively: wall per task (DETAILED / OFF, one run each, not a gate), trace bytes per
  task.
- Step 4: dev592, arm `NEW+ALL+M2r+W2` (today's single-shot default, as ORACLE-2 arm A), work 10 s, native3,
  REI_OBSERVE=DETAILED, every task, `--no-compile`. The failed set is this run's (agreement.py reports its overlap
  with ORACLE-2's 409).
- Step 5: `profiler.py` -> `profile.json` (counts only) and `labels.jsonl` (task ids and labels only).

Estimate: 592 x 10 s of work plus 2 x 64 x 10 s plus the planted 7 x 10 s, about 2.0 hours of work; on 8 workers
about 20 minutes plus the build.

## Integrity counts (reported)

rows, hidden-valid, wrong fits, failed (expected near 409; today's main may differ from ORACLE-2's ddfa933), failed
with a trace, truncated episodes, stats errors, libraries recorded, most episodes per failed task, planted misses,
identity mismatches.

## Outputs

Commit only `profile.json`, `labels.jsonl` (ids and labels), `planted.json`, `identity.json`, `env.txt`, `data_sha256.txt`, `unit.log`, `run.log`.
Never traces, rows or logs that contain task content.

## Disclosures

- Development material written by same-vendor model subagents; the profile describes REI on dev592 only.
- The thresholds (200 candidates, 0.6 of the stage median, half the cases, 10 % unspent, 3 per cluster) were set before
  any dev592 trace was read and are not tuned afterwards. C1 was first an absolute cut (10 %, then 20 % new). Local
  planted runs (Python backend) showed that about 80 % of generated candidates repeat a behaviour on every task (bidir
  0.17 to 0.24 new on arbitrary, all-zero and constant inputs), so an absolute cut labels everything or nothing; the rule
  became relative to the run, and the planted `dup` task became the most degenerate variant tried (all-zero inputs of
  even lengths: bidir 0.114 new, 0.58 of the median). Because repetition is that uniform, a fix for it would act on every
  task, which the per-task C1 label understates; the pooled repeated share is reported for that reason.
- C8 is expected to be common: in the local planted run every failed task stopped at 84 to 89 % of its allowance while
  deduce and bidir both stopped at their caps. The unspent share per task is reported (quantiles).
- Partial matching (C3, part of C5) is unavailable for native bidir; such tasks count as unknown unless another stage
  measured it.
- Cause 4 checks single entries only (an entry alone fits); entries that would help inside a larger program are not
  counted.
- The overhead number is a single wall measurement on one machine (descriptive; the median-of-3 rule applies to wall
  gates, and this is not one).
