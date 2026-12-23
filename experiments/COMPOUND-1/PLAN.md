# COMPOUND-1: does what REI learned make the next learning and solving easier?

**Status: FROZEN 2026-12-23** with the commit that adds this line. Not run. Approved by the main session (section 11). The only REI runs so far are the screens of batch A (section 6) and a smoke run on made-up domains. **REI has not run on any batch B concept or task of this material.** Development evidence (same-vendor author). No solver change.

**The claim under test, no wider:** when later material builds on earlier material, does earlier learning help? **How often ordinary material does that was measured separately: 36 %** (70 of 192 later functions called an earlier one when the author was
not asked for it). Any result is quoted with that number, as development evidence from one vendor's models.

**The owner's question:** is she at the point where she can actually learn? With step-by-step lessons she acquires 33 of 80 fresh concepts, 9 without, none wrong (LESSONS-3). Whether a learned piece ever helps **later** has not been
tested.

**Short answer on the design**
- It can be tested cheaply: about 55 minutes on 8 vCPU. Material is the bottleneck: **25 domains, at least 24** (section 6).
- A win of "taught A, then B" over "taught B only" is **partly built in**. So every win is sorted by where the earlier piece was used, and a second lesson, which teaches A again inside B, shows whether having learned A beats simply being
  taught more.
- Batch A must be easy: at most 4 asked steps. With the chosen procedure she acquires 64 % of such concepts, 31 % with 5 to 8 steps (18 of 58) and 7 % above (2 of 28), each time among concepts a fresh REI misses (section 6).

## 1. One domain

Batch A: 3 basic concepts, or 2 where a domain cannot supply 3. Batch B: 4 later ones, 3 of which use an A concept and 1 of which does not; in a domain with 2 A concepts, 2 uses are enough if the chapter offers no third. **In about 5 of 25 domains batch B is 3 concepts that all use A,** because no other concept there qualifies (version 5). 10 fresh tasks: 6 from A and B concepts, 2 from A only, 2 controls. One blind author writes chapter 1.
A second one sees the chosen A concepts and writes later exercises, most of them building on these, without knowing why (`CUSTODIAN-BRIEF.md`).

**Phases.** (1) Each A concept is taught to a fresh REI; the domain's kept pieces are pooled, right or wrong. (2) Each B concept is taught to a REI that holds only the arm's A pieces. (3) Each task is solved by a REI that holds the arm's A
and B pieces. Every lesson and task has its own process, so B concepts do not help each other and order plays no role.

## 2. Arms

