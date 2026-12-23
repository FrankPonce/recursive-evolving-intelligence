# Lesson 6, design: look because something cannot be seen from here (proposal, 2026-12-22; no code, nothing frozen)

**Question.** Does REI move to another viewpoint when, and only when, it can settle her choice? Lessons 2 to 5 made marks hard to
read; a better eye beat every one. Here the mark is plain to read but, for some stones, on the back. No picture is tuned.

**Is the look decision the broken part? Half of it.** The trigger works: with nothing to tell the stones apart she looked in 41 of 48
trials, with readable marks in 0 of 48 (lesson 2). The value does not: those 41 looks could not help, 20 of them flipped her
choice. She values a look by how much it moves the gap between her options, not by whether she then chooses better, and she
keeps one number for everything (0.3 built in, then a running mean): enough useless looks would end the useful ones too. **So test the value first, without Godot (step 1).**

**What she knows before looking.** Two things, neither a hint about the answer. (a) From her own movement: from which directions she
has seen each stone. Any solid thing has an unseen side, so "seen from the front only" is always known. (b) From
experience: what happened with stones that looked like this. A blank front is not "no mark": in teaching, blank grey stones chime
half the time, so the honest prediction is 0.5, and she has walked round some and found the mark. Blank dark stones have nothing
behind either. The kind (grey or dark) is in her structured senses. Blank thus means "not visible from here" for one kind and
"nothing to find" for the other, and only experience tells her which.

**Trials**, two stones, one chimes:

| type | front | back | a look is |
|---|---|---|---|
| V, grey or dark | ring / slash | blank | wasted: she can already choose |
| H, grey | both blank | ring / slash | needed: without it 50 % |
| N, dark | both blank | both blank | useless: 50 % with or without |

One visible and one blank stone is left out: it needs a different inference ("then it must be the other").
**The look:** walk between the stones (2 m free), turn round 2.5 m behind them, see both backs at once: about 5 m, 28 acts, against
about 30 for a whole trial now. She must keep what each view showed; a choice uses the most telling view of each stone.
**Arms**, forks of one taught mind: own; never; always; covered (H with the back marks hidden: expect 50 % and no gain); and
fixed, today's rule with 0.3, to see whether learning the value adds anything.
**A pass needs:** own near always on H and far above never; own looks rarely on V; own looks clearly less on N than on H, which look
alike except for the kind; own better per act than always and than fixed.

**Her own doubt as the trigger.** Keep "the options are close", then multiply by a learned value: how often, for stones like
these seen from the front only, a look has turned an unsettled choice into a right one. Learned from the outcomes of touches after
a look, per kind of view, starting at the built-in guess and moving with experience. Teaching must therefore contain looks
(a few H and N stones shown from behind as well), which no lesson so far did.

**Main risk: a trivial rule passes.** "Blank, so walk round" solves V and H without weighing anything. Only N can expose it. If she
looks on N as often as on H, the lesson shows a reflex, whatever its score. Second: a wrong guess about how many looks she needs to
learn the value. Third: the walk brushes a stone and rings it early (any touch before the choice voids the trial).

**Cheapest checks, in order; each can stop the project.**
1. *Look value in numpy, no renderer, minutes.* Predictions drawn from the saved trials (marked: gap 0.5 to 1.0; blank: 0 to 0.4) and the
   three trial types with their costs. Compare fixed 0.3, "blank, so look" and the learned value over a few hundred trials. **Stop if**
   the learned value does not cut looks on N to under half of those on H within about 20 looks, or gains nothing per act over
   fixed. Then the decision needs a new idea and no lesson is built.
2. *View check, Verda, about a minute.* From every start pose no pixel of a back mark is visible, and from behind both are
   measurable at least 10 degrees apart. **Stop if** any back mark shows from the front.
3. Only then a plan with a frozen rule, and a pilot on development seeds.

**Not claimed even by a pass:** that she looks round things in general, or invents the action. The walk is taught; what is tested is
whether she decides well when to use it.

