# PEER-METER: result (2026-12-22)

## Verdict under the frozen rule (PLAN.md)

All ten gates pass (`results/run1/verdict.md`).

**ADOPT B in the single-shot profile only.** Part 1 passes (246/9 against 243/9). Part 2 fails: lifelong 1330/77 -> 1366/89, wrong fits +12 where 3
were allowed. A and C stay off.

## B's accounting change: the concept graph is charged nothing

**Read B's numbers with this.** B builds conceptgraph-v1's graph once per process and set of memories, and charges it on no use, the first included. In OFF and A every solve that reaches this peer pays for
that build (about 0.34 reference s when complete, `DIAGNOSIS.md`). So part of B's +3 over OFF is computation the budget does not see. **A, which charges the graph, has
245/9**: of the +3, +2 come from holding the peers to their share and +1 appears only with the uncharged graph. A alone does not reach the +3 of the rule.

CPU time summed over the 724 rows of each run (`cpu_s`), beside the counts:

| arm | valid / wrong | charged work, reference s | CPU s, task order (8 workers) | CPU s, reversed (5 workers) |
|---|---|---|---|---|
| OFF | 243 / 9 | 5625 | 2879 | 2535 |
| A | 245 / 9 | 5297 | 3059 | 2898 |
| B | 246 / 9 | 5291 | 3097 | 2849 |

- B uses more CPU than OFF (+8 % and +12 %) although it is charged 6 % less. A does too (+6 % and +14 %), so most of that is not the uncharged graph.
- B against A is +1 % in one order and -2 % in the other: no visible extra CPU, since the graph is built once instead of in every solve.
- These totals are rough. Runs shared the machine, and the task-order runs also recorded traces. The base tree, whose rows are identical to OFF's, used 2143 s. Differences between arms are smaller than that spread.

**The new scoreboard of record, 246/9, carries the label `v8+graph0`.** The old one, 243/9, is `v8`. The two are not at equal charged computation.

## Decision after the result: B also in the lifelong default

This is not the frozen verdict. It was decided **after** the lifelong numbers were seen, by the main session, to whom the owner had delegated the choice
(2026-12-22), as with LIB-BOUND. The measure is the one new plans use (docs/methodology.md): extra right - 2 x extra wrong = 36 - 24 = **+12**.
That measure was itself adopted after this result was known, so B's lifelong adoption is not a confirmed prediction.

Lifelong transitions, OFF -> B (6400 solves per arm; the 8 streams reorder the same tasks, so distinct tasks are the better count):

| change | solves | distinct tasks |
|---|---|---|
| none -> right | 49 | 17 |
| none -> wrong | 7 | 3 |
| right -> wrong | 5 | 2 |
| right -> none | 8 | 4 |

**The 5 right -> wrong solves** (looked at after the result; nothing repaired). Neither is a wrong answer of the peers themselves; both come from bidir.
- `S0-B-L3-04`, 3 solves: a schedule effect. With the peers held to their share, LIB-BOUND's first phase ends earlier and the second phase starts
  with more allowance, so bidir's cap grows from 1.04 s to 1.20 s. It then finds a program that fits the visible cases only
  (`reverse(d_every2(d_scan(d_nsort(x))))`), before conceptgraph-v1 gives the right one from memory. One of the three solves was replayed from its checkpoint: both answers
  come out as recorded, and OFF gives the same wrong program when only that cap is set to 1.20 s. In all three B gives this same program.
- `S2-B-L1-08`, 2 solves of one stream (WXYZ): a knowledge effect. B newly and correctly solved `S1-B-L1-02` earlier and stored it (`d_m859a8533a4`). bidir now answers
  `d_init` of that memory, which fits the visible cases only, instead of `d_tail` of an older memory (`d_m3a6e96986e`), which was right.

## Part 1, single shot (hidden-valid / wrong; work 10 s, 724 tasks)

| set | OFF | A | B | C |
|---|---|---|---|---|
| dev592 | 182 / 2 | 183 / 2 | 184 / 2 | 182 / 2 |
| dev83 | 25 / 6 | 25 / 6 | 25 / 6 | 25 / 6 |
| SM55 | 36 / 1 | 37 / 1 | 37 / 1 | 38 / 1 |
| total | 243 / 9 | 245 / 9 | **246 / 9** | 245 / 9 |
| needed: total +3, no set down by more than 2, wrong at most +2 | - | +2, fails | **+3, passes** | +2, fails |

B passes with no margin. PLAN.md expected +3 to be unlikely for A and B.

## Run record

- Freeze `dbacee8`, base `a1f43ba`, Verda. First machine: AMD EPYC 7B13, 16 slots, job `pmr`.
- That machine reached its deadline (149 min) during the last gate stream, `life_BASE` (OFF against a1f43ba, one lifelong stream): 681 of 808
  rows were written. All single-shot runs, `life_OFF` and `life_B` were complete.
- Completion (job `pm2`, a second machine): the finished outputs were copied unchanged, and only `life_BASE` was run again, from its beginning, with the
  frozen script's command and the same trees (`pm2/stage/run_pm2.sh`). Then the frozen `verdict.py final` ran once. The partial stream was not used.
- The run stopped for time, not for its content: no result decided it, and no arm was rerun. The gate compares charged work and rows, which do not depend on the machine.
- The completion took 25 minutes and ended with exit code 0. `env.txt` describes the first machine.

## Stages (reported beside the rule)

In B, conceptgraph-v1 spends 320 s where it spent 900 s and makes 19 finds where it made 6 (16.8 s per find, before 150.1 s). macfac-v1 spends 323 s where it
spent 639 s and makes 58 finds where it made 83; most tasks it no longer finds are answered by compose1 either way. decompose-v1 inherits the time: 588 s to 1003 s, 7 finds to 38.
A find is not a final answer.

One of B's gains, S0A:S0-A-L2-11, had a full visible fit inside conceptgraph-v1 under the old default too, which was dropped when the stage's cap ran out (`../TRACE-LOOP/LEAD5-RESULT.md`).

## What changed in the defaults

B runs in every `Rei.solve` of both profiles (`rei/defaults.py`, `PEER_SHARE_DEFAULT`), rows labeled `v8+graph0`. `REI_PEER_SHARE=0` switches it off;
`REI_LEGACY_DEFAULTS=1` runs without it, as before. With `REI_PEER_SHARE=0` both modes gave main `5f9128f`'s rows on 9 tasks each (label `v8`; the default prints `v8+graph0`). Tests: `tests/test_peer_share_default.py`. The merged default was compared with `REI_PEER_SHARE=B` on 2 tasks in both modes (identical).
With the check script's comparison, on the laptop: 8 tasks and one lifelong session (75 rows) equal arm B's measured rows, and 8 tasks with `REI_LEGACY_DEFAULTS=1` equal main `175ee49`.
**Check of the merged default on Verda** (`verda_check_default.sh` at `4aec944`, 27 min, `results/default-check/`): **IDENTICAL**.
- The default without switches equals arm B's measured rows on 724 of 724 tasks: 246 valid, 9 wrong, `v8+graph0`.
- `REI_LEGACY_DEFAULTS=1` equals main before the merge (`175ee49`) on 724 of 724: 138 valid, 15 wrong, `v7`.
- The lifelong default equals arm B's stream XYZW in all 808 rows. The unit gate passed.

`cascade.py` had written `accounting_version: v7` into the configs of lifelong runs whose workers ran v8, this run included; fixed for later runs, old files unchanged.

## Limits

Development tasks that REI was tuned on. Single shot passes with no margin. The lifelong streams reorder the same tasks and are not independent. No wall-clock claim.
