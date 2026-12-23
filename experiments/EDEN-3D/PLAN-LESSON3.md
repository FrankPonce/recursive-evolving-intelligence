# EDEN-3D lesson 3: does a closer look pay when the mark cannot be read from afar? (written 2026-12-22, before any run)

**WITHDRAWN 2026-12-22, before any run.** It made the marks hard by giving her a coarse image (76-112 pixels). The owner wants
her view sharp, and 256 pixels cost the same as 64 on Verda. PLAN-LESSON4.md replaces it. The text below is as frozen (0d79fb7).

Why: in lesson 2's development she read the marks from every start and never needed a look (own, never and always all 16 of
16 at each size), so that lesson cannot show whether looking helps. Learner, look decision and stones here are lesson 2's,
unchanged (`rei/inhabit.py`, `rei/vision.py` as at 14205b1). New are only a smaller frame, mixed start distances and more
seeds (`visual_task3.py`). Development material, written by the implementing model session; CPU rendering on Verda.

Design: per seed 8 balanced single-stone teaching episodes (4 chime, 4 silent; each mark on each side from each
distance), then 8 two-stone trials: 4 far (about 5.2 m) and 4 near (about 3.3 m), ring twice per side at each. She is not
told which is which. Forks of the taught mind run each trial: own, never, always, covered. A look takes her to half the distance.

## Difficulty check (sets the frame size, nothing else)

`visual_task3.py --check`, seeds 201-208, the NEVER arm only: 32 far and 32 near trials per size, sizes 76, 88, 100 and 112
pixels. No look is taken, so the check cannot show whether looking helps. A size is usable if never picks the ring in 60 to
85 % of the far trials (neither ceiling nor chance) and in at least 85 % of the near ones, with clean integrity counts. The
LARGEST usable size is taken and recorded in this file by a commit before the judged run. If none is usable, there is no
judged run and a new plan is needed. Seeds 201-208 are not judged.

## Frozen rule: seeds 21-44, run once, 96 far and 96 near trials per arm; all five needed

- L1 looks help: on the far trials own picks the ring at least 8 times more than never, and p < 0.05 (one-sided, signs of
  whole-seed differences flipped at random 20,000 times, because trials of one seed share a taught mind).
- L2 spent where it pays: the choices her looks turn right minus those they turn wrong (always minus never on the trials
  where she looked) are above 0 and beat the same number of looks placed at random within each seed, p < 0.05.
- L3 not wasted: she looks in fewer than half of the near trials, and own is right at least as often per 100 acts as always.
- L4 covered: with the marks hidden 40 to 60 % over all 192 trials, and at least 20 percentage points below own.
- L5 integrity: 96 trials per distance and arm, no errors, unfinished choices or eye timeouts, 96 chimes and 96 silences in
  teaching, visual memories in every checkpoint.

Reported, not judged: the same gain inside the far trials alone, where she looked against where she did not. L2 can be met just
by telling far from near; this shows whether her doubt also singles out the hard cases among equally distant ones. Also
counts per seed, acts, look records and latency.

Not tested here: that she learns from experience what a look is worth. No look happens in teaching and every fork starts
from the taught mind, so her expected change of the gap is still the built-in prior (0.3) at every judged choice. What is
tested is whether her own doubt, with that prior, puts the look in the right place.
