# Audit fixes: Gate 0 on the defaults, and the scoreboard before and after

**GATE 0: PASSED**


## Independence and Gate 0: single-shot default (Rei(mode='single-shot'), seq-8192), dev592 + dev83 + SM55

| run | rows | differing rows | of them dev592 | fields |
|---|---|---|---|---|
| ss_w8_h0 (reference) | 724 | | | |
| ss_w4_h0 | 724 | 0 | 0 |  |
| ss_rev_h0 | 724 | 0 | 0 |  |
| ss_w1_h0 | 724 | 0 | 0 |  |
| ss_w8_h1 | 724 | 0 | 0 |  |
| ss_w1_h1 | 724 | 0 | 0 |  |
| ss_cut | 724 | 0 | 0 |  |
| board_after | 724 | 0 | 0 |  |

## Gate 0: lifelong default (contexts, LIB-BOUND, TEACH, learning; seq-8192)

| run | rows | differing rows | of them dev592 | fields |
|---|---|---|---|---|
| life_w8_h0 (reference) | 640 | | | |
| life_w1_h0 | 640 | 0 | 0 |  |
| life_w8_h1 | 640 | 0 | 0 |  |
| life_w1_h1 | 640 | 0 | 0 |  |
| life_cut | 640 | 0 | 0 |  |

**Control, before the fix (af68c25), 8 workers against 1:** 717 rows differ, 693 of them in units or outcome.

## Scoreboard, work 10 s, 8 workers: main af68c25 and this commit (information, not a gate)

| set | tasks | before: valid / wrong | after: valid / wrong | gained | lost | other outcome changes | rows with other units |
|---|---|---|---|---|---|---|---|
| dev592 | 592 | 183 / 2 | 182 / 2 | 0 | 1 | 0 | 528 |
| dev83 | 77 | 25 / 6 | 25 / 6 | 0 | 0 | 0 | 19 |
| sm55 | 55 | 36 / 1 | 36 / 1 | 0 | 0 | 0 | 24 |
| all | | 244 / 9 | 243 / 9 | | | | |

### Tasks with another outcome (1; also changed_tasks.json)

| set | task | before | after | fields | bonus before |
|---|---|---|---|---|---|
| dev592 | S1A:S1-A-L1-12 | valid | unsolved | found, fit, hidden_kernel, via, program | 0.133003 |

## Provenance (new commit)

- commit recorded: "6a1a258d0e4022bcc17154460a8213fc2a9484c9"; native build from this tree and native3 in every worker: yes
- fallbacks: none
