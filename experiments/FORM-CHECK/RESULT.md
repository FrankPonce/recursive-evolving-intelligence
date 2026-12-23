# FORM-CHECK: result (2026-12-22)

**Question.** Do the never-found concepts fail because of their form (a function body her search never builds) or their depth?
Today's single-shot default (main `68c6715`), no solves, one local worker, Python backend. Counts only: programs, bodies and
cases stay with the custodian. Script: `form_check.py`.

## Verdict under the fixed number

> **Annotation (later on 2026-12-22):** the 9 were checked after this was written. **The answer depends on the reading: 8 of 9
> under one, 3 of 9 under the other.** See "Addendum 1" below; the text and the "not checked" column here are the first state.

**Not decided.** The rule (neuro-a, fixed before any count): 6 or more of the 9 short F misses with a body outside the pools
confirms form as a main cause. **None of the 9 was checked:** their programs (written and verified on 2026-12-20) are not in
the build folders the custodian can read, only their counts are. No replacement programs were written.

The second group, the 8 pre-test concepts she missed, was checked in full. It has no threshold of its own and does not
stand in for the 9.

## Counts

| | F short misses (9) | pre-test misses (8) |
|---|---|---|
| program checked is only a witness (nobody's search found it) | not checked | 8 (custodian's witnesses; no shorter verified program is known) |
| **1a. every body in the enumerators' pools:** yes / partly / no | not checked | **0 / 2 / 6** |
| 1b. the same, or built by body induction, deduce, const, decompose, compose or NEURO-C2: yes / partly / no | not checked | 1 / 3 / 4 |
| at least one body outside the pools | not checked | 8 |
| at least one body outside the pools and built by no component | not checked | 7 |
| **2. program level** (lowest / median / highest) | not checked | 9 / 14 / 21 |
| program at level 3 or below | not checked | 0 |
| program's level completed by a 10 s solve | not checked | 0 |
| **3. bodies present and level reached (cause elsewhere)** | not checked | **0** |
| could not be classified | 9 (no program) | 0 |

**Both obstacles are present in all 8**, so this group cannot say which one is the cause. The one "yes" in 1b needs two
bodies that no single component builds: one comes from body induction, the other from deduce or const.

## The 14 bodies of the 8 programs

| | bodies |
|---|---|
| in a pool | 2 (both in the row pools) |
| on single elements, absent: 3 levels deep, cut off by the pool's cap | 1 |
| on single elements, absent: 4 to 20 levels deep, over the pool's limit of 3 | 5 |
| on rows, absent: 3 levels deep | 3 |
| on rows, absent: 6 levels deep, over the limit | 3 |

- **A larger pool of the same kind does not help much.** With the cap at 20,000 instead of 1,500, 1 of the 12 absent bodies
  appears.
- **All 6 absent row bodies read nested rows** (an index or value paired with another pair). Row pools are deduplicated on flat rows of
  numbers, where flattening changes nothing, so bodies that flatten first are dropped as duplicates.
- **What supplying the bodies would do** (arithmetic added after the counts, not a run): if every body cost one level, 4 of
  the 8 programs would sit at level 2, and the other 4 at levels 4 to 12.

## How it was decided in code

- **Pools.** The enumerator takes F only from `self.pools` (`engine/exnihilo/search.py:91`), built by `make_pools_count`
  (`search.py`, 1,500 candidates, at most 3 levels, elements 0 to 99): 107 entries for number inputs over two signatures, **none** for list
  inputs. decompose-v1 adds row pools (`engine/exnihilo/typed.py:71`, merged at `engine/exnihilo/reasoning.py:149`).
- **"In the pools" is by behavior,** not by text: some pool entry gives the body's output on every row the body receives on
  64 inputs of the concept (ASK1-PRETEST's case set 0).
- **"Built"** is generous. Each component got the body's step alone (its argument's values and its result) on the 64 cases,
  with 10 s of work, and had to be right on all of them. In a solve she never sees that step separately. compose1's and NEURO-C2's fixed
  row bodies were compared by behavior on the same rows, so a match there does not mean compose1 could place the body.
- **Level.** The cost rule of `search.py:_gen`: input 0, an operator 1 plus its arguments, a higher-order call 1 plus body plus
  argument. A constant counts at its cheapest digit-built form; a pooled body at its pool level.
- **Levels completed.** Both enumerators ran on 8 cases of each concept under the work meter. Level 2 completes after 3.9 to
  4.6 s (bidir's) and 4.2 to 5.0 s (decompose's) of work. **Level 3 did not complete in any of the 16 runs even with the whole 10 s**; in a
  solve these stages get about 2 s and 1.4 s.
