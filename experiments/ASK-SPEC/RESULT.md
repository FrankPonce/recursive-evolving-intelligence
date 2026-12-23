# ASK-SPEC: result (2026-12-22)

## Verdict under the frozen rule (PLAN.md, `score.py`): NO-GO

Derived specs do not describe the missing piece.

| condition | needed | measured | outcome |
|---|---|---|---|
| 1. own match on opened failures | >= 30 % | **8.3 %** (25 of 300) | fails |
| 2. spec rate on not-opened failures, at most half the rate on opened ones | <= 0.5 x 85.3 % | **83.5 %** (not opened) vs **85.3 %** (opened) | fails |
| 3. placebo match, at most a third of condition 1 | <= 2.8 % | **0 %** (0 of 300) | passes |

- **Condition 1:** one of the task's own concepts satisfied one of its counted specs on 25 of the 300 failures that
  ORACLE-2 opened with those concepts.
- **Condition 2:** specs are found on almost every failure, opened or not, so having a spec says nothing about whether a
  concept would open the task.
- **Condition 3:** the placebo concepts matched no spec, so the 25 own matches are not chance.

The mechanism is not iterated (main session's instruction).

**Consequence for ASK-1.** Gap descriptions of this kind are not used to decide whether to ask or what to ask for. ASK-1
keeps asking after a failure, with the other changes from `docs/research/when-to-ask.md`, and asks directly without a
bigger-budget retry (ASK-RETRY).

**Run.** Verda, freeze `0b67bfe` (`claude/ask-spec`, built on ASK-RETRY 56cd624 and audit-candidate 6a1a258), launched
by the main session, 9 minutes, unit gate 19 tests OK. Development material (dev592, written by same-vendor model
subagents).

**Custodian check.** mbx ran it with `experiments/ASK-SPEC/match.py` at 4bb6fb1 (`claude/ask-spec-match`), committed
before any spec was seen, run once. It returned only (id, own match, placebo match) per failed task. The score is mbx's
run of the frozen `score.py`, copied here as `results/run1/score.json`. The specs and matches files were not opened by
the author of this record.

**Committed aggregates** (`results/run1/`): `aggregate.json`, `summary.jsonl` (task ids and spec counts only),
`base_summary.json`, `score.json`, `env.txt`, `data_sha256.txt`, `unit.log`, `run.log`. `specs.jsonl` holds values
derived from tasks and stays with the custodian.

## Integrity

| count | value |
|---|---|
| base rows (dev592, `NEW+ALL+M2r+W2`, work 10 s, native3) | 592 rows: 182 hidden-valid, 2 wrong fits, 0 errors |
| failed set | 410 (409 on ORACLE-2's lists, 1 not listed and not scored) |
| specs derived | 410 of 410 failures, 0 errors |
| custodian matches | 410 rows |
| observation only | no solver module imports `rei/specgap.py` (unit-tested), and it runs in its own processes after the solve run |

## Descriptive counts (after the result; not part of the rule)

**From the run** (`aggregate.json`):
- **Counted specs on 348 of 410 failures:** 345 have a branch spec, 205 a map spec, 7 a filter spec.
- **Owned specs only:** no failure had owned specs and no counted spec. An owned spec, which REI's pool already
  satisfies, appeared on 12 failures alongside counted specs.
- **By family**, failures with a counted spec: S0 92 of 98, S1 99 of 108, S2 84 of 105, S3 73 of 99.
- **Pool size:** 3,999 values per task on average.

**Reported by mbx** (custodian side; counts only):
- **Own matches by the number of missing concepts.** Grouped by the number of the task's own missing concepts, in
  increasing order: 13 of 58, 11 of 132, 1 of 103, 0 of 7. Matches fall off as more concepts are missing, as one spec
  describes at most one piece.
- **A check with one-element lists** leaves the total at 25.
- **Own matches on not-opened failures:** 0 of 109.

## Limitation declared before the run

PLAN.md said, before any run, that most failures would have some counted spec (a 3-task smoke had specs on every
task), so condition 2 might fail for that reason alone, and that the conditions would not be changed for it. That is
what happened: specs are near-universal, both among failures a concept opens and among those it does not.

## Limits

- The specs come from REI's level-2 pool only; a piece that needs a deeper pool value is out of reach.
- One run on development material; dev592 by same-vendor model subagents.
- The custodian decided how a concept is applied to a spec (list-level or element-level pairs, `CUSTODIAN.md`).
