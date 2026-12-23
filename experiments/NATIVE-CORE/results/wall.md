# 10 real seconds per task, one worker per physical core (descriptive, no verdict)

| arm, run | dev592 | dev83 | sm55 | total right / wrong | wall s | solves over the time by 5 % | longest |
|---|---|---|---|---|---|---|---|
| main, 1 | 209 / 6 | 31 / 11 | 42 / 0 | **282 / 17** | 5137 | 0 | 10.2 s |
| main, 2 | 209 / 6 | 31 / 11 | 42 / 0 | **282 / 17** | 5135 | 0 | 10.1 s |
| new, Python pools under real time, 1 | 213 / 5 | 31 / 11 | 42 / 0 | **286 / 16** | 4861 | 0 | 10.0 s |
| new, Rust pools under real time, 1 | 215 / 5 | 31 / 8 | 41 / 1 | **287 / 14** | 5150 | 3 | 11.8 s |
| new, Rust pools under real time, 2 | 213 / 5 | 31 / 7 | 42 / 0 | **286 / 12** | 5146 | 8 | 12.9 s |

Rows with an error: M1: 0, M2: 0, N1: 0, W1: 0, W2: 0

| answered by | main, 1 | main, 2 | new, Python pools under real time, 1 | new, Rust pools under real time, 1 | new, Rust pools under real time, 2 |
|---|---|---|---|---|---|
| bidir | 23 | 22 | 21 | 21 | 20 |
| compose1 | 126 | 126 | 118 | 137 | 137 |
| conceptgraph-v1 | 4 | 5 | 4 | 5 | 5 |
| const1 | 43 | 43 | 44 | 33 | 32 |
| decompose-v1 | 5 | 5 | 3 | 3 | 5 |
| deduce | 61 | 61 | 72 | 65 | 66 |
| macfac-v1 | 5 | 5 | 5 | 5 | 5 |
| multihyp:bidir | 3 | 3 | 3 | 3 | 2 |
| multihyp:compose1 | 5 | 5 | 6 | 1 | 0 |
| multihyp:decompose-v1 | 3 | 3 | 3 | 3 | 2 |
| multihyp:deduce | 25 | 25 | 27 | 27 | 27 |
| neuro_c2 | 1 | 1 | 1 | 3 | 2 |

- right in both runs of new with Rust pools, in neither of main: ['S0A:S0-A-L1-06', 'S0A:S0-A-L2-19', 'S1A:S1-A-L1-02', 'S1A:S1-A-L1-07', 'S1B:S1-B-C-06', 'S3A:S3-A-L1-02', 'list_functions/c002', 'list_functions/c070']
- right in both runs of main, in neither of new with Rust pools: ['S0B:S0-B-L2-14', 'list_functions/c179']
- two runs of main differ in 0 tasks, two of new in 5

- wrong in both runs of new with Rust pools, in neither of main: []
- wrong in both runs of main, in neither of new with Rust pools: ['S1B:S1-B-C-06', 'list_functions/c002', 'list_functions/c056', 'list_functions/c070']
- two runs of main differ in 0 tasks, two of new in 2

The case of job nc21, S0B:S0-B-C-06: main 1: right, 8.826 s, main 2: right, 8.903 s, new, Python pools under real time 1: right, 8.498 s, new, Rust pools under real time 1: right, 9.85 s, new, Rust pools under real time 2: right, 9.775 s

COMPOSE-1 and NEURO-C2 alone, made-up tasks (`stage_times.py`):

- rei.compose1 sum, Python pools: 6.75 of 10 s, solved, 202826 programs
- rei.compose1 sum, Rust pools: 5.88 of 10 s, solved, 575722 programs
- rei.compose1 max, Python pools: 7.57 of 10 s, solved, 210826 programs
- rei.compose1 max, Rust pools: 6.36 of 10 s, solved, 575722 programs
- rei.compose1 mod, Python pools: 9.5 of 10 s, not solved, 211018 programs
- rei.compose1 mod, Rust pools: 9.4 of 10 s, not solved, 575722 programs
- rei.compose1 twice, Python pools: 8.66 of 10 s, not solved, 210762 programs
- rei.compose1 twice, Rust pools: 6.11 of 10 s, not solved, 575722 programs
- rei.neuro_c2 sum, Python pools: 3.47 of 10 s, solved, 139592 programs
- rei.neuro_c2 sum, Rust pools: 5.42 of 10 s, solved, 575722 programs
- rei.neuro_c2 max, Python pools: 3.31 of 10 s, solved, 142792 programs
- rei.neuro_c2 max, Rust pools: 6.25 of 10 s, solved, 568362 programs
- rei.neuro_c2 mod, Python pools: 3.32 of 10 s, not solved, 142408 programs
- rei.neuro_c2 mod, Rust pools: 6.41 of 10 s, not solved, 556458 programs
- rei.neuro_c2 twice, Python pools: 3.33 of 10 s, not solved, 145544 programs
- rei.neuro_c2 twice, Rust pools: 6.38 of 10 s, not solved, 553450 programs
