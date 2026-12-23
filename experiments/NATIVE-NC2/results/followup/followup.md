# NATIVE-NC2 follow-up gate

- **NEURO-C2 ran on 361 of 724 tasks and proposed programs on 357**; it found 2 programs
- check run: 2816 runs of the stage enumerators compared ({'compose1': 1047, 'neuro_c2': 361} of them kept programs), 0 ended by the allowance; 361 NEURO-C2 searches, 23695 propose calls, 236950 tuples

- gate 1b, every task has a row in every run, no error rows, one accounting label: PASS
- gate 1b, rows, charged units and NEURO-C2 records equal in every run and in the check run: PASS
- gate 1b, lifelong rows equal: PASS
- gate 1b, every pool run compared: programs, levels, order, values, trials, table, charges: PASS

**1b, stage pools: identical PASS**

- gate 3a, every task has a row in every run, no error rows, one accounting label: PASS
- gate 3a, rows, charged units and NEURO-C2 records equal in every run and in the check run: PASS
- gate 3a, lifelong rows equal: PASS
- gate 3a, every propose call compared: tuples, score calls, generator: PASS
- gate 3a, at least 300 tasks reached NEURO-C2: PASS

**3a, NEURO-C2 arithmetic: identical PASS**


- suite P: 173 modules, 1091 tests, failing: engine/tests/test_eh2a1.py, tests/test_eden1.py, tests/test_eden3d.py, tests/test_guide2b.py, tests/test_guide2b_kernel.py, tests/test_liquid.py, tests/test_paper_sources.py, tests/test_small_guide_arms.py, tests/test_split_overlap.py
- suite A: 173 modules, 1091 tests, failing: engine/tests/test_eh2a1.py, tests/test_eden1.py, tests/test_eden3d.py, tests/test_guide2b.py, tests/test_guide2b_kernel.py, tests/test_liquid.py, tests/test_paper_sources.py, tests/test_small_guide_arms.py, tests/test_split_overlap.py
- suite B: 173 modules, 1091 tests, failing: engine/tests/test_eh2a1.py, tests/test_eden1.py, tests/test_eden3d.py, tests/test_guide2b.py, tests/test_guide2b_kernel.py, tests/test_liquid.py, tests/test_paper_sources.py, tests/test_small_guide_arms.py, tests/test_split_overlap.py

- gate, identity gates of 1b and 3a: PASS
- gate, at least 2000 enumerator runs compared: PASS
- gate, the same test modules in all arms: PASS
- gate, no test fails in A or B that passes in P: PASS
- gate, test_const_compose and test_stage_pools pass completely in every arm: PASS

**FOLLOW-UP GATE: PASS**
