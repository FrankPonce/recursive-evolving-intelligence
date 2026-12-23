# EDEN-3D (2026-12-21): the Ex Nihilo planet in 3D, REI's own eye, one visual lesson

**3D planet (the owner's view).** `eden/planet3d` is the Godot 4 planet of `explore/eden-planet` 7009d54 (PROVENANCE.md),
driven live by REI's world: `tools/eden_ui.py` serves the original world server's API from her running life, and
`core.tscn` draws every body of the authoritative snapshot (everything she can perceive; renderer-only decoration is
listed in eden/planet/AUDIT.md). Keys: C free / follow, F find REI, V through her eyes. Verified on the desktop client
(Windows, Compatibility renderer, RTX 4050): the robot stands and moves where her body is, the HUD shows her activity.
The web export (`tools/eden3d_export.py`, served at /3d/) builds and starts, fetches the world, but could not be
verified here: the only browser available to this session was a hidden, throttled pane. Open it in a normal browser
tab; if it stays empty, use the desktop client.

**REI's eye (her vision, independent of viewers).** `eden/planet/eye.py` starts its own Godot process (same scene,
same snapshot, offscreen), owned by her host: no spectator is needed and none can stop it. Event-driven: at a
decision her life asks for a frame of the current tick (`Life.step`, no lock held, the world paused), the eye fetches
exactly that snapshot, renders it from her eye (1.5 m, along her heading, 120 degrees as her senses) and returns raw
RGB. The frame reaches her mind through a generic interface (`rei/perception.py`: pixels, size, timestamp, field of
view, optional regions; nothing EDEN-specific), her learner (`rei/vision.py`) encodes object regions (edge-orientation
histograms + colour), predicts outcomes with a logistic head trained on her own outcomes and keeps visual memories;
weights and memories are in every checkpoint (tested). Her inspector page shows the exact frame her learner consumed,
its tick, the candidate boxes with predicted sound and novelty, and the choice.

**The visual lesson** (frozen RULE-VISUAL.md; `visual_task.py`). Two stones identical to her structured senses, one with
a painted ring (it chimes when touched), one with a slash; marks only in images. 6 teaching episodes with the ring on
one side, then 2 test episodes swapped with fresh identities, and a fork of her mind with both marks covered.

| run | renderer of her eye | ring chosen, marks | ring chosen, covered | verdict |
|---|---|---|---|---|
| judged (seeds 1-12) | Godot window, MSAA 2x, 256 px | **20 / 24** | 14 / 24 | **PASS** (1: >= 18; 2: <= 17 and 6 fewer, met exactly; 3: no errors, memories in all checkpoints, 0 timeouts in 504 frames) |
| confirmation (same seeds) | offscreen viewport, no MSAA, 256 px (the code after the run) | 12 / 24 | 14 / 24 | would FAIL (chance) |

