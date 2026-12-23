| profile | builder | wall s in solves, runs 1 / 2 / 3 | median |
|---|---|---|---|
| single shot | python | 867.4 / 868.6 / 867.6 | 867.6 |
| single shot | native | 857.7 / 855.4 / 854.4 | 855.4 |
| lifelong | python | 1204.5 / 1204.2 / 1197.8 | 1204.2 |
| lifelong | native | 947.6 / 972.2 / 974.6 | 972.2 |

Median wall time saved: lifelong 19.3 % (needed 3 %), single shot 1.4 % (at most 1 % slower).

- check run, ss: 57 builds, 21 operator sets, {'same': 57}; 13.2 s in Python, 1.3 s in Rust
- check run, life: 909 builds, 909 operator sets, {'same': 909}; 290.3 s in Python, 69.6 s in Rust

- gate, every task has a row in all seven runs, no error rows: PASS
- gate, the seven runs have the same rows, charged units and accounting label: PASS
- gate, the lifelong stream has the same rows in all seven runs: PASS
- gate, every pool build of the check runs is equal: programs, levels, order: PASS
- gate, no unit test fails that passes with the Python builder: PASS

**VERDICT: ADOPT**