## Step 1 frozen (2026-12-22, before its result): `look_value_sim.py`

Counts, seeds, costs, learning settings and the stop rule are in the script's docstring. Added at the main session's request: an arm
that only counts, per kind, how often a look ended right (`rate`; preferred if the learned value is no better); a stretch of useless
looks followed by useful ones; and a kind she has never met.

**Correction to this design.** "Better per act" cannot be asked of looking itself. A look costs about as much as a trial, so even where it
is needed it hardly pays per act (0.95 right in 58 acts against 0.50 in 30), and never looking scores well by that measure. It
only serves to compare ways of deciding that all look on H. A lesson 6 plan must say why the right choice is wanted there.

**If step 1 passes**, the code that would change, not before the main session agrees:
- new `rei/look_value.py`: the passing arm as a class. Its inputs are a key for the kind of view, the gap between the options, whether she
  looked and whether the touched thing did what she wanted. No picture, renderer, EDEN name or trial type; importable alone.
- `rei/inhabit.py`: `look_value` asks it instead of using `look_shift`; `_touch` reports the outcome to it; `_after_look` stops
  updating the running mean; `to_state` / `from_state` carry it. Minds saved earlier keep today's rule.
The key would come from her structured senses (shape, colour, size) and the gap, so any environment that gives things a look can use it.

## Step 2 frozen (2026-12-22, before any rendered picture): `back_view_check.py`

The rule, the poses and the controls are in the script's docstring, frozen in the commit that adds this section. In short: 0 pixels may
change when a back mark is added, from all 18 start poses and at every third act of the walk to the stone she chooses; from
behind every mark is measurable and slash and ring are at least 10 degrees apart; the walk between the stones keeps 300 mm
clear; grey and dark differ in her structured senses. A missing picture, or two different pictures of one unchanged scene, makes the check void.

- **The mark** is now a patch on one face, 40 degrees to either side of its middle, 0.10 of the height thick, slash at 38 degrees. Marks of
  earlier lessons go all the way round the stone and are drawn as before.
- **If it fails:** one geometry change, once, and only for a back mark seen from the front (F1, F2): 40 becomes 30 degrees. Then the
  whole check runs again. Any other failure ends lesson 6 in this form.
- **Known before freezing.** The stone is drawn with nine flat sides and the patch stands slightly proud of them. Computed for
  that shape, paint would show up to 128 degrees round from the worst start pose (127.5 on the walk to that stone); the patch begins
  at 140, so the margin is 12 degrees. The code and the walk were developed on the laptop with a stand-in eye (`sketch_eye.py`), which passes: gap 37 degrees,
  least clearance 641 mm, 38 to 54 acts for the walk with the turn. The clearance and the senses do not depend on the renderer, so
  W1 and S1 are expected to pass; only F1, F2 and B1 are open. The walk costs more than the 28 acts assumed above.
- **Not checked:** the other stone's back while she walks to the one she chose (reported only), dark stones from behind, and whether
  her learner can tell the marks apart from there.
- Run: `SMOKE=1 bash experiments/EDEN-3D/verda_lesson6_views.sh`, then the same without SMOKE.

**Amended after the first smoke (2026-12-22; frozen again before any judged run).** The smoke at 0fdce03 on Verda ended void; the full check
did not run and nothing was judged. The first picture of the renderer's life differed from the second in 65,520 pixels by at most 5 of
255 levels; every later pair of the same scene was identical. Probably the sky or ambient light is not ready yet (inferred, not shown). The check now
throws pictures away at the start until two in a row are identical, at most 10, else it is void, and records how many it took. The
rule, poses, marks, thresholds and the one allowed geometry change are the same. Also seen in that smoke, not a verdict: back marks
0 pixels outside that first pair, front marks 49 or more, ring -4.0 to 4.3 degrees, slash 30.0 to 35.1, clearance 641 mm.
