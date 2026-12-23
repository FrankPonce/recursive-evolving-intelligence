# WHY-MISSED: two later uses (planned, not built)

Asked for by the main session on 2026-12-22. Nothing here is built before the first run works. Sources: committed counts, plans and code; no task,
solution or family file was opened.

## 1. Failures nothing explains yet

**The 37 failed dev592 controls.** ORACLE-2 did not test them. `split_counts.json` lists them as "no concepts", so its arm D supplied nothing. "Supplied
concepts opened 0 of 37" therefore says nothing about what they lack.

| set | solutions | who may read them |
|---|---|---|
| 37 dev592 controls | A record for each is in the authors' family files (`data/oracle2/families`, staged outside git). Whether each record holds code is not in the committed records; the first run shows it, as the count of "no steps: no reference solution" | custodian run only; counts leave it |
| dev83, 61 list-functions tasks | Learned programs for the 250 public tasks are published (Rule et al.; `docs/DATA.md` on main ee1abff) | custodian run only. Other sessions may not open that repository, tasks 001 and 194 are already exposed, and the source also covers the 200 untouched tasks, so only the 61 may be extracted |
| dev83, 10 MBPP+ and 1 HumanEval+ | EvalPlus publishes a reference solution per task (general knowledge, not checked here; our loader keeps only inputs and outputs) | public, but custodian only, so that no builder tunes to them |
| dev83, 5 LiveCodeBench | none that I know of in the dataset; one would have to be written and checked on the cases | a custodian author |

The four dev83 rows are the 77 tasks of `experiments/EXT-3/PILOT_RESULT.md`; how the 52 unsolved split over them was not looked up. dev83 also shaped TEACH's families, so results on it are descriptive.

**What the tool needs.** These solutions have no named concepts, so today a control gets one step, its whole output. That can show f, c or b, but hardly a.
To be useful, the custodian supplies each solution as intermediate values (one per statement) or as a program in her language. For a single step, the value is mostly
the witness check: is any correct program inside her vocabulary, and at what level?

**Order.** The controls first: the first run already includes them. Then the 61 list-functions tasks, if the main session names a custodian.

## 2. Learned entries offered but unused

ONE REI: 184 stored, 154 offered at least once, 21 used, so at least 133 offered and never used.

**Cause d cannot apply to an offered entry:** d means "owned, not offered". It can apply to the 30 never offered, and the run records why (not eligible, an equal
entry was offered, demoted, cut by the cap). For an offered, unused entry there are three cases:

| case | decided by |
|---|---|
| not needed: it equals no concept of that task | custodian comparison on the values the task applies the concept to. Not a failure; it only costs search |
| needed, and all else it joins was produced | **e**: never combined |
| needed, but another piece was missing | that piece's own cause; the entry is not to blame |

**The first run already gives** the failed level-2 and level-3 tasks whose needed entry was "offered, not used", and e as a cause of the first missed step. **It does not give**
the split of the 133 entries themselves. That needs one more count per learner: for each entry, whether it ever equalled a needed concept of a task it was offered on. It is a
small addition to `learn.py`, with no change to solving.
