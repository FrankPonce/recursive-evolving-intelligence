# FILTER-1b: replay of the argument lookup, and of a repeated backward join. Frozen before any reporting run

Replaces `experiments/FILTER-1` (33dfe62, never run) after Amendments 1, 2 and 3 of the brief. Base: main ee8d0e9. One iteration.

**What was known when the bars were set.** No reporting run of any arm. Local smokes on 4, 10 and 48 development tasks existed
(`SMOKE.md`). Amendment 3's author had not seen their numbers; I had, when I wrote this plan. Every task seen in a local smoke is listed by
content hash in `smoke_tasks.json` (96 tasks, 21 of them among the 724 by the local files). The verdict is given twice, on all tasks and
without the smoke tasks. **The run on all tasks decides**; a different verdict without them is printed as a warning.

**Material.** The 724 development tasks (dev592, dev83, SM55), work 10 s, single-shot profile, Python reference backend. Each task is
solved normally while its enumerators are recorded; everything below is replayed afterwards (`replay.py`). The solver is not changed.
What REI already has: `EXISTING.md`.

## Question 1, FILTER

A *failed search* is any recorded enumerator in a task that ends without a hidden-valid answer.

| FILTER GO: (A or B) and C | bound |
|---|---|
| A: failed searches with one more level decided at the same charged work | at least 25 % |
| B: charged work to decide the same levels, today over lookup, geometric mean over failed searches | at least 5 |
| C: true ingredients lost by the exact lookup | 0 in last levels (at least 1000 checked) and 0 in the solutions of solved tasks |

A and B count the lookup at **three times** its price, because the price is a model. Its plain price is reported next to it.

**A level, per strategy.** A level is the enumerator's own cost of a program: 1 per operator, 1 per macro, and for a higher-order
operator 1 plus the operators of its body.

| search | levels | last level | can it pass? |
|---|---|---|---|
| bidir | operators; starts at 1 | that of the continuation after the backward pass. The forward part feeds that pass, and the continuation starts its unfinished level again, so only the continuation's work counts | yes, if the continuation ran |
| macfac-v1 | operators, macros cost 1 | where its candidate budget ends | yes |
| conceptgraph-v1 | operators cost 1 if the activated concepts use them, else 2; a level is cost, not size | the same | yes |
| decompose-v1, forward part | operators, ill-fitting value kinds skipped | where its share ends | only if 400 subprograms existed below that level; otherwise its decomposition reads the level |
| COMPOSE-1 | operators | where its share ends | no: its own lookup reads the pool |
| any other search | operators | the same | no: not shown to be safe |

- *Decided*: every combination of the level, all operators, compared with the target. No program of that depth gives the target. This does
  **not** put the level's values in the pool, so it is less than enumerating the level.
- *One more level (A)*: the search's unfinished last level is decided for no more than the search spent on its part of that level,
  the lookups of all earlier levels included.
- *Same levels (B)*: over the levels the search completed, enumerating all of them, divided by enumerating all but the deepest (the lookup
  needs those values) plus the lookups of every one of them.
- *No unfinished level*: a search that finished its last level itself stays in the denominator and does not pass A. A search that completed no
  level has factor 1 in B. Searches that cannot pass stay in both counts, as "no" in A and as factor 1 in B. Unsolved tasks in which no search
  generated a candidate have nothing to replay; their number is reported.

**Solved tasks.** The operator calls inside each valid solution are true pieces. For every call that a recorded search could have built (its
arguments, or equal values, are in that search's pool), the lookup for the call's own values must return it. Calls that no search could have built
are counted, not tested: many solutions come from deduce, constants or state-machine hypotheses. A lookup stopped at 2 s of work is reported.

**Reach signal, not part of the GO.** May the work of the last level have bought a valid answer in a task without one? Below 5 tasks the
build is unlikely to pass its own +5. Version 1 had this as a bar; Amendment 3 defines the GO without it, so it is reported beside the
verdict, and I recommend reading a GO without it as a reason to look before building.

- *Price* (work rates): value index 7.5 us per entry and example; one test = 2 us + its node visits + 54 us / number of examples; 0.75 us
  per member moved or result remembered; each survivor pays the full price of a candidate.
- *True ingredients*: every candidate really run in the last level whose behavior is the wanted one: the task's target, and up to two
  behaviors that level really found, each looked up as if it were the target.
- *Reach*: first the whole last level by lookup, cheapest operator first (step "A" in the rows); then (step "B") the first half of that level's enumeration and a lookup
  one level deeper over it. Both steps together may spend only what the level cost.

**Cards arm** (`experiments/SMALL-GUIDE/cards.py`, unchanged; slot facts, image facts and the joint rule). Cards are observed facts, so
they only defer: allowed combinations run first, deferred ones after them, all at the level's mean candidate price; one relation on one
example costs 0.75 us; mining is not charged. A card that only defers cannot complete a level for less work, because the deferred candidates
still have to run. Bars A and B are therefore out of its reach by construction. It is reported on what it can do: work until the first true
ingredient compared with today's order (and with the exact lookup on the same targets), and every true ingredient it defers.
Higher-order operators, macros and three-argument operators have no card and are never deferred.

**Growth g** is reported: candidates of each completed level over the one before, and the whole last level over the last completed one.
Work saved is reported, not judged. No inexact filter deletes anything.

Not run as arms: "length only" is contained in the cards. The exact element-body index is replaced by the lookup's own sharing: a body is
charged once per distinct element, then remembered, which also covers elements outside 0..99.

## Question 2, REJOIN: does repeating bidir's backward join find more?

Today the join runs once, after the first 20 % of bidir's work. The replay repeats it when 40, 60, 80 and 100 % of the stage's work is
spent. Each join scans only new entries against the whole table, and keeps the partner every earlier entry still misses as an open request,
so all pairs with at least one new value are covered and old pairs are not scanned again. All joins and stored requests are charged and
**taken from the continuation's enumeration**, so the total work is the same. It runs without the image guard and length index.

A task is *gained* if it has no answer today and the re-join gives a program that fits the visible cases. Tasks that COMPOSE-1 or another
stage solves have an answer, so they never count; the fits of the re-join in tasks that COMPOSE-1 answers are listed separately. A task is *lost* if it is valid today and the re-join returns a wrong fit earlier, or
pushes bidir's own answer out of the budget.

| REJOIN GO needs both | bound |
|---|---|
| tasks gained | at least 5 |
| solved tasks lost | 0 |

Hidden-valid gains are reported next to it. The rest of the pipeline is not rerun: the count is an estimate for the build's final test.

## Verdict

The two questions are judged separately and become separate switches. A run with a failed task, a missing row or a failed unit gate is
invalid. NO GO: stop and report. GO: a build plan of its own, frozen before its results, with the brief's final test (724 tasks at work
10 s against 243 valid / 9 wrong: hidden-valid at least +5, no set down more than 2, wrong fits at most +2, lifelong not lower).
