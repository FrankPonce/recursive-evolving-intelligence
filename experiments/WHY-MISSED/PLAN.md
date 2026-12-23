# WHY-MISSED: the first thing she could not do, and why

**Status:** plan (2026-12-22), development, frozen by the commit that adds the Verda script (named in the hand-over). Development diagnostic, custodian run.
Asked for by the main session after `docs/research/metacognition-backward-map.md` (dfa5408).

**Question.** For a failed task with a known correct solution given as steps, which step is the FIRST she did not produce, and for which cause?

## Steps

A step is a value per visible case. The custodian's run executes the reference solution on the visible inputs and logs every concept call (its
input and output) in order; the final output is the last step when no concept call gives it. The solver never sees a step. A solution whose
concept calls differ from case to case cannot be aligned and is counted as such.

- **Produced:** some enumerator of the solve kept a program with exactly the step's values on all visible inputs. All stages, nested runs included.
- **First missed step:** the first step not produced whose own input was produced. A step is skipped as *bypassed* if everything that uses its value was produced
  anyway.

## Causes (each from her own events, or by asking the enumerator)

| cause | decided by |
|---|---|
| **f** another program returned | the solve returned a program and it is wrong on hidden cases. The first missed step is recorded too |
| **d** owned, not offered | one library entry gives the step's output from its input on every case, and its name is not in the solve's offer. In a learning run the reason is recorded: not eligible, an equal entry was offered, demoted, cut by the cap |
| **c** built, dropped | (1) the final output was kept by an enumerator, but no program was returned; or (2) the step has a program within the levels the enumerator completed, and the enumerator's own rule (`redundant`, size, type) refuses that program |
| **e** never combined | the step's inputs were produced, and the missing step only joins them (a final or joining step, or an owned and offered entry); the join needs a higher level than was completed |
| **b** level or budget | she can build the step when asked with its earlier values given, but at a higher level than the solve completed, or only with a stage's whole budget; or a known program is inside her vocabulary and asking did not reach it (its level is recorded) |
| **a** form | (1) asking finds a program only the complete generator builds: her forward generator never puts the bare input last in a two- or three-argument call; or (2) asking finds nothing, and a known program of the piece (optional witness file) uses an operator outside her vocabulary, or an element function that behaves like none in any pool the solve used (compared on the elements it receives and on 0 to 99) |
| **cannot tell** | everything else, with its reason: not built when asked (form or depth), not aligned, inconsistent, tool error |

**Asking** happens after the worker's last solve, so it cannot touch any solve: (1) her forward enumerator (with the complete generator) on the step, with the earlier step values as
one-step operators, up to 200,000 candidates; (2) if that fails, a full solve of the step at the task's work allowance.

## What native3 shows

Kept programs are readable from both native searches after a stage ends, so *produced* needs no Python backend and no new counter. Not visible under any backend:
values inside deduce, const1 and conceptgraph's chains, which do not enumerate. A step built only there counts as not produced. Refusals before execution are not logged; c(2) is
decided by applying the enumerator's own rule to the program instead. Finer drops inside native code would need a new counter.

**Without a witness file**, form and depth can seldom be told apart: a hard piece she cannot build when asked is *cannot tell*. FORM-CHECK found both at once in 8 of
8 missed pre-test concepts. A custodian file `data/why/witnesses.json` with one program per concept would settle most of them. The run works without it.

## Part 1: diagnosis (measurement, no gate on the counts)

dev592, work 10 s, native3, two runs: the **default single shot**, and the **learning run** (ONE REI ON: `experiments/ONE-REI/run.py`, its job called unchanged).
Valid only if:
1. rows with the tool off and on are identical (result, route, program, charged units): the first 64 tasks of the default, and every task of the learning run;
2. every failure gets exactly one cause, and tool errors are at most 2 %.

Fixed beforehand: if *cannot tell* exceeds 40 % of failures, the tool is reported as **not informative on this material**.

## The five steps (first user: dream1, `docs/research/five-step-measurement-plan.md` on claude/acquisition-review)

One run serves both plans. In the learning run each needed concept also gets: a right, or a wrong, answer earlier on a task that needs only this concept; an equal
library entry; offered or why not; called by the returned program; and each fitting answer gets why it was or was not kept as an entry. The report counts how far the needed concepts of
each failed level-2 and level-3 task got; a task counts under its earliest break. Their gate reads one number from it: at least 10 failed tasks with every needed
concept right before. Their arms B and C are not built here.

An earlier right answer counts even when it came from const1 or deduce, whose inner values *produced* cannot see. The report says how often the
two disagree (right before, not produced now). `mh_oracle` is not used anywhere: it is wrong for programs that call library entries. *Chosen* rests on the hidden cases only.

The learning run is compared with an untooled run in the same job, not with the saved ONE REI rows: the solver's defaults have changed since those were made.

Two later uses are planned in [LATER-USES.md](LATER-USES.md); neither is built.

## Part 2: kill test of step replay as a predictor (thresholds as in the map)

**Tasks:** 100 failures that her own concepts open in this run (arm ALL), drawn in fixed hash order, proportionally to the number of concepts missing.
**Claim:** for each concept of the solution, she gets its input and output values from the worked cases, without a name, and tries it for 10 s of work.
What she solves becomes her own entry; what she fails is her claim.

| arm | supplied |
|---|---|
| ALL | every concept of the task (defines the 100) |
| CLAIM | the claimed concepts, plus her own entries for the rest |
| RANDOM | as many concepts as claimed, drawn at random from the task's, plus her own entries |

**The method is dead if any holds:** CLAIM opens fewer than 80 of the 100; the claims cover more than 75 % of all concepts; CLAIM minus RANDOM is under 20 of the 100.
With fewer than 100 eligible failures, the same percentages apply to those there are. Also reported: the tasks where the claim is neither empty nor complete, the only ones where the
two arms can differ.

## Output and privacy

Per task: cause, reason code, step number, number of steps, step kind and flags (produced, owned, offered, buildable). Committed: counts per cause, by family at most.
Never programs, names, values or cases. Built and tested on made-up tasks only.

`tools/why_report.py BEFORE AFTER` prints one table of causes before and after a change, and the five steps for a learning run; `tools/trace_report.py` adds the same table when both runs carry it.

## Cost

Estimate, not measured on Verda: the default run 1.6 core hours, the learning run twice 3.3, asking about 25 s for each of some 800 failures 5.6, part 2 about 2.5: 13 core hours. On 32
cores under an hour; the learning run is the serial part (4 families). The main session launches, after `SMOKE=1`.

## Limits

- It explains the miss relative to ONE solution. She may have been close to another.
- Material: dev592 was written by same-vendor model subagents and has been used for development.
- Only the first missed step gets a cause. Later steps have flags only.
- With few visible cases an entry can match a step by chance.
- *Buildable* means with the earlier values given; it does not say she would have chosen that step herself.
