# ASK-1 pre-test: result (2026-12-22)

## Verdict under the frozen rule

**GO: ASK-1 stage 1 with n = 8 visible cases at 600 reference s** (`results/verdict.md`, rule in `PLAN.md` section 3,
frozen at e71b203).

- **The GO sits exactly on the threshold.** The rule asks for some single cell with at least 4 of the 12 H12 concepts
  acquired. Exactly one of the 12 cells qualifies: n = 8, b = 600, with exactly 4. No other cell has more than 3.
- The positive control passed. E12 reached 12 of 12 at 10 of the 12 cells. The two exceptions were at b = 10: 10 of 12
  at n = 16 and 9 of 12 at n = 32. The unit gate passed.
- The run was complete: 8 workers, 216 jobs, 523 rows, no fatal worker and no row error.

What a GO shows is narrow (PLAN section 3): with 8 examples and 600 s, search reaches 4 concepts it lacked. It says
nothing yet about a lesson pipeline: types, worked steps, storage as a named entry.

## Numbers

H12 concepts acquired (exact on 32 fresh hidden cases, same cell on 2 of 3 case sets):

| visible cases | 10 s | 60 s | 180 s | 600 s |
|---|---|---|---|---|
| 8 | 0 | 3 | 3 | **4** |
| 16 | 0 | 1 | 3 | 3 |
| 32 | 0 | 0 | 1 | 3 |

- Acquired at some cell: H12 4 of 12, E12 12 of 12.
- Visible-fit but hidden-wrong programs: H12 12, E12 4. Two H12 concepts had only wrong fits.
- Witnesses (written by the custodian, re-verified on Verda): 12 of 12 verified within the kernel's limits.
  - Sizes 6, 6, 10, 21, 21, 22, 22, 23, 24, 26, 31 and 41 nodes.
  - Generic forms used (concepts per form): element body 9, paired rows 4, composed constant 6, broadcast whole-list
    value 3.

## Readings (descriptive, not part of the rule)

**Which four.** The 4 acquired concepts are H03, H08, H09 and H12. Their witnesses have 6, 6, 22 and 10 nodes: the
three smallest witnesses, plus one of 22 nodes. No concept whose witness has more than 22 nodes was acquired.

**More budget helped little.** At n = 8 the count goes 0 / 3 / 3 / 4 at 10 / 60 / 180 / 600 s. Sixty times the budget
of 60 s added one concept.

**More examples did not help.** At every budget, 16 or 32 visible cases acquired as many or fewer than 8 did.

**Who found them, and how large** (selected programs whose recorded text was not truncated; a literal counts as one
node):

| concept | hidden-exact solves | found by | found sizes | witness size |
|---|---|---|---|---|
| H03 | 9 | deduce 7, conceptgraph 1, neuro_c2 1 | 5 (×5), 6 (×2) | 6 |
| H08 | 9 | deduce 8, conceptgraph 1 | 5 (×8) | 6 |
| H09 | 3 | compose1 3 | 15 (×2) | 22 |
| H12 | 8 | bidir 8 | 15 (×5) | 10 |

- The size-5 programs are one node smaller than the witness because they use a constant literal where the witness
  computes the constant from the input.
- H09's program is smaller than the witness. H12's is larger.

**Why the other eight were missed** (labels from the traces, `results/trace_analysis.json`). The witness's operators
were offered in every case, so no label is "missing operator".

| label | concepts | confidence |
|---|---|---|
| built a program but chose another | H02, H10 | medium |
| right form, but deeper than search reached | H01, H04, H05, H06, H07, H11 | low |

The recorder does not yet report a strategy's stop reason or the depth it reached, so "too deep" is inferred from
witness size and from where the work went. The failure-profiler session is adding a stop-reason event.

**Memory peers overrun their allotment.** On H12 solves, reference seconds spent and allotted, summed:

| peer | 10 s | 60 s | 180 s | 600 s | total | finds |
|---|---|---|---|---|---|---|
| macfac-v1 | 267 / 72 | 1779 / 377 | 5376 / 1000 | 16816 / 2992 | 24238 / 4441 (5.5×) | 0 |
| conceptgraph-v1 | 217 / 72 | 1148 / 367 | 2625 / 742 | 7611 / 1964 | 11602 / 3145 (3.7×) | 7 |

- From the code: the allotment in the STRATEGY_STARTED event is exactly what the peer receives. There is no later
  reallocation of leftover time.
- The peers (`engine/exnihilo/reasoning.py`, `_macfac` and `_conceptgraph`) turn seconds into a candidate count, at
  12,000 candidates per second, and read no clock or meter. Their real cost per candidate is higher, so they overrun.
  Only the solve's overall meter limit bounds them.
- On H12, macfac-v1 spent more work than any other strategy and found nothing. Totals by strategy (s): macfac 24,238,
  deduce 14,550, bidir 13,829, conceptgraph 11,602, compose1 5,349, mh2 2,703, decompose 1,055, const1 13.
- This is a lead for the scheduler, not a result. Nothing here tests capping the peers.

**Value of the GO** (custodian counts from ORACLE-2's existing rows; neutral H-numbers). These count the tasks whose
H12 concepts would all be available, with E12 counted as available.

Of the 300 failed tasks that ORACLE-2's D arm solved:
- 100 have all their H12 concepts among the 4 acquired. That includes 43 that need no H12 concept, so 57 need at least
  one.
- Greedy curve, adding one concept at a time: 100 → H01 123 → H02 147 → H10 170 → H11 202 → H05 224 → H04 249 → H06 270
  → H07 300.

Of all 409 failures:
- 153 have all their H12 concepts among the 4 acquired. That includes 89 that need none, 37 of them with no resolvable
  concepts.
- Greedy curve: 153 → H05 182 → H04 217 → H01 244 → H02 283 → H06 309 → H07 346 → H10 372 → H11 409.

These are upper bounds: they assume the acquired concepts reach the D arm's exact opaque operators.

## Integrity and disclosures

- **A stopped earlier job.** An earlier job at **4515dcd** was started and stopped after about 5 minutes, with no
  result read. It was replaced by **e71b203**, with the same rule plus descriptive tracing. e71b203 is the run of
  record: Verda, 12 minutes, exit 0, balance 408.06 → 407.94 USD.
- **Notes after the freeze** are in `NOTES-after-freeze.md`. `PLAN.md` is exactly as frozen. That file also holds the
  local 6-node probe, which used synthetic inputs and sits outside the rule.
- **Allowance jitter (audit D6).** META1V2's per-worker work bank can shift a solve's allowance by up to about 1
  reference s with timing. This matters only for near-misses at 10 s. No cell's verdict depends on a 10 s solve: every
  H12 count at b = 10 is 0.
- **A trace-analysis defect, fixed after the run.** The run's own analysis (`results/trace_analysis_as_run.json`)
  merged traces by episode id. That id is unique only within one worker's recording: it is a per-process counter plus a
  hash of the first 400 characters of the cases, and the 8-, 16- and 32-case sets share those characters.
  - 107 of 379 ids repeated across worker files, so starts were paired with the wrong finishes. That produced negative
    spans, such as const1 at −297 s, and distorted the spent/allotted ratios.
  - `analyze_traces.py` now keys on (worker file, episode). `results/trace_analysis.json` is the corrected output; it
    has no negative spans, and its labels are the same as the run's.
  - The verdict comes from the rows, not the traces, and is unaffected.
  - Recorder note: episode ids are not unique across processes.
- **Not used.** `verda_trace.sh` (44b987e), a fallback trace job, was never launched.
- **No concept code or answers are committed.** The commit holds keys, counts and flags. The trace files and rows
  (`search/rows.jsonl`, `traces/`) stay on the build machine. Both trace files were checked to hold no programs.
- **Evidence label:** development. The concepts, case generators and witnesses were written by same-vendor model
  sessions, and the custodian also wrote the witnesses.
