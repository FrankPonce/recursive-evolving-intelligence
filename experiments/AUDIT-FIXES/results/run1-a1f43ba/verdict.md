# Audit fixes: Gate 0 on the defaults, and the scoreboard before and after

**GATE 0: FAILED**

- DEFECT Independence and Gate 0: single-shot default (Rei(mode='single-shot'), seq-8192), dev592 + dev83 + SM55: ss_w4_h0 differs from ss_w8_h0 in 346 rows
- DEFECT Independence and Gate 0: single-shot default (Rei(mode='single-shot'), seq-8192), dev592 + dev83 + SM55: ss_rev_h0 differs from ss_w8_h0 in 349 rows
- DEFECT Independence and Gate 0: single-shot default (Rei(mode='single-shot'), seq-8192), dev592 + dev83 + SM55: ss_w1_h0 differs from ss_w8_h0 in 351 rows
- DEFECT Independence and Gate 0: single-shot default (Rei(mode='single-shot'), seq-8192), dev592 + dev83 + SM55: ss_w1_h1 differs from ss_w8_h0 in 351 rows
- DEFECT Independence and Gate 0: single-shot default (Rei(mode='single-shot'), seq-8192), dev592 + dev83 + SM55: ss_cut differs from ss_w8_h0 in 159 rows
- DEFECT Independence and Gate 0: single-shot default (Rei(mode='single-shot'), seq-8192), dev592 + dev83 + SM55: board_after differs from ss_w8_h0 in 40 rows

## Independence and Gate 0: single-shot default (Rei(mode='single-shot'), seq-8192), dev592 + dev83 + SM55

| run | rows | differing rows | of them dev592 | fields |
|---|---|---|---|---|
| ss_w8_h0 (reference) | 724 | | | |
| ss_w4_h0 | 724 | 346 | 306 | nc2 |
  - `S0A:S0-A-C-04` nc2: {'pool': 400, 'found': None, 'proposals0': 1320, 'exhausted': False, 'proposals': 660} | {'pool': 400, 'found': None, 'proposals0': 3300, 'exhausted': False, 'proposals': 660}
  - `S0A:S0-A-C-10` nc2: {'pool': 400, 'found': None, 'proposals0': 2640, 'exhausted': False, 'proposals': 660} | {'pool': 400, 'found': None, 'proposals0': 6600, 'exhausted': False, 'proposals': 660}
  - `S0A:S0-A-L2-09` nc2: {'pool': 400, 'found': None, 'proposals0': 0, 'exhausted': False, 'proposals': 660} | {'pool': 400, 'found': None, 'proposals0': 1320, 'exhausted': False, 'proposals': 660}
  - `S0A:S0-A-L2-10` nc2: {'pool': 400, 'found': None, 'proposals0': 0, 'exhausted': False, 'proposals': 660} | {'pool': 400, 'found': None, 'proposals0': 1320, 'exhausted': False, 'proposals': 660}
  - `S0A:S0-A-L2-14` nc2: {'pool': 400, 'found': None, 'proposals0': 1320, 'exhausted': False, 'proposals': 660} | {'pool': 400, 'found': None, 'proposals0': 1980, 'exhausted': False, 'proposals': 660}
  - `S0A:S0-A-L2-15` nc2: {'pool': 400, 'found': None, 'proposals0': 0, 'exhausted': False, 'proposals': 660} | {'pool': 400, 'found': None, 'proposals0': 660, 'exhausted': False, 'proposals': 660}
