# NATIVE-CORE gate: 2a + 2b + 2c together (rule: GATE.md)

**VERDICT: NO VERDICT (an identity gate failed)**

- single shot: a row for every task, no error: PASS
- single shot: every row of every run equals main, all fields but the clock: PASS
- every run used its own native build and its arm's switches: PASS
- lifelong: every row of every run equals main, all fields but the clock: PASS
- check runs: every compared call gives the same value or error and the same charges: PASS
- check runs: enough calls of every kind compared: PASS
- Gate 0: rows equal over 1 and 8 workers, two hash seeds, reversed order, a cut in the middle, and main: PASS
- no unexplained fallback to Python: PASS
- no unit test fails that passes on main: FAIL
  - no unit test fails that passes on main: {'tests/test_bench.py': ['test_experiment_scripts_that_measure_solves_name_the_language (test_bench.BenchTest.test_experiment_scripts_that_measure_solves_name_the_language)']}, modules missing []

## Wall time (sum over solves, for lifelong also consolidation; medians of three runs)

| profile | main | all three in Rust | less | needed | spread | not slower |
|---|---|---|---|---|---|---|
| single shot | 466.7 s | 288.6 s | **38.1 %** | 10 % | 0.2 % | yes |
| lifelong, today's default | 1665.1 s | 1337.6 s | **19.7 %** | 5 % | 0.3 % | yes |
| lifelong, ONE REI | 1269.2 s | 834.0 s | **34.3 %** | - | 0.4 % | yes |

| all runs | run 1 | run 2 | run 3 |
|---|---|---|---|
| single shot, main | 466.6 | 466.7 | 467.6 |
| single shot, 2a JSON text | 335.8 | 335.4 | 334.8 |
| single shot, 2a + 2b meter | 301.0 | 300.5 | 300.5 |
| single shot, 2a + 2b + 2c, all three | 288.4 | 288.6 | 289.1 |
| lifelong, today's default, main | 1665.3 | 1665.1 | 1662.2 |
| lifelong, today's default, 2a + 2b + 2c, all three | 1337.6 | 1341.9 | 1337.6 |
| lifelong, ONE REI, main | 1269.2 | 1267.1 | 1272.1 |
| lifelong, ONE REI, 2a + 2b + 2c, all three | 834.0 | 834.5 | 832.4 |

Each step in single shot (information only): 2a JSON text: 28.1 % less than main; 2a + 2b meter: 10.4 % less than 2a JSON text; 2a + 2b + 2c, all three: 4.0 % less than 2a + 2b meter.

## Score, for the record (equal in every arm if the gates pass)

- 724 tasks, work 10 s, main: dev592 197 right / 3 wrong, dev83 25 right / 6 wrong, sm55 37 right / 1 wrong; total 259 / 10
- calls compared by the check runs (ONE REI's runner keeps no counts, only differences): {'dump': 190083733, 'dump_left_to_python': 2, 'props': 284881, 'props_left_to_python': 0, 'different': 0, 'calls': 191782635, 'exhausted': 183, 'execute': 31463951, 'run_all': 389344, 'fits': 3723, 'first_fit': 1409}
- unit tests: main 1161 run, 1 modules with failures; new 1196 run, ['engine/tests/test_eh2a1.py', 'tests/test_bench.py'] with failures