**Learning batch B.** Same lessons, steps, cases and allowance (10 s a step, 5 s relearn, LESSONS-2's gate) in every arm.

| arm | she holds | lesson | role |
|---|---|---|---|
| **SAME** | her pieces from this domain's batch A | short | the question |
| **NONE** | nothing | short | baseline |
| **OTHER** | her pieces from another domain's batch A | short | placebo for size and clutter |
| HANDED | this domain's A concepts, given exactly | short | ceiling: what if all of A had been learned |
| NONE-FULL | nothing | full | is teaching A again just as good? |
| SAME-FULL | as SAME | full | does A still add something then? |

**The placebo's size.** After phase 1 and before any B result, domains are sorted by number of kept pieces and neighbors swap. So OTHER holds about as many pieces as SAME, not merely as many lessons.

**Solving the tasks.** 10 s, no lesson.

| arm | A pieces | B pieces learned in arm | offer |
|---|---|---|---|
| **SAME, NONE, OTHER** | as above | the same arm | picker |
| JOINED | this domain | NONE | picker |
| PERFECT | this domain | SAME | the task's own concepts first, then the picker |
| HANDED | given | HANDED | picker |
| NOTHING | none | none | none |

JOINED splits the gain: JOINED against NONE is the worth of still having A; SAME against JOINED is the worth of having learned B **after** A. PERFECT costs little (240 solves) and shows what the picker loses; its labels are for measuring only.

## 3. The lesson: by values, never by name

A lesson only ever shows examples: inputs and outputs of a step. It should stay so for steps that need an A concept.
- **By name** would tell her which piece to use, which is most of what is tested, and the lesson could not be given to NONE.
- **By values**, she has to notice that something she kept already does this. Every arm can be given the same lesson.

Two cuts of the same author's program:

| | what is asked when B uses A |
|---|---|
| **short** | A's result is one step, shown as examples. A's inner steps are left out: the teacher assumes the prerequisite |
| **full** | A's inner steps are taught again on the way |

**Why short is the main one.** With the full lesson, NONE is taught A inside B, at the same step budget as in phase 1, so she fails or succeeds on mostly the same steps. The expected gain is near zero even if she uses what she knows
perfectly. The short lesson is where prior learning can matter.

**What short builds in.** NONE gets a hard question that SAME may answer with one call. In LESSONS-2, asking a concept directly worked 0 of 40 times, in LESSONS-3 9 of 80; batch A leaves out the ones that work. So SAME above NONE shows that a piece was **kept, found among others by its behavior,
and used**. It does not show that she learns better in general. The next section keeps these apart.

## 4. What a win means: headline readings

**These stand next to the verdict, not below it.** With most B concepts built on A by request, a YES alone says little.

**Reading 1: does earlier learning beat teaching A again?** SAME against NONE-FULL over domains.

| reading | condition |
|---|---|
| BEYOND TEACHING | SAME has the higher net score, p < 0.05 |
| NOT SHOWN TO BE MORE THAN TEACHING | SAME has the higher net score, p does not pass |
| REPLACES TEACHING AT MOST | SAME's net score is not higher |

**Reading 2: was the use arranged?** Reported for every B concept that SAME acquires and NONE does not:

| class | meaning |
|---|---|
| only where the lesson asked for an A concept | the built-in route: a piece of A concept a, used at a step that contains a or lies inside it |
| an earlier piece elsewhere | she used it at a step where the lesson did not ask for it: transfer nobody arranged |
| no earlier piece in the program | not explained by A; chance or a changed search |

And across arms:
- **How many of these wins NONE-FULL also gets.** There, earlier learning replaced teaching; it did not open anything new.
- **Work:** SAME against NONE-FULL. If the counts are equal and the work is lower, prior learning saved lesson time.
- **B concepts that use no A concept** are an inner control. SAME should not gain there, and a loss there is clutter. This comparison (`batch_b_by_use`) leaves out the domains that have no such concept, for both of its sides.
- **Known functions:** results are also given without concepts that equal an earlier set's or the textbook's function, and without what builds on them. Such a match gives her nothing, since she starts empty, but the lesson procedure was developed on
  some of those sets.

## 5. Which pieces are offered: the picker

**TEXTBOOK-1's PICK6 rule** (`picker.py`): it ranks each piece by what it does to the visible inputs, also after one cheap step, and offers at most 6. Evidence: +37 on the 724, against -1 when all 50 functions were offered. Stage A of PIECE-PICKER
found no simple order by past use that works. It uses no training and no labels, and its work is charged.

- In a lesson it chooses only among **earlier** pieces. The lesson's own pieces are offered as in LESSONS-2. If the answer to a step is simply an earlier piece, that piece is used on; no copy is kept.
- It judges pieces on a whole list of integers only. At steps inside a loop body it offers nothing.
- Its evidence is for textbook functions, on dev592 almost alone (+1 and -1 on the two other sets). Many kept pieces are small inner steps, which it has never been tested on.
- **TEXTBOOK-2 confirmed it** on 1,184 spent tasks: 355 right / 29 wrong against 312 / 16, placebo -15 (figures from the main session). Wrong answers rose, and here each costs 2 points.
- **Why not MIXED,** which scored +155 in PERFECT-OFFER (`experiments/PERFECT-OFFER/RESULT.md` on `claude/piece-picker`)? It uses no knowledge of the answer either. But half of its places follow today's order by past use, and here no piece has a past.
  Its other half, likeness to the visible outputs, is already part of PICK6's score, and MIXED's scoring is not charged.

## 6. Unit and number of domains

**The unit is the domain.** Its concepts share an author, a topic and the A pieces, so counting concepts would overstate the certainty. A domain is up if SAME's score is above the other arm's: acquired - 2 x kept wrong for learning,
right - 2 x wrong for tasks.

Fewest domains up for p < 0.05 in the one-sided sign test: 5 with 0 down, 7 with 1, 9 with 2, 10 with 3. For p < 0.025: 6, 8, 10, 12.

**Rates.** Counted from LESSONS-3's rows for the chosen procedure (SEEDED+H), 80 fresh concepts and the 40 of its development check:

| rate | value | source |
|---|---|---|
| A is acquired | **64 %** (16 of 25; 8 of 14 fresh, 8 of 11 development) | concepts of at most 4 asked steps that a fresh REI misses without a lesson, as in batch A |
| B that uses A, learned without it | 5 % | 3 of 72 concepts were acquired although an inner step was missed |
| B that uses no A | 38 %, simulated as 40 % | 45 of all 120 concepts were acquired |
| B that uses A, given that piece | **not measured**; 25 to 50 % assumed | needs B's other steps and finding the piece again |
| a task, given all its concepts | **not measured**; 25 or 50 % assumed | |

**Chance that the whole rule of section 7 passes** (both comparisons, Holm, at least 12 domains with an acquired A concept; `power.py`, 4,000 simulated runs per cell). **55 % of the domains have 3 A concepts and 45 % have 2,** the custodian's projection
(17 and 14 of 31). Each cell gives a range: 2 uses of A in every 2-concept domain, then 3 uses in every one. The brief lies between them.

| assumed rates | question | **24 domains** | **28** | 32 |
|---|---|---|---|---|
| A 64 %, B given A 50 %, task 50 % | learning | 0.99 to 1.00 | 0.99 to 1.00 | 1.00 |
| | both | 0.99 | 0.99 to 1.00 | 1.00 |
| **A 64 %, B 35 %, task 50 %** | learning | **0.90 to 0.97** | **0.95 to 0.99** | 0.97 to 1.00 |
| | both | **0.89 to 0.96** | **0.94 to 0.98** | 0.97 to 1.00 |
| A 57 % (the fresh concepts alone), B 35 %, task 50 % | learning | 0.84 to 0.93 | 0.90 to 0.97 | 0.95 to 0.99 |
| | both | 0.82 to 0.91 | 0.89 to 0.96 | 0.95 to 0.98 |
| A 64 %, B 35 %, task 25 % | learning | 0.87 to 0.96 | 0.94 to 0.98 | 0.96 to 0.99 |
| | both | 0.72 to 0.77 | 0.82 to 0.85 | 0.89 to 0.92 |
| A 64 %, B 25 %, task 25 % | learning | 0.65 to 0.81 | 0.75 to 0.88 | 0.83 to 0.93 |
| | both | 0.53 to 0.64 | 0.65 to 0.75 | 0.76 to 0.83 |
| A 45 % (low end), B 35 %, task 50 % | learning | 0.66 to 0.81 | 0.75 to 0.89 | 0.83 to 0.93 |
| | both | 0.61 to 0.74 | 0.72 to 0.84 | 0.81 to 0.91 |
| A 45 %, B 25 %, task 25 % | learning | 0.33 to 0.51 | 0.42 to 0.63 | 0.53 to 0.74 |
| | both | 0.19 to 0.29 | 0.28 to 0.38 | 0.38 to 0.50 |

**With the final material** (`power.py --real`: the counts of each domain as delivered, including which A concepts batch B leans on; 4,000 simulated runs per cell):

| assumed rates | **25 domains (the rule)**: learning | solving | both | 24, without the corrected domain: both | 20 of version 4: both |
|---|---|---|---|---|---|
| A 64 %, B given A 50 %, task 50 % | 1.00 | 1.00 | 1.00 | 0.99 | 0.97 |
| **A 64 %, B 35 %, task 50 %** | **0.98** | **0.99** | **0.97** | 0.96 | 0.89 |
| A 57 %, B 35 %, task 50 % | 0.95 | 0.97 | 0.93 | 0.92 | 0.81 |
| A 64 %, B 35 %, task 25 % | 0.97 | 0.81 | 0.80 | 0.77 | 0.64 |
| A 45 %, B 35 %, task 50 % | 0.83 | 0.86 | 0.76 | 0.75 | 0.57 |
| A 64 %, B 25 %, task 25 % | 0.85 | 0.74 | 0.68 | 0.65 | 0.47 |
| A 45 %, B 25 %, task 25 % | 0.58 | 0.39 | 0.30 | 0.29 | 0.18 |

- **25 domains stay above the 70 % the main session asked for** in every row with B given A at 35 % or more. If both B given A and a task given its concepts are at 25 %, the whole rule falls below it. Only the A rate is measured, on 25 concepts.
- **The 20 domains alone are a weaker test.** If they do not pass while the 25 do, that alone does not contradict the verdict.
- **A third use in 2-concept domains is worth having:** it adds 0.07 to the learning test at 24 domains in the middle case. So the brief takes 3 where the chapter has them, by a fixed order, and 2 otherwise.
- **The A rate rests on 25 concepts,** so 45 % is still plausible.
- With no effect, the rule passed in fewer than 0.5 % of the simulated runs.
- The simulation spreads the uses evenly over a domain's A concepts. If second chapters lean on one of them, the chance is lower; the custodian's `count` shows how many are used.

**Results by kind of domain.** The runner reports SAME against NONE, OTHER and NONE-FULL separately for domains with 3 and with 2 A concepts. This is descriptive: the rule uses all domains together, and neither group is large enough for a test of its own.
Domains with 2 also hold fewer pieces, so there the picker has less to choose from.

**History of the design.** Every change rests on the custodian's structural counts. The only REI runs before them were the screens, which decide which A concepts are eligible: version 3 was written without knowing the first screen's counts, version 4 with them but before the second screen.
- **Version 1:** 24 domains, at least 2 natural uses of A, no function equal to an earlier one anywhere. Of 32 authored domains, 22 had 2 natural uses and at most 9 met every rule checked so far.
- **Version 2:** a second author is asked for the overlap, and functions are compared only between domains. This narrows the claim, as stated at the top. 98 of 192 first-chapter functions were usable, and 8 of 32 domains could fill 4 A concepts.
- **Version 3:** 3 A concepts, at least 2 returning a list, and new first chapters of 14 exercises where a domain falls short. With 6 exercises, 12 of 32 domains could fill these 3 places before the screen.
- **Version 4:** 3 A concepts, otherwise 2 with at least 1 list; no domain is rewritten after a screen. The custodian had 48 domains, 36 of them with new chapters; 138 of the 504 new functions were usable. 32 domains could supply 3 before the second
  screen, about 19 were projected after it, and about 31 under this rule. **Decided before the second screen ran.** The custodian's witness search differed between the rounds; it ended before any screen result, and the witnesses were kept.
- **Version 5:** where no concept that uses no A concept qualifies, for lack of a witness or because it equals a chosen concept, 3 that all use A are enough. The custodian had 35 domains with batch A, and only 20 could fill batch B under version 4; with this rule 25 can. **Changed after these material counts, and before any REI
  run on batch B.** Proposed by the custodian, accepted by the main session. All complete domains are used, no longer only the first 28. Conditions: the 5 domains stay out of every analysis that needs the comparison concept; the rule runs on all 25; the same rule on the 20
  is reported next to it.
- **Correction to version 5, 2026-12-23, before any REI run on batch B.** The accepted wording was "no concept without A has a witness". That holds for 4 of the 5 added domains. In the fifth, one such concept has no witness and the other equals a concept already chosen in another
  domain. The custodian had applied "none qualifies" to every domain, so the material did not change, only the wording. **The equality rule itself is unchanged from version 4.** The main session decided to keep all 25. The rule is also computed without this domain and
  reported next to the verdict (24 domains), so that everyone can see whether it decided the result.

**Screen of batch A, first round** (main session, code at `1d81fef`, reported after version 3 was written): of 98 usable concepts REI already acquired 30 (31 %), with 0 errors; 68 remain. Its loss is one reason for version 4. **Second round** (job cs3, reported after version 4 was decided): 29 of 138 (21 %), 0 errors; 109 remain.

**Batch A as chosen by the custodian under version 4:** 35 of 48 domains, 21 with 3 concepts and 14 with 2; 13 dropped. Of the 142 concepts left after the screens, 23 were skipped as equal to one chosen for a lower domain number. Hashes (first 8): choice 980a138d,
screens 911547d5 and 77265fea.

**The final material** (custodian, 2026-12-23; `compound.py check` at 723d00e: MATERIAL OK). `material.sha256` holds the hashes of the four files, and the script refuses any other.

| | 25 domains |
|---|---|
| authored | 48 first chapters, 35 second chapters |
| dropped | 13 for batch A, 10 because no 3 concepts that use A qualified |
| batch A | 64 concepts: 14 domains with 3, 11 with 2; 52 return a list; 222 asked steps |
| batch B | 95 concepts, 75 use A (3 in every domain), on 54 of the 64 A concepts; asked steps 475 with the short lesson, 701 with the full one |
| without a comparison concept | 5 domains: 2 with 3 A concepts, 3 with 2. One of these is the corrected domain, D29 |
| marked `earlier` | 13 in batch A, 7 in batch B |
| tasks | 150 AB, 50 A, 50 control |

- **Second chapters:** 202 of 280 functions use a batch A concept, 176 on a whole list and 26 only inside a loop. No use without a written call was found among the 138 functions with an exact witness; the others were not checked.
- **Equal functions:** 24 of the 280 equal another domain's second-chapter function and 8 a batch A concept. The choice skipped 5 concepts for equality.
- **The tasks come from a fixed recipe with fixed seeds.** Each differs from every concept and every other task. Leaving out any call or step changes at least 2 of the 8 visible outputs or the output type. A program that calls the witnesses reproduces all 40 cases of every task.
- **Controls** come from the same recipe on concepts of the 10 domains dropped at batch B, which no arm holds.
- 2 of the 95 batch B concepts appear in no task.

## 7. Rule

Two questions, **learning** and **solving**. Each needs SAME above NONE **and** SAME above OTHER. A question's p is the larger of its two. Holm over the two questions: the smaller p must be below 0.025, then the other below 0.05.

| verdict, per question | condition |
|---|---|
| **YES** | both net scores above 0, and p passes |
| **PROMISING** | both net scores above 0, p does not pass: more domains, or one improvement |
| **NO** | a net score of 0 or below |

- **All complete domains count.** The same rule is computed on the domains that meet version 4 (those with a comparison concept) and reported next to the verdict; it does not replace it. A third line gives the rule without the one domain kept by the correction of section 6.
- **NOT MEASURED** if batch A gives an acquired concept in fewer than 12 domains. Then too little was learned for the question to arise, and that is itself the answer to "is she at that point".
- **INVALID** if any job fails, if more than 1 % of the asked steps end in an error, or if any job ran without one of the three switches of section 8.

**What each result would let us say**

| result | sentence |
|---|---|
| learning YES, most wins only where A was asked for, NONE-FULL as good | what she learned stays usable and saves teaching. It does not let her learn things that more teaching would not |
| learning YES, and SAME above NONE-FULL | earlier learning beats teaching the same again: the strong form |
| learning NO, HANDED above NONE | the method works with good pieces; hers are too few or too poor |
| learning NO, HANDED no better either | she cannot use earlier pieces in a lesson, even perfect ones |
| solving: many tasks with every concept acquired are still unsolved | failure to use, not to learn; PERFECT then says whether the picker is to blame |

Tasks are reported apart by how many of their concepts she acquired (all, some, none), with the share where all were offered.

## 8. Lesson procedure: a switch

**Chosen by the main session after LESSONS-3: SEEDED+H** (`--procedure seeded-h`). There it acquired 33 of 80 fresh concepts against 19 for SEEDED (14-0, p 0.00006), with 0 kept wrong. `--procedure` picks an entry of `procedure.py`. **The same
procedure is used in every phase and arm**, and it is fixed at the freeze. With nothing held, the loop gives the same result and the same charged work as `lessons3.chain` on a toy where H matters (a unit test).

**What H does.** A kept list -> list piece can call a kept helper, for example a map whose body is a learned number function. In LESSONS-2 the helper was hidden one step later, and the piece then failed with "unknown operator" (found while building this
runner). H keeps such helpers visible. It is now the default of `rei/taught.py`, and the runner uses that default and imports `helpers_closure` from there for earlier pieces.

**Operators that exist only during a solve** (for example `e_zscan`, `e_bfs`). Since 7ae0f24, `rei/taught.py` copies such an operator when it stores a procedure that calls it, so the procedure runs later. **H, this copy and the library rule below are on in every arm and phase.** The copy
holds only within one process, and here every lesson and task has its own. So `taught.load_state` looks the saved names up again when a store is loaded (82a1505); without it, such a procedure fails in the next process (a unit test with two processes shows both).

**Kept list pieces that call such an operator** also run (82a1505, `REI_LIB_RESTORE`, on): the operator is present only while that piece itself runs, never in the search's own table. Such a piece runs in Python, about 50 against 5 to 7 microseconds a call;
this is real time, not charged work. 82a1505 also hid ordinary library entries from the native path. This branch carries the correction (`rei/work.py`, `_named_parts`) with a test.

**Not taken:** the new `rei.lessons.keep_step` (a23567c), which also keeps a step when no single input type fits. LESSONS-3's rates, and the choice of SEEDED+H, were measured with `killtest.keep_step`.

**All three switches are recorded.** The runner sets them itself from the procedure, whatever the environment says. `setup.json` holds the setting (`switches`: `helpers`, `capture`, `lib_restore`), and `env.txt` names them (`REI_TAUGHT_HELPERS`, `REI_TAUGHT_CAPTURE`, `REI_LIB_RESTORE`). Every row holds what was in force in that job, for lessons at every asked step, and
the backend that ran. `verdict.json` counts jobs without all three by arm; one such job makes the run INVALID.

## 9. Limits

- **Tested on two made-up domains only.** The smoke run on Verda passed (job cs4, on 98dc3c2: 49 jobs, no error, all on the native backend with the three switches on, SAME above NONE by 2; reported by the main session). Later commits changed the verdict and the material check,
  tested locally, not how lessons or tasks run. On these domains the pattern was the intended one: B concepts acquired SAME 4, NONE 2, OTHER 2, HANDED 4 of 4; both wins classed as arranged. That tests the harness and is no evidence.
- **The library fix is not yet confirmed on REI's usual tasks.** This branch carries the change that lets kept list pieces with solve-only operators run (section 8). LIB-RESTORE tests separately whether ordinary runs stay identical, and this freeze does not wait for it. The change is on in
  every arm, so the comparison between arms stays fair; the absolute numbers could differ from a REI without it.
- **In the domains added by version 5 every B concept uses an A concept.** They make the overlap larger than version 4 did and favor a learning win; the result on the other domains stands next to the verdict for that reason.
- **Many tasks can hardly be written without pieces.** Written out without calls, only 60 of 150 AB tasks, 45 of 50 A tasks and 35 of 50 controls fit the kernel's 48 nodes and depth 9; the others need calls or another, shorter program. This favors arms that hold pieces. So a
  solving win over NONE partly says that pieces make long programs reachable. OTHER holds pieces too, but not the right ones.
- One round only: A, then B. Growth over many batches is a later question.
- A teacher with the author's program chooses every step. A YES says earlier lessons help later lessons, not that she can teach herself.
- The overlap is requested, so nothing here says how often earlier learning would matter in ordinary material.
- Batch A leaves out what she already finds alone, so A is hard for her by selection. Batch B is not screened, so NONE can win too.
- Pooling A pieces from separate processes hides clutter **within** batch A.
- Author, witnesses and tasks come from models of one vendor. B programs written on top of A programs fit together better than real tasks would.

## 10. Cost

| part | reference seconds per domain (guess) |
|---|---|
| batch A, 3 lessons at about 20 | 60 |
| batch B, 4 concepts x 6 arms at about 25 | 600 |
| tasks, 10 x 7 arms at 10 or less | 700 |

That was the first guess, for 28 domains. **Estimate for this material: about 45 minutes on 8 vCPU with `WORKERS=8`,** build included. It has 634 lessons and 1,750 task solves, plus 64 stored ceilings. LESSONS-3 needed about 15 worker seconds per lesson on such a machine; a task is taken as 5 to 6. Without
`WORKERS`, the script takes one worker per physical core, 4 there, and needs about 80 minutes. Results do not depend on it: the budgets are charged work.

## 11. Decided and open

**Decided by the main session, 2026-12-23:** version 5 of the material (3 batch A concepts, otherwise 2; 4 batch B concepts, otherwise 3 that all use A; no domain rewritten after a screen; no pooling of topics); **the picker is PICK6 in every arm; all complete domains are used;** batch A's check for "already hers" runs on Verda through the main session; the procedure is LESSONS-3's SEEDED+H; at least 24 domains.

**Fixed in the script:** the procedure (`seeded-h`), the picker (PICK6's rule, 6 places), 10 s a step and 5 s relearn. The script refuses material that breaks the custodian brief (`compound.py check`): fewer than 24 domains, wrong batch sizes, lists or uses, an A
concept above 4 asked steps, wrong task kinds, or a witness that is not exact.

**Done before the freeze:** the smoke run (cs4); the material's hashes and `check`; the id of the corrected domain (`CORRECTED` in `compound.py`).

**Launch** (main session): `WORKERS=8 MATERIAL=<the custodian's folder with 25 domains> bash experiments/COMPOUND-1/verda_compound.sh`

Files: `compound.py` (count, check, screen, phases, verdict), `procedure.py`, `picker.py`, `material.py`, `power.py`, `toys_compound.py`, `verda_compound.sh`, `material.sha256`, `tests/test_compound.py`.
