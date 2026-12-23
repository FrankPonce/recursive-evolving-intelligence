# EDEN-3D lesson 4: does a closer look pay, with a sharp eye and a fine mark? (written 2026-12-22, before any run)

**WITHDRAWN 2026-12-22, before any run.** Its marks differ by a slant of 6 to 14 degrees. Up close and off to the side, perspective
alone tilts a level band by 6 to 10 degrees and flattens a slanted one, so a closer look would have misled her (found from
lesson 2's three always-look losses, RESULT.md). PLAN-LESSON5.md replaces it. The encoder comparison at the end still stands.
The text below is as frozen (ae82ec8).

Replaces lesson 3, withdrawn unrun: there the difficulty came from a coarse image. Here her frame is 256 pixels, fixed by the
owner's wish for a sharp view and not by a tuning run, and the difficulty comes from the mark: too fine to read about 5.2 m
away, readable from half that distance.

Everything not named here is lesson 3's design (`visual_task3.py`, reused by `visual_task4.py`): 8 balanced single-stone teaching
episodes, 4 far (about 5.2 m) and 4 near (about 3.3 m) two-stone trials per seed, forks own / never / always / covered, one look
at most, to half the distance. Changed since lesson 2 (14205b1):
- encoder: every pixel of the object (`encode_full`) instead of 8 x 16 sample points (comparison below);
- mark: thinner band and smaller slant, same ink and place, one of A (3 % of the stone's height, 14 degrees), B (2 %, 10),
  C (1.5 %, 8), D (1 %, 6); lessons 1-2 had 10 % and 38 degrees;
- touching: one more step after contact is felt. She felt contact from 3 cm away and stopped, so some ring stones were never
  bumped and stayed silent.
The learner, the look decision and its prior are unchanged. Development material, written by the implementing model session.

## Difficulty check (chooses the mark, nothing else)

`visual_task4.py --check`: the NEVER arm only, seeds 201-208, 32 far and 32 near trials per mark. No look is taken, so it cannot
show whether looking helps. A mark is usable if never picks the ring in 60 to 85 % of the far and at least 85 % of the near
trials, with clean integrity counts. The FIRST usable one in the order A, B, C, D is taken and recorded here by a commit before
the judged run. If none is usable there is no judged run; a new plan is needed.

## Frozen rule: seeds 21-44, 256 pixels, run once, 96 far and 96 near trials per arm; all five needed

- L1 looks help: on the far trials own picks the ring at least 8 times more than never, and p < 0.05 (one-sided, signs of
  whole-seed differences flipped at random 20,000 times).
- L2 spent where it pays: always minus never, summed over the trials where she looked, is above 0 and beats the same number of
  looks placed at random within each seed, p < 0.05.
- L3 not wasted: looks in fewer than half of the near trials; own right at least as often per 100 acts as always.
- L4 covered: 40 to 60 % over all 192 trials with the marks hidden, and at least 20 percentage points below own.
- L5 integrity: 96 trials per distance and arm, no errors, unfinished choices or eye timeouts, 96 chimes and 96 silences in
  teaching, visual memories in every checkpoint.

Reported, not judged: L2's gain inside the far trials alone (does her doubt single out the hard cases, or only the far
ones?), counts per seed, acts, look records, latency. Not tested: learning from experience what a look is worth; no look
happens in teaching, so her expected change of the gap is the built-in prior (0.3) at every judged choice.

## Encoder comparison (`encoder_compare.py`, numpy only), 2026-12-22

Round 1, rule frozen first: NOT adopted. Its detail criterion asked for a gain of 0.10 from a 22- to a 90-pixel stone, but the
new encoder already read that mark at 0.99 at 22 pixels. Round 2, a second rule written after seeing round 1, with fresh draws
and a thinner mark (1.5 %, 8 degrees): adopted, all criteria met. Accuracy for that mark, sampled / full: 0.62 / 0.70 at 11
pixels, 0.73 / 0.79 at 22, 0.88 / 1.00 at 45, 0.77 / 1.00 at 90. Both read all 32 real views of lesson 2's development at 256
pixels. Per object in a 768-pixel frame 5.6 ms / 1.3 ms. The synthetic numbers for mark C (22 pixels is a stone at 5.2 m, 45
the same one after a look) made it look suitable here; the difficulty check decides with the real renderer. New minds use
`full`; minds saved earlier keep `sampled`.