What it means: with the judged renderer REI learned, from 6 touches and one silent outcome, to go to the ring after the
swap, and covering the marks took most of that away; her vision did steer her choice. But the knowledge is fragile.
The confirmation, identical except that her eye renders offscreen without anti-aliasing (a change made after the
judged run to get exact frame sizes), fell to chance: her learner then rated the slash stone at 0.25-0.64 after
teaching (0.12-0.30 before) and as high as the ring after the swap, i.e. she fell back on the side cue that was
constant during teaching. The marks are thin (about 3 pixels at 4 m), she sees one negative example per seed, and the
side always agrees with the outcome while she is taught; any change in how the marks are drawn can tip her from the
mark to the side. The judged pass stands for its configuration; it is not yet a robust visual skill. The offscreen eye
now asks for MSAA 2x like the judged window (untested: no runs after the owner's stop). Seed 8 of the confirmation
also lost 119 frames to an eye stall (requests not answered; cause not found).

Next, when runs are allowed: rerun the confirmation with the MSAA eye; make the lesson less fragile (more than one
negative example, marks a few pixels larger or the choice made closer, side varied during part of teaching).

**Benchmark, local GPU (RTX 4050, Windows), no spectator connected** (`bench_eye.py`, 150 acts per row, bench_local.json):

| size | sampling | frames | latency median / p90 | renderer CPU | renderer RSS | host CPU | vision CPU |
|---|---|---|---|---|---|---|---|
| 64 | event | 18 | 0.55 / 0.64 s | 11.4 s | 285 MB | 15.7 s | 0.06 s |
| 64 | every act | 148 | 0.59 / 0.63 s | 50.4 s | 286 MB | 19.2 s | 0.08 s |
| 128 | event | 18 | 0.58 / 0.62 s | 10.3 s | 296 MB | 14.0 s | 0.06 s |
| 128 | every act | 148 | 0.62 / 0.63 s | 41.4 s | 286 MB | 15.4 s | 0.05 s |
| 256 | event | 18 | 0.58 / 0.65 s | 8.3 s | 288 MB | 13.1 s | 0.06 s |
| 256 | every act | 148 | 0.60 / 0.63 s | 47.0 s | 291 MB | 19.5 s | 0.08 s |

On a GPU, size does not matter: latency (about 0.6 s) is the request protocol (polling, a 200 KB snapshot, the 30 fps
cap), and the renderer costs about 0.4 of a core while it runs, mostly its idle per-frame loop over 1000 bodies, not
drawing. Her vision itself (encode, predict, learn) is cheap: under 0.1 s per 150 acts. The CPU-only numbers (Mesa
llvmpipe under Xvfb) are for Verda: `experiments/EDEN-3D/verda_eye.sh` (SMOKE=1 first), not run.

Not done: the browser 3D view unverified (see above); a word-teaching hook is not built, but nothing blocks it (the
stones are bodies with stable world ids the owner's page can point at; REI's tokens map to them only on the world side).

## Item 3 (2026-12-22): eye delivery on a CPU machine, lesson 2 development

**Eye check** (`eye_check.py` at 3de93ca, Verda 16 vCPU EPYC 9655, Mesa llvmpipe on Xvfb, no viewer; results/verda_eye_check).
REI's eye renders without a GPU. 40 of 40 frames in each of the six arms, no timeout, restart, blank frame or script error.

| size | v1 latency p50 / p90 | v2 latency p50 / p90 | v1 / v2 renderer CPU per 40 frames |
|---|---|---|---|
| 64 | 805 / 1165 ms | 153 / 160 ms | 139 / 10.6 s |
| 128 | 797 / 1144 ms | 152 / 162 ms | 151 / 11.3 s |
| 256 | 1083 / 1119 ms | 153 / 162 ms | 182 / 12.2 s |

v2 is 5 to 7 times faster and uses 13 to 15 times less renderer CPU; peak memory 445 to 458 MB for both. The saved last frames of
v1 and v2 are identical; the first differ by about 1 grey level on average. Up to 256 pixels, size costs nothing.
Limits: v1 did not stall here, so this neither reproduces the seed 8 stall nor proves v2 cures it. Of v2's 153 ms, 69 are
drawing and 2 applying the snapshot; about 83 lie in the two transfers (REI's host to renderer and back), not in REI's side
(under 1 ms). Suspected, not shown: the renderer moves a transfer forward once per drawn frame. `--eye-threads=1` is there to test it.

**Lesson 2, development only** (14205b1, seeds 101-104; PLAN-LESSON2.md has the detail): own, never and always 16 of 16 at 128 and
at 256 pixels; covered 7 and 10 of 16; no look on marked stones; latency p50 160 and 168 ms. The judged run (seeds 1-12, 128
pixels, 348feaa) is separate. Known risk in that code, found while it ran: she can stop 3 cm short of a stone, and a ring stone
then stays silent. It did not happen in development teaching; if it happens in the judged run, R4's 48 / 48 count shows it.

**Why sharper frames alone would not have helped her:** her encoder read 8 x 16 points per object at any size. New minds now use
every pixel (PLAN-LESSON4.md), and 256 pixels is her normal view. 512 and 768 are not yet measured.

## Lesson 2, judged run (2026-12-22): overall rule FAILED; marks, covered and integrity parts passed

348feaa, 128 pixels, seeds 1-12, once, Verda CPU machine (PLAN-LESSON2.md; results/lesson2). 48 trials per arm.

| part | needed | got | |
|---|---|---|---|
| R1 marks | own >= 33 | 48 / 48 (4 of 4 in every seed) | pass |
| R2 covered | 17 to 31, at least 8 below own | 23 / 48 | pass |
| R3 look | 5 to 43 looks that gain >= 3 | 0 looks | **fail** |
| R4 integrity | clean, 48 chimes and 48 silences | all met | pass |

never 48 / 48, always 45 / 48. Acts: own 1436, always 1568, covered 1535. Latency p50 / p90 162 / 175 ms.

Taught with balanced examples, REI goes by the mark: she found the ring in every trial, always on fresh
stones and with the ring equally often on each side, and fell to chance when the marks were covered. That replaces lesson 1's fragile answer (20/24, then 12/24)
for this renderer and these marks; it says nothing about arbitrary changes in rendering. The closer look was not tested:
these marks never left her in doubt, as the plan said before the run.

**A closer look can hurt.** The 3 errors of the always arm (seeds 5, 6, 8) are all in near trials and alike: the ring on the left, her
start shifted 20 to 34 cm to its side, both stones fully in view after the look, and the slash on the right now rated above
the ring (0.62 to 0.84 against 0.48 to 0.70; before the look 0.06 to 0.33 against 0.98). The geometry fits: at 2 m, seen from above and
off to the side, a level band appears tilted by 8 to 9 degrees and the 38-degree slash on the right flattened to 17 to 21. This is
computed, not seen: that arm's frames were not saved. Looks now stop at 2.5 m.

**Lesson 1's fragility, revisited on its saved frames** (`aliasing_check.py`, results/aliasing_check*.json). Trained on half the seeds'
frames, the old encoder reads both renderers fully (24/24 with anti-aliasing, 22/22 without), so point sampling did not make the
marks unreadable. With lesson 1's own teaching (five rings on one side, one slash; follow-up, exploratory) it scores 0.97
with and 0.87 without anti-aliasing, the every-pixel encoder 1.00 with both. Point sampling is part of the explanation of
12/24, not all of it. Lesson 1's harness also hid the first frame of each episode, so she scanned a full circle before choosing.

Lessons 3 and 4 were frozen and withdrawn unrun (reasons in their plans). Next: PLAN-LESSON5.md.

## The every-pixel encoder: adopted on a second rule written after round 1 (2026-12-22)

`encoder_compare.py`, numpy only: synthetic stones, 8 examples per class; results/encoder_compare.json and encoder_compare_round2.json.

- **Round 1** (rule frozen first): **not adopted.** It required a gain of 0.10 between a 22- and a 90-pixel stone for a 3 %, 14-degree
  mark, but the new encoder was already at 0.99 at 22 pixels. The other three criteria held.
- **Round 2** (second rule, written after seeing round 1; fresh draws; thinner mark, 1.5 % and 8 degrees; no round 3 allowed):
  **adopted**, all four criteria met.

| thin mark, stone height | 11 px | 22 px | 45 px | 90 px |
|---|---|---|---|---|
| sampled (8 x 16 points) | 0.62 | 0.73 | 0.88 | 0.77 |
| full (every pixel) | 0.70 | 0.79 | 1.00 | 1.00 |

Because the second rule was written knowing round 1, this is weaker evidence than a single frozen test. The synthetic stones are
seen straight on, so they contain none of the perspective tilt described above. On the 32 real views of lesson 2's development at
256 pixels both encoders were right every time, so its advantage on real frames is not shown yet.

## Sharp eye check: 256, 512 and 768 pixels (2026-12-22)

`SHARP=1 verda_eye_check.sh` at ae82ec8, Verda CPU.16V.64G (EPYC 7B12, slower than the EPYC 9655 of the first check: compare the sizes
here with each other, not with the 153 ms above). Mesa llvmpipe, no viewer, 40 frames per arm; results/verda_eye_check_sharp.

| size | transfers | latency p50 / p90 | drawing p50 | transfers p50 | renderer CPU per 40 frames |
|---|---|---|---|---|---|
| 256 | per drawn frame | 288 / 314 ms | 176 ms | 109 ms | 34 s |
| 512 | per drawn frame | 292 / 329 ms | 183 ms | 108 ms | 49 s |
| 768 | per drawn frame | 328 / 353 ms | 214 ms | 107 ms | 68 s |
| 256 | own thread | 203 / 233 ms | 153 ms | 42 ms | 38 s |
| 512 | own thread | 221 / 261 ms | 171 ms | 41 ms | 52 s |
| 768 | own thread | 237 / 260 ms | 191 ms | 41 ms | 69 s |

All 240 measured frames arrived, none blank, no restart, memory 453 to 544 MB. One warm-up frame was lost (below).
- **Threaded transfers** cut the transfers from about 108 to 41 ms and the frame by 71 to 90 ms, with identical pictures (compared on the
  stone frames). That supports the earlier guess that a transfer advanced only once per drawn frame. Still off by default.
- **512 pixels** take 3 to 18 ms longer than 256 (1 to 9 %) and about 40 % more renderer CPU; 768 take 34 to 39 ms longer and about
  double the CPU.
- **REI's own work** stays small. Per object at 256 / 512 / 768: cutting out and encoding 0.4 / 0.6 / 0.8 ms (the old encoder 0.9 / 0.9 /
  1.7), predicting with novelty 0.55 ms at every size, one learning update 6.3 to 6.6 ms.

**The lost warm-up frame.** In the first arm (256, no threads) the first request got no answer for 180 s; the next was answered in
0.6 s and every one after it arrived. The logs show where it was lost; why is inferred:
- Shown: the renderer took request 1 after 1.3 s, and at request 2 its long-poll was already waiting for something newer than 1. It
  sets that only after posting a frame, so it believed frame 1 was delivered. No watchdog, script or post error was printed,
  and no restart was due (that needs 2 lost requests in a row).
- Inferred: on a fresh machine the first drawing also builds shaders. On the EPYC 9655 machines it took 2.7 to 2.9 s against 1.1 s
  later; here a warm first drawing takes about 2.5 s, so a cold one should take about 6 s. The post has a 5 s limit whose clock
  counts the frame just drawn, so it would expire at once, and the renderer discards a post's result without reporting it.
- Seen again: the view-check machine, also a fresh EPYC 7B12, lost its first frame at 64 pixels in the same way (taken after 1.2 s, 180 s
  of silence, the next answered in 0.6 s). On fresh machines the very first frame was lost on 2 of 2 EPYC 7B12 and on 0 of 3
  EPYC 9655, which fits the inference.
- Not shown: no log line records the expired post.

So this is a real defect of delivery v2: a post that fails is neither retried nor reported. It can hit the first frame on a slow
or heavily shared CPU, and in a lesson one lost frame counts as an eye timeout and fails the integrity part. Over the 30 v2 renderer starts on record, 2 first
frames were lost (those two) and no later one. Once a machine has drawn its first scene, later renderer starts there were fine, so
running the eye check first, as the lessons do, avoids it so far. Not fixed in this commit (records only).

**Fixed afterwards** (same day; PLAN-LESSON5.md, amendment on frame delivery): a frame is delivered only once the server accepts it,
failed posts are repeated with the same bytes and counted, and drawing time no longer eats the post's time limit. Tested headless
with a stand-in for the renderer (tests/test_eden3d.py, TestFrameRetry); the real renderer is checked by
`eye_retry_check.py` on Verda (next section).

**Delivery check with the real renderer: PASS** (`RETRY=1 verda_eye_check.sh` at b97bf19, fresh EPYC 7B12, 256 pixels, 8 frames per arm;
results/verda_eye_check_retry). Every frame arrived, with the same bytes in all three arms, no timeout or restart.

| arm | failed posts | retried frames | first drawing | first frame |
|---|---|---|---|---|
| normal (first start on the machine) | 0 | 0 | 5.9 s | arrived after 7.3 s |
| forced: one post cut off, one refused | 2 | 1 | 2.5 s | arrived after 3.7 s |
| cold: shader cache off | 0 | 0 | 5.2 s | arrived after 6.4 s |

Two first drawings took longer than the old 5 s limit and their frames arrived. This supports the inferred cause of the two lost
frames; it does not prove what happened to them.

## Lesson 5, view check: all five marks pass (2026-12-22)

`mark_views.py` at 0a2d4e3, Verda (results/lesson5_views). Slant measured in the rendered pixels, 12 stones per mark and distance,
none unmeasured. Needed at 2.5 m: a gap of at least 10 degrees between the least slanted slash and the most slanted ring.

| mark (band) | rings at 2.5 m | slashes at 2.5 m | gap at 2.5 m | gap at 5.2 m |
|---|---|---|---|---|
| A (2 %) | -7.6 to 8.3 | 20.3 to 35.2 | 12.0 | 29.2 |
| B (1.5 %) | -7.7 to 8.5 | 21.6 to 34.9 | 13.1 | 29.6 |
| C (1 %) | -7.5 to 8.4 | 22.3 to 35.3 | 13.9 | 31.8 |
| D (0.7 %) | -7.7 to 8.6 | 23.4 to 35.3 | 14.8 | 32.1 |
| E (0.5 %) | -7.5 to 8.0 | 24.8 to 34.9 | 16.8 | 29.5 |

The effect is stronger than computed (rings up to 6.6, slashes from 25.6, gap 19.0): the calculation takes a straight line between
the stone's edges, while the drawn band curves around it. Closer than 2.5 m the gap would fall below 10 degrees sooner than computed.

Difficulty check, partial: marks A and B are too easy, the never arm found the ring in 32 of 32 far and 32 of 32 near trials with each.
Written before C, D and E are known: in the pictures (lesson5_views/marks_A_C_E_from_5.2m_and_2.5m.png) even mark E can be read from
the far start. The band stands out a little from the stone, so a thinner one fades but does not vanish. Expectation: C to E are too
easy as well, and then the plan allows no judged run.

## Lesson 5: closed without a judged run, every mark too easy (2026-12-22)

Difficulty check at c784bde, Verda, seeds 201-208, never arm only, 256 pixels (results/lesson5_checkA to E). A mark was usable
if never found the ring in 60 to 85 % of the far trials.

| mark (band, share of the stone's height) | far, about 5.2 m | near, about 3.3 m | usable |
|---|---|---|---|
| A 2 %, B 1.5 %, C 1 %, D 0.7 %, E 0.5 % | 32 / 32 for each (160 / 160) | 32 / 32 for each (160 / 160) | none |

No error, timeout or undecided trial, teaching balanced. By PLAN-LESSON5.md there is no judged run; seeds 21-44 stay unused.
The expectation written down before C, D and E were known (all too easy) was right.

**What it does show.** With the sharp eye and the every-pixel encoder REI reads a mark of 0.5 % of the stone's height, 8 mm on a 1.6 m
stone, from 5.2 m, after 8 teaching touches. Development material and a check, not a judged test. The covered control exists only
from the smoke with one seed (own 8 / 8, covered 2 / 8). She was rarely even close to doubt: with mark E the gap between her two
options was 0.89 in the median and 0.49 at the least; she looks below 0.20.

**Her decision to look, from saved trials** (lesson 2's judged run, 48 trials each):

| | gap at first view: median (range) | she looked | choice changed by the look |
|---|---|---|---|
| marks visible (never / own) | 0.89 (0.52 to 1.04) | 0 / 48 | - |
| marks covered | 0.05 (0.00 to 0.37) | 41 / 48 | 20 of 41, with nothing to be learned |

So doubt does trigger the look: 0 looks came from marks that left none. What is missing is any sense of whether a look can help.
On covered stones it could not, and she looked anyway. Her expected benefit is the built-in 0.3 in every judged choice.
Making marks still thinner, smaller or farther is dropped: it tunes the picture until she fails. Next: DESIGN-LESSON6.md.

## LOOK-VALUE: can she learn when walking round to look is worth it? PASS, the plain count is taken (2026-12-22)

Step 1 of DESIGN-LESSON6.md: `look_value_sim.py`, frozen at 57ecd25 before any result, run once, 200 seeds, 2.7 s, numpy only
(results/look_value.json). A simulation: only the gaps between her options come from saved trials; no picture, renderer or REI code.

| arm | right per 100 acts | right | looks at H (needed) | looks at N (useless) | looks at V (wasted) |
|---|---|---|---|---|---|
| never | 2.46 | 0.739 | 0 | 0 | 0 |
| always | 1.47 | 0.853 | 1.00 | 1.00 | 1.00 |
| reflex, "blank, so look" | 1.99 | 0.836 | 0.86 | 0.85 | 0 |
| fixed, today's rule at 0.3 | 1.99 | 0.836 | 0.86 | 0.85 | 0 |
| today, one running mean | 1.95 | 0.850 | 0.97 | 0.98 | 0 |
| **rate**, a count per kind | **2.29** | 0.831 | 0.82 | 0.07 | 0 |
| learned, value per kind | 2.15 | 0.845 | 0.94 | 0.41 | 0 |

| rule (95 % interval over seeds) | learned | rate |
|---|---|---|
| C1 looks at N / looks at H after about 20 looks, upper end < 0.5; H >= 0.80 | 0.39 (0.35 to 0.44); 0.97: met | 0.03 (0.02 to 0.05); 0.82: met |
| C2 per 100 acts above fixed | +0.16 (0.14 to 0.18): met | +0.30 (0.29 to 0.31): met |
| C3 per 100 acts above reflex | +0.16 (0.14 to 0.18): met | +0.30 (0.29 to 0.31): met |

Both pass. The learned value is not better than the count, it is worse (-0.14 per 100 acts, -0.16 to -0.13), so by the rule the
count is taken. The learned value ends right slightly more often (0.845 against 0.831), but with many more useless looks.

**The forgetting test, not part of the rule: the count stops for good.** After 60 trials with dark stones where a look was useless, dark stones began
to hide marks. In the last 40 of 80 such trials the count looked in 0.4 % of them, and in 99.5 % of the seeds not once. Without
looks it gets no evidence that would change its mind. It hardly affects another kind (red: 0.80, stopped in 6.5 % of the seeds).
The learned value, which re-checks one close call in ten, came back to 0.71 (stopped in 1 %); today's single mean to 0.84 (13.5 %).
Bad luck alone can do it too: the count gave up on useful red stones in those 6.5 %.

**A kind she has never met.** With no experience the count looks as today's rule does (first meeting 0.87 where useful, 0.82 where useless),
then sorts it out: 0.82 against 0.04 in the last 10 of 30 trials. The learned value: 0.96 and 0.92, then 0.97 against 0.30.

**Limits.** C2 and C3 turned out to be one test: with these numbers today's rule at 0.3 looks exactly when the gap is below 0.2, as the reflex
does, so the two arms are the same. C1's 0.82 for the count is close to its limit of 0.80; 0.85 is the most any arm that waits for a
gap below 0.2 can reach here. Right per act does not reward looking itself (never scores highest), as written before the run. The
kinds were always recognized, each blank stone was wholly H or N by kind, and a look on H was assumed to end right in 95 %.

**What it allows.** It removes the first reason to stop: a value learned per kind does cut useless looks. It does not show that REI can do
it with her own eyes. If the count is used beyond one lesson it needs a way back, for example a rare re-check. That is a new arm:
it was not tested, and would need its own frozen run. No code in `rei/` was changed.

## LOOK-VALUE 2: the count with a rare re-check, PASS (2026-12-22)

`look_recheck_sim.py`, frozen at 9e84044 before any result, run once, 400 fresh seeds, 32 s, numpy only (results/look_recheck.json).
While a kind is given up she looks once after 10 skipped close calls; three such looks in a row that end right clear its count.

| condition (95 % interval over seeds) | needed | got | |
|---|---|---|---|
| (a) price where nothing changes, right per 100 acts against the plain count | lower end > -0.06 | -0.048 (-0.051 to -0.045) | met |
| (b) looks again by dark trials 81 to 100 after the switch | > 80 % of runs | 98 % (96.5 to 99.3) | met |
| (c) looks when needed | lower end >= 0.80 | 0.851 (0.849 to 0.854) | met |
| (c) useless looks | upper end <= 0.15 | 0.103 (0.099 to 0.106) | met |

**Verdict: PASS, the re-check is taken.** The plain count would not have met (c) itself: 0.804 (0.784 to 0.823).

- **The edge at 0.80.** The ceiling is 0.854 (41 of 48 saved gaps are below 0.2). The plain count's runs split: most are at the ceiling, 5.8 %
  gave up on a useful kind by bad luck and stayed there, which pulls the mean to 0.80 and widens the interval. With the re-check she
  looks at 99.8 % of the needed close calls (94.2 % before). 3 % of its runs are still under 0.80. About half of that is
  the luck of the draw (many wide gaps): 1.5 % of today's rule's runs are under it too, although that rule never gives up.
- **The price** is steady: about one useless case in ten for good, 2.28 against 2.33 right per 100 acts in the last three quarters.
  Today's rule is at 1.99 with 85 % useless looks.
- **How fast she comes back:** looks at 19 % of the newly useful stones in the first 20 trials, 75 % in trials 41 to 60, 84 % in 81 to 100.
  The same after 300 useless trials as after 60 (75.6 and 75.4 %), as intended. The plain count: 1 % and 0 %.
- **A new kind** starts as before (0.84 useful, 0.86 useless at the first meeting); in the last 10 of 30 trials 0.81 against 0.11.
- By hand beforehand: H 0.84, N 0.13, loss 0.04, resumed 0.9. Got 0.85, 0.10, 0.048, 0.98.

**Not solved: the opposite change.** After 100 useful looks at a kind that then turns useless, both versions keep looking (last 20 of 100
trials: count 0.80, re-check 0.84). A long good record outweighs many failures. The re-check only repairs giving up, not
over-confidence. This was reported outside the rule, and no further simulation is planned on this question.

Still a simulation: kinds are recognized without error, and "a look ends right 95 % of the time" is assumed. The change in `rei/`
is written down, not made: CHANGE-LOOK-VALUE.md.

## BACK-VIEW: is a mark on the back hidden from the front and plain from behind? PASS (2026-12-22)

Step 2 of DESIGN-LESSON6.md: `back_view_check.py`, frozen at 7f1dea3, run once on Verda in Godot at 256 px, 612 of 612 pictures, 165 s
(results/lesson6_views/back_view.json; raw pictures in rei-build/vb8). A first freeze, 0fdce03, never got past its smoke: the renderer's first picture
differs slightly from later ones, so the second freeze throws pictures away until two are identical (3 were needed).

| condition | needed | got |
|---|---|---|
| F1 hidden from all 18 start poses | 0 pixels | 0 in 72 pictures |
| F2 hidden on the walk to that stone | 0 pixels | 0 in 138 pictures |
| B1 plain from behind | slash at least 10 degrees steeper than ring | 24.0 (ring -5.3 to 5.7, slash 29.7 to 36.1) |
| W1 walk between the stones | no touch, 300 mm clear | no touch, 641 mm |
| S1 senses tell grey from dark, nothing about marks | all | all |

**For any lesson plan:** the look costs 38 to 54 acts, not the 28 assumed. While she walks to one stone, the back of the OTHER comes into
view in 6 of 8 walks, when she is 2.1 to 2.6 m from her target (reported, not judged): a mark can be seen without choosing to look.
**Limits:** geometry and rendering only. Nothing was learned or chosen, and dark stones were not seen from behind.