| ss_rev_h0 | 724 | 349 | 309 | nc2 |
  - `S0A:S0-A-C-04` nc2: {'pool': 400, 'found': None, 'proposals0': 1320, 'exhausted': False, 'proposals': 660} | {'pool': 400, 'found': None, 'proposals0': 31020, 'exhausted': False, 'proposals': 660}
  - `S0A:S0-A-C-10` nc2: {'pool': 400, 'found': None, 'proposals0': 2640, 'exhausted': False, 'proposals': 660} | {'pool': 400, 'found': None, 'proposals0': 23969, 'exhausted': False, 'proposals': 660}
  - `S0A:S0-A-L1-09` nc2: {'pool': 400, 'found': None, 'proposals0': 0, 'exhausted': False, 'proposals': 660} | {'pool': 400, 'found': None, 'proposals0': 28726, 'exhausted': False, 'proposals': 660}
  - `S0A:S0-A-L1-10` nc2: {'pool': 400, 'found': None, 'proposals0': 0, 'exhausted': False, 'proposals': 660} | {'pool': 400, 'found': None, 'proposals0': 25740, 'exhausted': False, 'proposals': 660}
  - `S0A:S0-A-L2-03` nc2: {'pool': 400, 'found': None, 'proposals0': 0, 'exhausted': False, 'proposals': 660} | {'pool': 400, 'found': None, 'proposals0': 29040, 'exhausted': False, 'proposals': 660}
  - `S0A:S0-A-L2-05` nc2: {'pool': 400, 'found': None, 'proposals0': 660, 'exhausted': False, 'proposals': 660} | {'pool': 400, 'found': None, 'proposals0': 28066, 'exhausted': False, 'proposals': 660}
| ss_w1_h0 | 724 | 351 | 311 | nc2 |
  - `S0A:S0-A-C-04` nc2: {'pool': 400, 'found': None, 'proposals0': 1320, 'exhausted': False, 'proposals': 660} | {'pool': 400, 'found': None, 'proposals0': 19800, 'exhausted': False, 'proposals': 660}
  - `S0A:S0-A-C-10` nc2: {'pool': 400, 'found': None, 'proposals0': 2640, 'exhausted': False, 'proposals': 660} | {'pool': 400, 'found': None, 'proposals0': 20460, 'exhausted': False, 'proposals': 660}
  - `S0A:S0-A-L1-10` nc2: {'pool': 400, 'found': None, 'proposals0': 0, 'exhausted': False, 'proposals': 660} | {'pool': 400, 'found': None, 'proposals0': 660, 'exhausted': False, 'proposals': 660}
  - `S0A:S0-A-L2-03` nc2: {'pool': 400, 'found': None, 'proposals0': 0, 'exhausted': False, 'proposals': 660} | {'pool': 400, 'found': None, 'proposals0': 1320, 'exhausted': False, 'proposals': 660}
  - `S0A:S0-A-L2-05` nc2: {'pool': 400, 'found': None, 'proposals0': 660, 'exhausted': False, 'proposals': 660} | {'pool': 400, 'found': None, 'proposals0': 1980, 'exhausted': False, 'proposals': 660}
  - `S0A:S0-A-L2-06` nc2: {'pool': 400, 'found': None, 'proposals0': 660, 'exhausted': False, 'proposals': 660} | {'pool': 400, 'found': None, 'proposals0': 2640, 'exhausted': False, 'proposals': 660}
| ss_w8_h1 | 724 | 0 | 0 |  |
| ss_w1_h1 | 724 | 351 | 311 | nc2 |
  - `S0A:S0-A-C-04` nc2: {'pool': 400, 'found': None, 'proposals0': 1320, 'exhausted': False, 'proposals': 660} | {'pool': 400, 'found': None, 'proposals0': 19800, 'exhausted': False, 'proposals': 660}
  - `S0A:S0-A-C-10` nc2: {'pool': 400, 'found': None, 'proposals0': 2640, 'exhausted': False, 'proposals': 660} | {'pool': 400, 'found': None, 'proposals0': 20460, 'exhausted': False, 'proposals': 660}
  - `S0A:S0-A-L1-10` nc2: {'pool': 400, 'found': None, 'proposals0': 0, 'exhausted': False, 'proposals': 660} | {'pool': 400, 'found': None, 'proposals0': 660, 'exhausted': False, 'proposals': 660}
  - `S0A:S0-A-L2-03` nc2: {'pool': 400, 'found': None, 'proposals0': 0, 'exhausted': False, 'proposals': 660} | {'pool': 400, 'found': None, 'proposals0': 1320, 'exhausted': False, 'proposals': 660}
  - `S0A:S0-A-L2-05` nc2: {'pool': 400, 'found': None, 'proposals0': 660, 'exhausted': False, 'proposals': 660} | {'pool': 400, 'found': None, 'proposals0': 1980, 'exhausted': False, 'proposals': 660}
  - `S0A:S0-A-L2-06` nc2: {'pool': 400, 'found': None, 'proposals0': 660, 'exhausted': False, 'proposals': 660} | {'pool': 400, 'found': None, 'proposals0': 2640, 'exhausted': False, 'proposals': 660}
