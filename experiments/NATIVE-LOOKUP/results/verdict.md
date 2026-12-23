| arm | wall s, sum over the tasks, runs 1 / 2 / 3 | median | CPU s |
|---|---|---|---|
| BASE | 1014.6 / 971.8 / 971.3 | 971.8 | 1014.6 / 971.7 / 971.2 |
| NEW | 884.5 / 860.5 / 846.7 | 860.5 | 884.5 / 860.5 / 846.7 |

Median wall time: 11.4 % less (needed 3 %).
Debug mode: 31470471 fast answers compared, 483096 rebuilt after a change, 86627 on plain tables (processes that wrote their counts).
Unit suites: BASE 990 tests, NEW 998; failing in both: ['engine/tests/test_eh2a1.py', 'tests/test_eden1.py', 'tests/test_eden3d.py', 'tests/test_liquid.py', 'tests/test_paper_sources.py', 'tests/test_trace_report.py']

- gate, every task has a row in all six runs, no error rows: PASS
- gate, all six runs have the same rows and accounting label: PASS
- gate, every work counter of every task is the same: PASS
- gate, one lifelong stream has the same rows: PASS
- gate, no unit test fails that passes at the base: PASS
- gate, no table changed without a version (debug mode): PASS

**VERDICT: ADOPT**
