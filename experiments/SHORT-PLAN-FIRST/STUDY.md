# SHORT-PLAN-FIRST: a short complete plan before the full one (desk study, 2026-12-22)

**Status: desk study from existing rows, plus a test proposal. Nothing is built, run or frozen.**

**Answer: yes, worth testing.** With a 10 s round before the 60 s one, existing rows give a median of 4.7 instead of 24.3 reference seconds on solved tasks, with 269 right instead of 267 and 12 wrong instead
of 14. Unsolved tasks cost 13 % more work. For a 1 s round before the 10 s one there are only 24 tasks of evidence, so that is what the test must measure.

"Seconds" below are reference seconds of the work budget unless "wall" is written. All figures are development tasks.

## Why REI is slow on easy tasks

Her stages are fractions of the limit, so most of her work grows with it. On the 244 tasks solved at both limits, 60 s costs mostly 4.4 to 5.9 times the work of 10 s, and 201 of the 244 programs are the same.

The larger part comes **after** she has an answer. MH2V-CONFIRM ran the default with and without the search for alternative programs (`rei/multihyp.py`), on 724 tasks at 10 s:

| 249 tasks with an answer | median | 75 % within | mean |
|---|---|---|---|
| first fitting program | 0.58 | 1.11 | 1.24 |
| answer given | 4.71 | 5.93 | 4.80 |

- **74 % of the work on these tasks comes after the first fit.** The search for alternatives may use everything that is left, so it grows with the limit too.
- It is not waste: it turned 4 wrong answers into right ones and no right one into a wrong one.
- Since then META-1's policy skips it on some tasks (40 of 260 answers in the newer rows). The share is therefore somewhat lower today, about 70 % by a comparison across the two versions.

## 10 s round, then 60 s round

Source: BUDGET-60, 724 tasks at both limits, same commit and machine. An answer from the first round is final. Otherwise the 60 s plan runs, and everything stops at 60 s in total.

| | 60 s plan today | 10 s, then 60 s plan |
|---|---|---|
| right / wrong / unjudged | 267 / 14 / 5 | **269 / 12 / 5** |
| median work, right answers | 24.3 | **4.7** |
| 90 % of right answers within | 34.2 | **6.8** |
| median wall time, right answers | 7.5 s | **1.4 s** |
| mean work, unsolved tasks | 51.1 | 58.0 (+13 %) |
| total work, all tasks | 28,878 | 27,419 (-5 %) |

- **Nothing is lost to the shared limit.** The 23 tasks that only the 60 s plan solves need at most 45.6 s including the first round.
- Two tasks that 60 s turns from right to wrong stay right.
- These figures assume that runs are deterministic and that the second round follows its 60 s plan until the common limit stops it. The unsolved work includes that stop; without it the sum would be 60.2.

## 1 s round, then 10 s round

I found no run of the 724 tasks below 10 s (the search of old runs was not exhaustive). What is known:

- **Smoke runs at 1 s, 24 tasks:** 10 right, 0 wrong. At 10 s the same tasks give 13 right. The 10 were answered with a median of about 0.4 instead of about 5. Ten of 13 is a small sample (95 % interval roughly 50 to 92 %).
- **Solves at risk from the shared limit: none.** No right answer at 10 s needs more than 9 s (maximum 8.5). With a 2 s first round, two would be at risk.
- **Unsolved tasks:** +8 % work with a 1 s round, +10 % with 2 s. For 117 of 464 the last part of the plan is cut; none of them is solved today.
- **The real risk is wrong answers.** The search for alternatives gets a tenth of the work in a 1 s round. If it repaired nothing there, about 4 answers in 249 would turn wrong.

**With a limit in real time this may not hold.** In ARENA-1's published table REI solved 4, 38 and 60 of 127 tasks at limits of 1, 3 and 10 s. A 1 s round would answer few of those tasks. Costs that do not
shrink with the limit are the likely reason, but this was not measured. Those tasks stay closed and must not choose the length of the round.

## Which state could carry over

| state | today | carry over? |
|---|---|---|
| pool of small functions, memory features | built once per process | already carried |
| forward pools of COMPOSE-1, NEURO-C2, DEDUCE and the bidirectional search | each stage builds its own, for each run | possible: a longer run visits the same programs in the same order and goes further |
| behavior table and index over a pool | rebuilt from the whole pool | possible, if it can be extended |
| NEURO-C2's scores | computed for the pool | only for unchanged entries |
| first answer and its alternatives | the first round ends with an answer | not needed |

- **The gain is small.** Carrying everything over cannot save more than the first round itself: at most 15 % of the work on unsolved tasks for 10 then 60 s, about 8 % for 1 then 10 s, and nothing on tasks solved in
  the first round. **The test does not need it.**
- The Rust enumerator already keeps its programs between calls, but it resumes at the start of a level, not in the middle of one.
- **Place in NATIVE-CORE: after 2e, not in 2a to 2c.** 2a to 2c must keep rows and charges identical, and carrying state over changes both. 2e gives pools and tables one shared store in Rust. Carrying state over would
  then be a separate step with its own test, stage by stage as stages 4 to 11 move.

## Proposed test

**Step 1, no solver change.** Run today's default on the 724 development tasks (dev592, SM-55, DEV-83) at work limits of 1, 2 and 10 s, on one commit, on Verda. Combine the rows with `from_rows.py compose ... --cap 10`. The 10 s run
took 0.47 core hours before; all three should need well under one core hour.

The 1 s round passes if all four hold against the plain 10 s run:

| | rule | today | expected |
|---|---|---|---|
| right answers | not fewer | 246 | about equal |
| wrong answers | not more | 9 | 9 to 13: **the open question** |
| median work on right answers | at least 50 % lower | 4.53 | about 0.6 |
| mean work on unsolved tasks | at most 12 % higher | 9.06 | +8 % |

If 1 s fails, 2 s is judged by the same rules. No other length is tried. If both fail, the idea stops for 10 s.

**Step 2, only after a pass.** Build it as a switch, off by default. The common limit must sit outside the solve: if the second round saw the smaller remainder, it would plan differently from the rows. Then:

1. **Work limits of 10 and 60 s:** rows must equal the combined ones. At 60 s the first round is 10 s.
2. **Wall limits of 10 and 60 s, three runs per arm:** solves not down and wrong answers not up in the median run, median time to a right answer at least 30 % lower.
3. **Learning over many tasks,** before it becomes the default: solves not down, wrong answers not up. An earlier answer can change what she learns and how much work META-1's bank receives.
4. **New generated tasks, never used for development:** same rules on solves and wrong answers. The 724 tasks chose the round length, so they cannot confirm it alone.

**If only the wrong answers fail,** the next idea is a fixed cap on the search for alternatives. It attacks the same 74 %, but it needs its own test.

## Limits

- This saves time on tasks REI already solves. It is not expected to solve more: the +2 at 60 s are two answers that stay right.
- The first-fit figures come from an older default. The newer rows give the same label on 713 of 724 tasks; the other 11 are newly solved.
- Wall times come from one run on Verda, under work limits.

## Reproduce

```
python experiments/SHORT-PLAN-FIRST/from_rows.py compose  <budget-60>/w10 <budget-60>/w60
python experiments/SHORT-PLAN-FIRST/from_rows.py firstfit <mh2v-confirm>/work_dev592 <mh2v-confirm>/work_sm55 <mh2v-confirm>/work_dev83
```

The rows are outside the repository (jobs `b601` and `mhc`); the 1 s smoke rows are in `nf1`. The wall times, the risk counts and the 24-task comparison were counted separately from the same rows.
