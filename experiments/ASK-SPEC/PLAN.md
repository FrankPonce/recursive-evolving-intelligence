# ASK-SPEC: can REI describe the missing piece of a failed task from her own pool?

**Status:** plan, stage and runner, frozen before any run (2026-12-22). Development material only (dev592). This is
design 3 of `docs/research/when-to-ask.md`.

**Base:** `claude/ask-retry` (audit-candidate 6a1a258 + ASK-RETRY). Its base rows are reused when present.

## Question

For a task REI fails, can she write down a small input/output specification that the missing piece must satisfy,
using only her visible cases, her own search and her own library? And does that description point at the right
concept?

## Mechanism: `rei/specgap.py`, observation only, off by default

**Nothing in the solver imports this module, and it patches nothing.** It runs only in `derive_run.py`'s own processes,
after the solve run, and never under a work meter. It therefore cannot change what REI solves or is charged, nor any
process cache a later solve reads. `tests/test_specgap.py` checks both: no solver module imports it, and importing it
leaves the solver unchanged.

**Pool.** For each failed task, the pool is:
- her bottom-up enumerator run to level 2 on the visible inputs (level-capped, deterministic). Every dev592 failure
  completed level 2 at work 10 s;
- inside her solve context: TEACH, the single-shot profile, her named library entries and her substrate;
- plus her library entries applied to the input;
- at most 6,000 values per task.

**Specs.** Each spec is a set of input/output pairs the missing piece must satisfy:

| kind | condition | the missing piece |
|---|---|---|
| map | an element-wise function from a pool value to the target, consistent across all positions and cases | an element function |
| filter | the target is an ordered subsequence of a pool value, with kept and dropped values disjoint | a predicate |
| branch | the target is a pool value with a remainder concatenated on either side, or a pool value plus or minus a remainder element-wise | a branch computing that remainder from the input |

**Counted and owned.** A spec is *counted* when it has at least 4 distinct input points and her own pool does not
satisfy it. "Satisfy" means an element function or predicate in her pools that fits, or a pool value equal to the
remainder. A spec her pool satisfies is recorded as *owned*: the piece is something she has, so search reach, not a
concept, fell short.

Duplicate specs (identical pairs) are kept once. At most 20 counted specs per task go to the custodian.

## Steps (Verda; `verda_ask_spec.sh`, SMOKE=1 first)

1. Native build; unit gate (`tests.test_specgap`, `tests.test_ask_retry`, `tests.test_provenance`).
2. Base rows. Reuse `results/ask-retry/base` if present. Otherwise run dev592, `NEW+ALL+M2r+W2`, work 10 s, native3.
   The failed set is every row that is not hidden-valid.
3. `derive_run.py`: specs for every failed task, from visible cases only, one process per worker. Outputs:
   - `summary.jsonl`: ids and counts, committed;
   - `aggregate.json`: counts, committed;
   - `specs.jsonl`: values derived from tasks; for the custodian only, never committed.

## Custodian check (mbx; `CUSTODIAN.md`)

For each failed task the custodian checks:
- **own match:** does one of the task's own concepts satisfy at least one of its counted specs?
- **placebo match:** does a placebo set satisfy one? The placebo set is the same number of concepts from other
  families, drawn as ORACLE-2's arm P draws them.

The custodian returns `matches.jsonl` (id, own_match, placebo_match). Specs and concepts stay with the custodian.

## Decision (frozen now; `score.py`)

GO only if all three conditions hold on ORACLE-2's 409 failures (opened = solved with own concepts, 300; not opened,
109):

1. **M1, own match.** At least 30 % of the opened failures have a counted spec matched by one of their own concepts.
   This is the number written in when-to-ask.md.
2. **Discrimination.** The share of not-opened failures with any counted spec is at most half the share of opened
   failures with one. This is also from when-to-ask.md.
3. **M3, placebo control (added here).** The placebo match share on the opened failures is at most one third of M1.
   With up to 20 specs per task, chance matches must be ruled out.

Otherwise NO-GO. Failures in this run that are not on ORACLE-2's lists are reported and not scored.

## Reported descriptively

- Share of failures with a counted spec, overall and by kind, and by family.
- Share with only owned specs: a lead for "more search, not a lesson", to compare with ASK-RETRY.
- Mean pool size.
- Own matches among the not-opened failures.

## Disclosures

- The specs use REI's level-2 pool only. Pieces that need a deeper pool value are out of reach.
- Expected before the run: most failures will have some counted spec. In a local smoke on 3 toy tasks every task
  had one, mostly map specs, so condition 2 may fail for that reason alone. The conditions are not changed for that.
  Local smoke: synthetic io, 2 workers, 0 errors, outside the repository.
- The custodian decides how a concept is applied to a spec (list-level or element-level pairs, `CUSTODIAN.md`).
- dev592 was written by same-vendor model subagents. One run.

## Cost and outputs

**Estimate:** about 410 tasks at roughly 1 to 3 s each in one process (laptop toy: 1 to 2 s per task on the Python
backend). Minutes on 16 workers. Well under $1, plus the base run if ASK-RETRY's base is absent (about 3 minutes).

**Commit:** `aggregate.json`, `summary.jsonl`, `env.txt`, `data_sha256.txt`, `unit.log`, `run.log`, and later
`score.json`. Never `specs.jsonl` or rows.
