# Local smokes before the freeze (development tasks; not a result)

Laptop, one worker, tasks from `experiments/SM-0/dev` and the SM-1 development streams, work 10 s. They are mostly state machines, so 0
reached or gained says little about the rest of the 724.

| | FILTER-1, 4 tasks | FILTER-1, 48 tasks | FILTER-1b, the same 48 tasks |
|---|---|---|---|
| enumeration work saved (three times the price) | 58.5 % (-) | 51.5 % (46.6 %) | 51.5 % |
| A: one more level decided, at 3 times the price (at its price) | - | - | 57.5 % (63.8 %) of 80 |
| B: less work for the same levels, at 3 times the price (at its price) | - | - | 3.29 (5.26) |
| B, only searches that can pass | - | - | 6.04 (12.27) |
| C: true ingredients lost | 0 of 23 | 0 of 332 | 0 of 332, and 0 of 6 testable calls in 33 solutions (454 calls) |
| reach signal: unsolved tasks reached | 0 of 1 | 0 of 15 | 0 of 15 |
| cards: true ingredients deferred | - | - | 1 of 337 (a chain of `delta`) |
| work until the first true ingredient, today over arm | - | - | cards 0.84 (worse than today), exact lookup 11.0 |
| REJOIN: tasks gained / lost | - | - | 0 / 0 in 39 stages, joins 6.5 % of the continuation (median) |
| growth g | - | - | 22.8 from level 1 to 2; 16.7 from the last completed level to the next |

- A 10-task run checked the new arms for errors. The Verda script was run on 48 stand-in tasks at 2 s; its numbers mean nothing, but its tasks
  are in `smoke_tasks.json` too.
- Changed after a smoke: how much work the last re-join reserves (it was cut short in 18, then 14 of 39 stages; now 0), and a search
  that finished its last level no longer passes A.
- Not changed after a smoke: any bound. The factor 3 is from before the 48-task run; it makes B fail in the smoke, where the plain price passes.
- Tests (`tests/test_filter1b.py`): the lookup equals brute force; the reach step and the re-join find planted answers; a lookup that loses pieces is caught.
