# CURRICULUM-2: lessons that show the steps (plan and decision rule)

**Question.** If REI is taught algorithms and whole-number data science by lessons that name the sub-steps and show the
values they go through, does she solve more new problems at equal work than without the lessons, and is it the taught
content (not any lessons, not the extra examples) that does it?

Development evidence. The lessons, the placebo lessons and the test problems are written by model subagents of the same
vendor as the assistant that built the learner. A pass admits the taught content to the educated profile only; the
autonomous profile stays without it.

## 1. Material

| what | author | state |
|---|---|---|
| 16 lesson titles and types (`SYLLABUS.json`) | the builder of the learner, chosen from the owner's generic syllabus | commit 3904fb6 |
| lessons for the titles | a separate author who saw only `LESSON_FORMAT.md`, `SYLLABUS.json`, `check_lessons.py` and `example/` | sha256 over the files in name order: learner view `bdffc989d1d868139e65bb6d4e5665f0330a1a2fd4c45f048312782fa6e0b302`, full `7ecce9bf99e80c238d65df5df1a3a5adf1970c07cf0e4bac5f25cdcc1ae6c123` |
| placebo lessons, the same number, on unrelated procedures | a separate author with the same files and other titles | 16 lessons, sha256 over the files in name order `b1b8a27711069e09c75a09cb69a7c5add8771aba0a49c5803ebc093b4425a44d` (recorded by the main session; not opened by the builder) |
| 80 test problems: 32 direct, 32 compositions of two titles, 16 unrelated controls; 6 visible and 25 hidden cases each | a third author who saw only `TEST_FORMAT.md`, `SYLLABUS.json` and the two checkers | kept outside the repository; only the sha256 `4adce7bedc46e92e65498cfa900212d017947a04eb36b22cc3a2be71bbe6da3d` and the checker's counts (32, 32, 16) are known to the builder; recorded on main at 37ba1d1, before any syllabus lesson was run |
| 592 development tasks (dev592) | earlier work | sha256 printed by the run |

## 2. What a lesson supplies and what REI constructs

- **Supplied:** the types; argument names; the worked cases; the earlier lessons it requires (not which step uses them); for each sub-step its name, its pattern (term,
  map, filter, loop over a sequence, loop with a test), the values it reads, its type, the names of its state variables,
  and
  which of them is the result; and the traced values of one or two cases.
- **Constructed by REI:** every rule (what a step computes, keeps, starts from, updates, when it stops, the most turns), the
  program of each step, the chain, and the check that the whole reproduces every worked case. The author's Python for a
  step stays with the checker and never reaches the learner (`check_lessons.student_view`).
- The pattern-to-program forms and the two general operators behind them are language knowledge built by the developer
  (`rei/taught.py`, `rei/patterns.py`): `e_each` (map and filter that see a context) and `e_loop` (a bounded loop over a
  small state). They are in every arm in the same way: only the body of a learned procedure can use them, and search
  never proposes them, so tasks without a learned procedure see today's vocabulary.
- If the steps do not give a program that reproduces every case, REI searches the worked cases as an ordinary task.

## 3. Arms (work 10 reference s per problem, equal for all)

| arm | learned before the test |
|---|---|
| BASE | nothing: today's default |
| TAUGHT | the 16 lessons |
| PLACEBO | the 16 unrelated lessons, same learner |
| EXAMPLES | the types and worked cases of TAUGHT's lessons, without steps and traces, and nothing else different |

Lesson search allowance: 30 reference s per lesson in TAUGHT, PLACEBO and EXAMPLES. Construction from steps is bounded by
candidate counts, not by that allowance. **So the charged learning differs per arm:** BASE learns nothing, EXAMPLES spends at most about
the allowance per lesson, and TAUGHT and PLACEBO can spend more (in the slice, max-with-position took 62.3 reference s). Only the work per test
problem is equal. No arm gets the difference back as test work; the learning cost is reported per arm beside the solve counts.
A learned procedure is one operator. Two stages before the usual plan try typed calls of learned procedures (at most 20 %
and 5 % of the work); the plan's searches also see those whose input type fits the task. A Rei with nothing learned does
neither. Every problem starts from the same learned state (one `exam()` per problem).

## 4. Order of events

The test problems are frozen (sha256 recorded) before the learner runs on any syllabus lesson. Up to the first freeze (section 9) it had run on
invented lessons only; the 16 learner views were parsed for their fields, and no rule was searched.

1. **Slice** (`STAGE=slice`): the lessons count-value, running-totals, max-with-position and window-totals (syllabus entries 1, 2,
   3 and 8). Learning only, no test problem, no dev592. Go on if at least 3 of the 4 are acquired from their steps and agree
   with the author's reference on every fresh input (`fresh.py`, run after learning, counts only). Otherwise stop: the
   learner may be repaired, the repair is described here, and a new freeze commit replaces this one. The test problems
   stay unread and unused in either case.
2. **Full** (`STAGE=full`): unit gate, 16 lessons in each taught arm, the 80 test problems, dev592, summary. Once. After it starts
   nothing changes; a learner repaired later needs a new test set, or its result is labeled exploratory.

## 5. What the builder of the learner has seen

