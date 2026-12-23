# EDEN-3D lesson 2: balanced teaching and the closer look (written 2026-12-22, before any run with a real renderer)

Questions. (1) Taught with balanced examples, does REI go by the mark? The first lesson passed once (20/24) and fell to
chance with a slightly different renderer (12/24), RESULT.md. (2) When the marks are hard to tell apart, does walking
closer first help her choose, and does she spend that walk where it pays?

Material and arms: `visual_task2.py` (its docstring). Per seed 8 single-stone teaching episodes (4 chime, 4 silent, each
mark twice on each side), then 4 two-stone trials (ring twice per side; near about 4 m, far about 5.2 m). Each trial is run
by four forks of the same taught mind: own, never, always, covered. Seeds 1-12: 48 trials per arm. Development material,
written by the implementing model session. Renderer: Godot 4.7.2 on a CPU machine (Mesa llvmpipe, Xvfb), the offscreen
eye with MSAA 2x, delivery v2, exactly the committed code; judged once.

Her decision to look (`Mind.look_value`): 0.5 x max(0, expected change of the gap - gap between her top two values) - 0.05,
where the expected change is her own running mean over past looks (prior 0.3 with weight 2). She looks at most once per choice.

## Frozen rule (all four needed for a pass; each is also reported alone)

- R1 marks: own picks the ring in >= 33 of 48 (one-sided binomial p = 0.007 against 24; trials within a seed share one
  taught mind, so counts per seed are reported next to it).
- R2 covered: with both marks hidden, 17 to 31 of 48, and at least 8 fewer than own.
- R3 look: she looks in 5 to 43 trials; always-minus-never is larger on the trials where she looked than where she did
  not; her looks gain at least 3 net correct choices; and own is right at least as often per 100 acts as always.
- R4 integrity: 48 trials, no errors, undecided trials or eye timeouts, 48 chimes and 48 silences in teaching, and her
  visual memories in every checkpoint.

That she looks when the gap is small is true by construction and is not evidence. The evidence is R3's comparison: whether
the trials she singled out are the ones where a closer view changes a wrong choice into a right one.

Before the judged run, on Verda: the eye check (`verda_eye_check.sh`), a smoke (seed 901), then development seeds 101-104 at
128 and 256 pixels. Development may fix bugs and sets one thing, the frame size: 128 if own picks the ring in >= 12 of
16 there, otherwise 256. Any other change to the learner, the look decision or the lesson after development needs a new
plan file. The size is recorded in a commit before seeds 1-12 run. Reported, not judged: latency per stage, CPU, memory,
acts, frames, look records.

## Learner comparison, done 2026-12-22 (`learner_compare.py`, rule frozen in its docstring, run once)

Incremental vs full refit on a synthetic stream: switch = yes (quality, bounded update time and new look all met).
Median update 2.0 ms at examples 300-800 and 2.1 ms at 2500-3000; the full refit took 9.7 ms at 500-600 and grows. Two of
the checks were weak: both learners were at 100 % balanced accuracy at every checkpoint, so quality was not stressed;
and the "new" sounding look was already classified at 0.99 before it appeared (it is also a level band), so adaptation
to a really new look was not tested. The default is now `IncrementalLearner`; old checkpoints keep the full-refit learner.

## Frame size for the judged run: 128 pixels (recorded 2026-12-22, before seeds 1-12)

Development on Verda at 14205b1, seeds 101-104, 16 trials per arm and size (`results/lesson2_dev*/summary.json`): own picked
the ring in 16 of 16 at 128 px, which meets the criterion above (>= 12 of 16), and in 16 of 16 at 256 px. Nothing else
changes: the learner, the look decision, the lesson and the rule are those of 14205b1.

Known before the judged run: she never looked closer in the 32 own trials (never and always were 16 of 16 too), because the
marks are easy to read. R3 will therefore very likely fail, and with it the overall rule; it is recorded as a failure if
so. R1, R2 and R4 are reported alone. Whether a closer look pays needs harder marks and a new plan.

Checked in the saved views (`results/lesson2_dev_views_seed103.png`: per trial marked | covered, left half 128 px, right
half 256 px): the level and the slanted band are readable at both sizes and the covered stones look alike. With the marks
covered she did walk closer in 28 of 32 trials (12 at 128 px, 16 at 256 px), and at 128 px she then leaned to the right-hand
stone (13 of 16), a side cue that the balanced trials cancel. Her expected change of the gap is still the prior (0.3) in
these trials: no look happens in teaching, so this lesson does not test that she learns the worth of a look from experience.
