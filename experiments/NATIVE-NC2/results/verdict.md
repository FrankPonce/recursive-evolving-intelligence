- **NEURO-C2 ran on 361 of 724 tasks and proposed programs on 357**; it found 2 programs
- check run: 2816 runs of the stage enumerators compared ({'compose1': 1047, 'neuro_c2': 361} of them kept programs), 0 ended by the allowance; 361 NEURO-C2 searches, 23695 propose calls, 236950 tuples

| arm | wall s in solves, runs 1 / 2 / 3 | median |
|---|---|---|
| P: both Python | 1683.2 / 1672.8 / 1687.4 | 1683.2 |
| A: Rust stage pools | 1325.6 / 1338.5 / 1331.9 | 1331.9 |
| B: and Rust arithmetic | 947.1 / 954.1 / 951.5 | 951.5 |

- gate 1b, every task has a row in every run, no error rows, one accounting label: PASS
- gate 1b, rows, charged units and NEURO-C2 records equal in every run and in the check run: PASS
- gate 1b, lifelong rows equal: PASS
- gate 1b, every pool run compared: programs, levels, order, values, trials, table, charges: PASS
- gate 1b, no unit test fails that passes in the arm before: FAIL

**VERDICT 1b, stage pools: NO VERDICT (a gate failed).** A against P: 20.9 % less wall time (needed 3 %).

- gate 3a, every task has a row in every run, no error rows, one accounting label: PASS
- gate 3a, rows, charged units and NEURO-C2 records equal in every run and in the check run: PASS
- gate 3a, lifelong rows equal: PASS
- gate 3a, every propose call compared: tuples, score calls, generator: PASS
- gate 3a, at least 300 tasks reached NEURO-C2: PASS
- gate 3a, no unit test fails that passes in the arm before: PASS

**VERDICT 3a, NEURO-C2 arithmetic: ADOPT.** B against A: 28.6 % less wall time (needed 3 %).

- 1b, stage pools: tests {'tests/test_const_compose.py': ['test_compose_complement (test_const_compose.StageTest.test_compose_complement)', 'test_partial_route (test_const_compose.PartialTest.test_partial_route)', 'test_ranker_orders_remainder_only (test_const_compose.RankerHookTest.test_ranker_orders_remainder_only)']}
B against P: 43.5 % less wall time.