No test problem, no hidden rule of a lesson and no sealed item. Seen: the field names, step patterns and prerequisites of the
learner views; the one-line themes of the sealed families G, H and V in
`experiments/CTX-2/MATERIAL.md`, some of which overlap the syllabus (sliding windows, runs, histograms, ranking); result
records naming some dev592 solutions (running maximum, numeric sort, sorted unique values, doubling) and which tasks
changed between arms; counts and code lines of ORACLE-2; headlines of ASK-1; the evaluation tasks of CS-1 and ARGCOMP-1.
This list comes from a search of the builder's own transcript and may be incomplete. The builder also wrote the test format,
so knew the mix (direct, compositions of two, controls) while designing the composition stage. The learner was developed on
eleven invented lessons with other titles (`example/`, `tests/data/curriculum2/`). It acquires ten that also agree with
their references on the varied inputs of the unit test; on the eleventh (`example/`) it finds a rule that fits all worked cases and is wrong on others, because the lesson does not tell the rules apart.
Lesson 8 (window totals) repeats CS-1's procedure: it is a regression check and is not new evidence.

## 6. Decision (frozen)

PASS if all hold, on problems whose every hidden case is right:

1. TAUGHT - BASE >= 10 of 80
2. TAUGHT - PLACEBO >= 8 of 80
3. wrong fits (all visible cases right, a hidden one wrong): TAUGHT - BASE <= 3
4. controls: BASE - TAUGHT <= 1 of 16
5. dev592: BASE - TAUGHT <= 3 of 592

Otherwise FAIL. INVALID if a set is incomplete, a solve raised an error, a compiled program disagrees with the kernel on a
hidden case, or BASE with the taught stages installed and nothing learned (BASE+STAGE) differs from BASE on dev592 in any
outcome. The full stage runs on main with the task-independence fix (AUDIT-FIXES): under `exam()` a result and its charged work do
not depend on earlier tasks. A unit test checks the same with learned procedures and with the arms sharing one process.

## 7. Reported, not decided on

First, the reading of most interest: **the 32 compositions on their own, TAUGHT minus PLACEBO** (with TAUGHT minus BASE and minus
EXAMPLES, and the problems gained and lost). It has no threshold and cannot change the verdict. The direct problems and the
controls are reported the same way.

Then: EXAMPLES against TAUGHT; lessons acquired, by steps or by search, and the sub-step that failed; the cost of learning; how
often each learned procedure agrees with its author's reference on fresh inputs (`fresh.py`); which procedures each solve called;
reference seconds needed per solve (solved within 0.1, 0.3, 1, 3, 10; problems made at least twice as cheap or as dear);
results without the problems that name window-totals.

## 8. Known costs and limits (measured on the laptop, invented lessons)

- Native code does not know learned procedures; it hands them to Python. Charged work was identical with the native and the
  Python backend on 9 of 9 solves (3 invented problems, 3 arms), so at equal work this costs no reach, only wall time.
- A procedure's run has 65,535 node visits (profile seq-8192). That allowed a running-state loop of 847 items, an indexed map
  of 3,614 and a loop that grows a list by two items a turn of 513 turns. Test inputs are far smaller.
- Learning cost 12 to 150 reference s per invented lesson, against at most 10 per test problem.
- The stages for learned procedures run before the plan, so an easy problem can cost up to 2.5 reference s more in the taught
  arms than in BASE.

## 9. Freezes and repairs

1. **70a6c41** (2026-12-22): first freeze for the slice. The smoke on Verda stopped in the unit gate (54 of 55 tests passed), before
   any lesson step. No syllabus lesson was run, so nothing was learned about the learner.
   Cause: a test did `import run` late, and the test module of CS-1, loaded in the same process, had put its own folder ahead on
   the search path, so the test got CS-1's `run.py`. Alone, or loaded after CS-1's tests, it passed.
2. **Repair** (the commit that adds this section): the tests load this experiment's files by path under their own names; `run.py`
   and `fresh.py` load `check_lessons.py` the same way and no longer put this folder on the search path; `summary.py` imports nothing
   of this experiment. The unit gate runs the same nine test modules in three processes side by side. The hashes of the test
   problems and the placebo lessons were filled in above. The learner (`rei/patterns.py`, `rei/taught.py`), the rest of `rei/`, the
   arms, the budgets, the material and the decision rule are unchanged.
3. **Slice result at 7d57c12** (2026-12-22, Verda, AMD EPYC 9654; `results/slice/slice.json`): GO, 4 of 4, needed 3. Unit gate 55 of 55.

   | lesson | acquired from | fresh inputs right | reference s |
   |---|---|---|---|
   | count-value | its steps | 300 of 300 | 1.6 |
   | running-totals | its steps | 300 of 300 | 3.1 |
   | max-with-position | its steps | 300 of 300 | 62.3 |
   | window-totals | its steps | 300 of 300 | 18.9 |

   In the smoke before it, BASE+STAGE matched BASE on its 8 dev592 tasks. The learned programs are not committed.
4. **Freeze of the full stage** (the commit that adds this entry). The learner (`rei/patterns.py`, `rei/taught.py`), arms, budgets, material and
   decision rule are those of 7d57c12. Every change since:
   - main ee8d0e9 merged (37dbdca): the audit fixes and the failure profiler. This changes the solver under every arm alike, so BASE here
     is not comparable with earlier dev592 counts; every comparison is within the run.
   - Script: stops unless the lessons, the placebo lessons and the test file have the hashes of section 1; the smoke also runs the
     test-problem step, on three invented problems; the unit gate has a fourth part with the audit fixes' tests.
   - `run.py`: records the commit, the native build and the backend in force, and stops if the native build is missing or stale.
   - `summary.py`: adds the counts per kind of problem and without window-totals (descriptive; the checks and verdict are untouched).
   - Tests: a solve does not depend on earlier solves or on which arm ran before it.
   - This plan: section 3 says that charged learning differs per arm; section 6 replaces the known risk, which the merge removed;
     section 7 puts the compositions first. The wording on learning cost and the compositions' reading were added after the slice
     result; no syllabus problem had been run by any arm.