- **Controls.** Five planted generic programs (in the pool, constant outside it, row pool, zip body, built by nothing) gave the
  expected answers.

## Limits

- **A "no" holds only for the program checked.** An equivalent program with other bodies may exist. One case is known: the
  acquired concept H09, checked the same way, also has a body outside the pools and level 13, yet she found another program for it.
- The 8 are custodian-written witnesses, so their levels are upper bounds.
- Corrected before the final run: components first had to generalize from 32 cases to 32 unseen ones. A control showed that
  this fails a body whose constant the cases leave open. The first run also left out decompose's own number pool.
- Development material (S0 to S3, written by same-vendor model subagents).

**To finish:** the 9 F programs in a place the custodian may read, plus their inputs. The script then needs only a loader for them.

## Addendum 1: the 9 short F misses

**Run.** `form_check_f.py`, committed (`19ffad6`) before it read anything and tested on made-up programs only. It read the
protected program file and its id key by path, once. Nobody opened them, and it stored totals only (`f_counts.json`). The
same 9 were selected by rule: never held, reached by nothing, verified again here, 6 to 11 nodes. Both readings below were
fixed in the runner's header before the run.

**Verdict: depends on the reading.** The frozen number is 6 of 9.

| reading | concepts of 9 | against 6 |
|---|---|---|
| narrow: a body is outside the enumerators' pools | **8** | form confirmed |
| wide: that body is also built by no component (induction, deduce, const, decompose, compose, NEURO-C2) | **3** | not confirmed |

The question as posed counted a body that induction, const or compose would build as present, which is the wide reading.

| | 9 short F misses |
|---|---|
| program checked is only a witness | 9 (a blind classifier's; 0 differ from the reference on fresh inputs) |
| 1a. every body in the pools: yes / partly / no | 0 / 0 / 8, and 1 program has no body |
| 1b. in the pools or built: yes / partly / no | 5 / 0 / 3, and 1 without a body |
| 2. program level (lowest / median / highest) | 4 / 7 / 13 |
| program at level 3 or below | 0 |
| level completed by a 10 s solve (level 2 is, in all 9) | 0 |
| 3. bodies present and level reached | 0 |
| could not be classified | 0 |

- **Her pools hold none of the 9 bodies** in the 8 programs that have one (4 on elements, 5 on rows); all are over 3 levels deep, the pools' limit.
- **For 5 of the 9, a component builds every body when handed that step alone,** yet no search found the concept. There the
  missing thing is not the body itself but reaching the step where it applies, or trying it there.
- **Depth is present in all 9.** Even if every body cost one level, 3 of 9 would come down to level 2 (median 3).
- **Together with the 8 pre-test misses:** a body outside the pools in 16 of 17, built by nothing in 10 of 17, level reached in 0 of
  17. The two groups are different material and the sum has no rule.

"Built" is generous (the step is isolated, 10 s each, 64 cases), so 3 of 9 is a lower bound on form. "Outside the pools"
ignores the components, so 8 of 9 is an upper bound.

## Addendum 2: ORACLE-2 by composition shape (a separate count)

**Question (main session):** with her own concepts supplied, how many composed tasks are solved, chains against non-chains?
From ORACLE-2's existing rows (arm D, dev592, work 10 s); no new run. `oracle2_shapes.py`, totals in `oracle2_shapes.json`.

| composed tasks | attempted | solved with concepts (D) | solved without (A) |
|---|---|---|---|
| **chains** | 232 | **195 (84 %)** | 7 |
| of which 2 / 3 or more concept applications | 100 / 132 | 100 / 95 | 7 / 0 |
| **non-chains** | 88 | **56 (64 %)** | 2 |
| of which 2 / 3 or more concept applications | 60 / 28 | 41 / 15 | 2 / 0 |
| all composed | 320 | 251 (78 %) | 9 |

- **Shape comes from the authors' task code,** not from her program: a chain applies concepts one inside the other to the
  bare input (ORACLE-1's rule, with simple assignments inlined). 86 of the 88 non-chains combine separate branches.
- **Cross-check:** with the 272 tasks that apply no concept or one (232 solved in D), the totals are ORACLE-2's 483 (D) and 183 (A).
- **Against ORACLE-1** (`ORACLE-1-factorial/RESULT.md`: chains 139 of 167, non-chains 3 of 31): non-chains are no longer
  nearly unsolved. The families, the levels and the solver all differ, so the gain cannot be credited to one mechanism.
