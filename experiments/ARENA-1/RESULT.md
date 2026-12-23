# ARENA-1, REI against CrossBeam: result (2026-12-22)

**Run:** Verda, one NVIDIA A100-SXM4 40 GB, AMD EPYC 7642, freeze `cba31f0`, exit 0, 6.8 hours, about $12 at $1.73 per hour. Launched by the main session. REI is main at
`ee8d0e9` (scoreboard 243 / 9), single-shot defaults. CrossBeam ran unmodified with its published PyTorch (1.10.2). Aggregates in `results/full-2026-12-22/`. The rows contain
programs and are not committed; `runs_sha256.txt` identifies them.

## Verdict under the frozen rule: REI BEHIND

**Within 30 seconds REI solves 61 of CrossBeam's 127 string tasks, CrossBeam 93.** All three REI runs solved 61; CrossBeam's solved 92, 94 and 93. Solved in at least 2 of 3 runs:

| both | only REI | only CrossBeam | neither |
|---|---|---|---|
| 54 | 7 | 39 | 27 |

Exact two-sided McNemar test: p = 0.0000018. REI had one CPU core; CrossBeam had one CPU core and the GPU. "Solved" means that the program reproduces the visible examples. The plan expected REI
to lose, probably clearly.

**Reproduction gate: passed.** With its published settings CrossBeam solved 91, 96, 94, 95 and 95, mean 94.2. Published: 95.4; accepted: 92.4 to 98.4.

## Integrity

| check | result |
|---|---|
| files against `FREEZE.sha256` | 552 files, all match |
| native build matches its sources | yes |
| checkpoint | size and git hash match; import scan accepted |
| isolation of the outside code | no network, own user, REI not readable, empty environment |
| made-up tasks before the match | passed |
| tasks lost to adapter failures | 0 in every run |
| programs that fail their visible examples | 0 |
| REI's kernel against her compiled program | 0 disagreements where both exist |

**One exception to that last check.** One program per REI run at 10, 30 and 60 s could not be compiled to Python ("no compilation profile"), so REI's own kernel alone confirmed it. At 30 s it is the
same SyGuS task in all three runs, and CrossBeam solved that task in all three runs too. Without it REI has 60 and CrossBeam has one task more to itself, so the verdict stays.

## More time does not help REI here

*Everything from here on is descriptive and has no verdict.*

| solved within | 1 s | 3 s | 10 s | 30 s | 60 s |
|---|---|---|---|---|---|
| REI, one CPU core | 4 | 38 | 60 | 61 | 60 |
| CrossBeam, GPU | 54 | 76 | 86 | 93 | 97 |
| CrossBeam, one CPU core | 30 | 46 | 63 | 72 | 78 |

REI at 30 s and CrossBeam on the GPU: median of three runs. All others: one run.

- **REI's curve is flat after 10 s: 60, 61, 60.** Six times the time gains nothing. Her runs at 10, 30 and 60 s together solve 62 different tasks. So between 10 and 60 s, **time is not what she
  lacks on these tasks.** This run cannot say what is missing: operations, guidance or the way she searches. Limits above 60 s were not tried.
- **CrossBeam still gains:** from 86 to 97 between 10 and 60 s.
- **The GPU is not the whole difference.** On one CPU core each, CrossBeam solves 72 at 30 s against REI's 61. At 10 s they are close, 63 and 60. At 1 and 3 s REI is far behind.
- **REI's solve time follows her limit.** The median for solved tasks is 5.9 s at a limit of 10 s, 13.6 s at 30 s and 24.9 s at 60 s. She plans her phases from the limit, so these times show her schedule more
  than the difficulty of the tasks. CrossBeam's median at 30 s is about 0.7 s.

## Where REI loses

| | tasks | both | only REI | only CrossBeam | neither |
|---|---|---|---|---|---|
| SyGuS | 89 | 42 | 7 | 20 | 20 |
| new (BUSTLE authors) | 38 | 12 | **0** | 19 | 7 |
| one input | 88 | 43 | 5 | 27 | 13 |
| two inputs | 33 | 9 | 2 | 9 | 13 |
| three inputs | 6 | 2 | 0 | 3 | 1 |

- **She is behind in every group** with more than a handful of tasks, and furthest on the new set: 12 of 38 against 31.
- **She finds no program at all** for the 66 tasks she misses in each 30 s run. None was late.
- REI solved the same 61 tasks in all three runs. For CrossBeam, 20 tasks changed from run to run.

## Unseen cases, new set only

The SyGuS tasks have no unseen cases, so nothing can be said about generalization there.

| at 30 s, 38 new tasks | REI, runs 0 / 1 / 2 | CrossBeam GPU, runs 0 / 1 / 2 |
|---|---|---|
| fits the visible examples | 12 / 12 / 12 | 29 / 29 / 30 |
| also passes every unseen case | 10 / 10 / 10 | 26 / 18 / 24 |
| wrong fits | 2 / 2 / 2 | 3 / 11 / 6 |
| **passes in at least 2 of 3 runs** | **10** | **26** |

CrossBeam stays ahead when only programs that generalize count. It also returns more wrong fits, and their number varies between runs. With 12 fits, REI's share of wrong fits is too uncertain to compare.

## Memory and compute, 30 s runs

| | REI | CrossBeam, GPU | CrossBeam, one CPU core (60 s run) |
|---|---|---|---|
| peak main memory | 0.58 to 0.62 GB | 5.3 GB | 0.47 GB |
| peak GPU memory (tensors) | none | 0.17 GB | none |
| CPU time for all 127 tasks | 0.70 h | 0.61 to 0.65 h, 60 s limit | 0.99 h |

- CrossBeam's figures come from its 60 s runs, which are read at every limit, so its CPU time cannot be compared directly with REI's 30 s runs.
- REI's peak at a 60 s limit is 1.03 GB. CrossBeam's 5.3 GB appears only with the GPU, so it is probably the GPU software rather than the search; this was not examined.
- **Training is not in this table.** CrossBeam was trained for this domain on generated tasks; REI was not.

## Limits

- **Development evidence, not independent.** The tasks are public, and the language models that helped write REI may have seen them. REI's `neuro_c2` component is inspired by CrossBeam.
- **Whole systems are compared, not search methods.** CrossBeam's operations were chosen for these tasks. REI's string support is recent.
- **Only the string half of CrossBeam's benchmark.** REI cannot represent its relational-logic tasks and would score 0 there.
- **REI ran with one process.** Her default would use every free core. That was fixed beforehand, to give both systems one core.
- **The curve points** at 1, 3, 10 and 60 s and the CPU figures are single runs. Differences of a few tasks there mean little.
- REI has since changed (scoreboard 246 / 9). This result is for `ee8d0e9`.

## What follows

- **The 127 tasks stay closed to REI's builders, and nothing is tuned on them.** No task was read to write this result; the breakdowns are the ones named in the plan.
- Any later run on these tasks must be labeled "after adopting CrossBeam's operations", as the plan requires (section 3).
- This result cannot justify a change of defaults, and none is made.
