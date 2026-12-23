# EDEN-3D lesson 5: does a closer look pay, with a sharp eye and a thin mark? (written 2026-12-22, before any run)

Amended the same day, still before any run, at the main session's request: the geometry table and the view check. The rule for the
judged run is unchanged.

Replaces lessons 3 and 4, both withdrawn unrun: 3 made the marks hard with a coarse image, 4 with a small slant, which
perspective hides or fakes up close. Here her frame is 256 pixels (the owner's wish for a sharp view, not a tuning run), the
slash keeps lesson 2's full slant of 38 degrees, and only the thinness of the band makes it hard from about 5.2 m.

Same design as lesson 3 (`visual_task3.py`, reused by `visual_task5.py`): 8 balanced single-stone teaching episodes, 4 far (about
5.2 m) and 4 near (about 3.3 m) two-stone trials per seed, forks own / never / always / covered, one look at most.
Changed since lesson 2 (14205b1):
- encoder: every pixel of the object (`encode_full`; comparison in PLAN-LESSON4.md);
- mark: band thickness A 2 %, B 1.5 %, C 1 %, D 0.7 % or E 0.5 % of the stone's height (lessons 1-2: 10 %);
- a look takes her to half the distance but never nearer than 2.5 m, and she does not look when already about there. See the
  geometry below;
- touching: one more step after contact is felt (she could stop 3 cm short, leaving a ring stone silent).
The learner, the rest of the look decision and its prior are unchanged. Development material, written by the implementing
model session, with lesson 2's judged results known.

## Geometry: how slanted the bands look (`mark_views.py --geometry`)

Slant in the image, in degrees, over both sides and standing up to 30 cm off the middle while facing it:

| distance to the middle | level ring | 38-degree slash | least gap |
|---|---|---|---|
| 5.2 m, far start | -1.8 to 1.8 | 34.6 to 37.5 | 32.8 |
| 3.3 m, near start | -4.1 to 4.1 | 30.2 to 36.9 | 26.1 |
| 2.5 m, where a look ends | -6.6 to 6.6 | 25.6 to 36.2 | 19.0 |
| 2.0 m, lesson 2's looks | -9.4 to 9.4 | 20.7 to 35.3 | 11.3 |

Seen in lesson 2's saved 256-pixel frames (4 to 5.2 m, measured from the pixels): rings 1.5 to 4.6 on the left and -3.8 to -0.5 on
the right, slashes 27 to 34. The rings lean as computed. The slashes come out a few degrees flatter than computed, because the band
curves around the stone and only its middle part is measured.

## View check (a mark must pass it; no learner, no choice)

`mark_views.py`: for each mark, 6 frames from 2.5 m (0 and 30 cm to either side, ring on either side, facing the middle), rendered
by the same eye. The slant of the band is measured from the pixels of all 12 stones. A mark passes if every band is measurable
and the least slanted slash is at least 10 degrees steeper than the most slanted ring. So a look is not misleading by design.
It shows that the marks can be told apart up close, not that REI does so, nor that looking helps her. The same poses from
5.2 m are saved and reported.

Note, before any result was seen: the smoke and the difficulty check were submitted to Verda at c784bde, the version without this
check. The code they run (`visual_task2/3/5.py`, `rei/`, `eden/`) is identical there, so they count; the view check runs separately
(`VIEWS=1 verda_lesson5.sh`), and the mark is chosen only when both are in.

## Difficulty check (with the view check it chooses the mark, nothing else)

`visual_task5.py --check`: the NEVER arm only, seeds 201-208, 32 far and 32 near trials per mark. No look is taken, so it cannot show
whether looking helps. A mark is usable if never picks the ring in 60 to 85 % of the far and at least 85 % of the near trials,
with clean integrity counts. The FIRST one in the order A to E that is
usable and passes the view check is taken and recorded here by a commit before the
judged run. If there is none, there is no judged run and a new
plan is needed.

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

## Amendment 2026-12-22, before the judged run: frame delivery

Approved by the main session before any result of the difficulty or view check was seen here.

**Why.** On two fresh slow machines the renderer's very first frame was lost and nobody was told (RESULT.md, "The lost warm-up
frame"). One such loss in the judged run would fail L5 for a reason that has nothing to do with REI.

**What changed** (`eden/planet3d/scripts/core_view.gd`, `eden/planet/serve.py`, `eden/planet/eye.py`), delivery only:
- a drawn frame counts as delivered only when the server has accepted it (HTTP 200); a cut-off body is refused (before, an
  incomplete frame could have been taken);
- a post that fails or expires is repeated with the same bytes, at most 4 tries of 2.5 s, each timed from its own start, so
  the drawing time is not in it; every failure is logged and counted; if all 4 fail, the request stays open and is drawn again;
- a repeat of a frame already taken is acknowledged and not kept twice;
- the renderer asks for the next frame once the current one is accepted; before, it asked right after sending it.
Unchanged: what is drawn, the pixels, the order of requests, REI, the lesson. Threaded transfers stay off.

**The checks ran on the old delivery** (c784bde for difficulty, 0a2d4e3 for the views). They still count: they use only frames that
arrived, and an arrived frame is the same picture under both. The renderer's drawing code is untouched, and frames drawn by
separate renderer runs were byte-identical in the sharp eye check. Before the judged seeds, `RETRY=1 verda_eye_check.sh` must
pass on Verda: with the real renderer and forced failures every frame arrives, unchanged, with the failures counted.

**Integrity (L5).** A frame that arrived after a retry is not an eye timeout. Retried frames and failed posts are reported
separately (`retried_frames`, `post_failures`). An eye timeout is still a request REI got no frame for, and still fails L5. L1 to
L4 and the rest of L5 are unchanged.