| ss_cut | 724 | 159 | 119 | nc2 |
  - `S2A:S2-A-C-08` nc2: {'pool': 400, 'found': None, 'proposals0': 16679, 'exhausted': False, 'proposals': 660} | {'pool': 400, 'found': None, 'proposals0': 0, 'exhausted': False, 'proposals': 660}
  - `S2B:S2-B-C-07` nc2: {'pool': 400, 'found': None, 'proposals0': 18480, 'exhausted': False, 'proposals': 660} | {'pool': 400, 'found': None, 'proposals0': 2640, 'exhausted': False, 'proposals': 660}
  - `S2B:S2-B-C-09` nc2: {'pool': 400, 'found': None, 'proposals0': 18480, 'exhausted': False, 'proposals': 660} | {'pool': 400, 'found': None, 'proposals0': 2640, 'exhausted': False, 'proposals': 660}
  - `S2B:S2-B-L1-01` nc2: {'pool': 400, 'found': None, 'proposals0': 16500, 'exhausted': False, 'proposals': 660} | {'pool': 400, 'found': None, 'proposals0': 0, 'exhausted': False, 'proposals': 660}
  - `S2B:S2-B-L1-05` nc2: {'pool': 400, 'found': None, 'proposals0': 15840, 'exhausted': False, 'proposals': 660} | {'pool': 400, 'found': None, 'proposals0': 0, 'exhausted': False, 'proposals': 660}
  - `S2B:S2-B-L1-06` nc2: {'pool': 400, 'found': None, 'proposals0': 18480, 'exhausted': False, 'proposals': 660} | {'pool': 400, 'found': None, 'proposals0': 0, 'exhausted': False, 'proposals': 660}
| board_after | 724 | 40 | 0 | nc2 |
  - `SM0-D1:SM0-D1-symparity2-T` nc2: {'pool': 400, 'found': None, 'proposals0': 27720, 'exhausted': False, 'proposals': 660} | {'pool': 400, 'found': None, 'proposals0': 0, 'exhausted': False, 'proposals': 660}
  - `SM0-D2:SM0-D2-modk53-C1` nc2: {'pool': 400, 'found': None, 'proposals0': 29040, 'exhausted': False, 'proposals': 660} | {'pool': 400, 'found': None, 'proposals0': 0, 'exhausted': False, 'proposals': 660}
  - `SM0-D2:SM0-D2-modk53-C2` nc2: {'pool': 400, 'found': None, 'proposals0': 31020, 'exhausted': False, 'proposals': 660} | {'pool': 400, 'found': None, 'proposals0': 0, 'exhausted': False, 'proposals': 660}
  - `SM0-D3:SM0-D3-reset5-C2` nc2: {'pool': 400, 'found': None, 'proposals0': 28726, 'exhausted': False, 'proposals': 660} | {'pool': 400, 'found': None, 'proposals0': 0, 'exhausted': False, 'proposals': 660}
  - `SM0-D3:SM0-D3-satreset4-C2` nc2: {'pool': 392, 'found': None, 'proposals0': 26609, 'exhausted': False, 'proposals': 660} | {'pool': 392, 'found': None, 'proposals0': 0, 'exhausted': False, 'proposals': 660}
  - `SM0-D4:SM0-D4-track6-C2` nc2: {'pool': 400, 'found': None, 'proposals0': 26400, 'exhausted': False, 'proposals': 660} | {'pool': 400, 'found': None, 'proposals0': 0, 'exhausted': False, 'proposals': 660}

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

- commit recorded: "a1f43ba6b97d9b571bfffc06a2070256fa85e47d"; native build from this tree and native3 in every worker: yes
- fallbacks: none
