# Local smoke runs before the freeze (development tasks; not a result)

Laptop, one worker, tasks from `experiments/SM-0/dev` and the SM-1 development streams, work 10 s.

| run | saved of enumeration (three times the price) | lost | reached valid | note |
|---|---|---|---|---|
| 4 tasks | 58.5 % (not computed) | 0 of 23 | 0 of 1 unsolved | debugging |
| 48 tasks | 51.5 % (46.6 %) | 0 of 332 | 0 of 15 unsolved | 4.2 s real time per task |

- The three bounds and the factor 3 were written before the 48-task result was read. After it, only reporting was added: how much of
  each level the reach step could afford (the whole last level in 51 of 53 searches of unsolved tasks, the level after it in 36 of 53).
- These tasks are mostly state machines, so 0 reached says little about the rest of the 724.
- The reach step is tested to find an answer that exists, in the same level and one level deeper (`tests/test_filter1.py`).
- The last level usually ends inside the unary operators: searches stop before most binary and all higher-order combinations of it.
