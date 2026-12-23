# Metacognition: backward map of node 4

Written 2026-12-22 from main `68c6715`. Reading only: nothing was built or run. Evidence is development evidence.
Marks: **[code]** code read at a pinned commit, **[part]** paper read in part, **[abstract]** abstract or excerpt only,
**[ours]** our measurement, **[guess]**. No paper was read in full this time.

## For the owner, in plain words

Metacognition here means: REI predicts whether she will manage something, notices when that changes, says what she lacks, picks what to do
next, and checks whether learning worked. No claim is made about experience.

1. **The first thing missing is not prediction. It is an honest mark.** REI sees that a program fits the examples, not that it is
   right. Three of 11 learned procedures were wrong although every worked case passed. If she predicts her success and
   then marks herself with the same examples, she learns to be sure, not to be right. She needs test inputs that separate the right rule from
   its rivals, and someone who answers them.
2. **From a failure alone, I found no good method for saying what is missing.** Every failure looks the same from inside: the search ran out.
   People and programs that do this well look at a *solved* example, go through it step by step, and stop at the first step they cannot
   produce themselves. That step is the gap. REI should ask for the steps, not only the answer.
3. **Choosing between "search longer" and "ask" matters little today.** Six times more search opens 15 of 410 failures; her missing concepts open 300 of
   409. "Search briefly, then ask" is nearly right without any self-knowledge. Choosing matters once questions are limited, or when she must decide
   *what to study first*.
4. **Order:** honest mark, record of predictions, SELF-1, step-by-step replay, choice. SELF-1 can go ahead now, because an outside marker
   supplies its marks.

## 1. The corrected split

Three parts were missing from the draft (4-0, 4-R, 4a-cost), and three statuses change.

| part | needs | status | why |
|---|---|---|---|
| **4-0 honest outcome:** right, not only fitting | 1c-i to iii: rivals, a separating input, an answer | WEAK | the check in `experiments/CURRICULUM-2/fresh.py` needs the hidden rule and overstates: evens-then-odds passed 300 of 300, but 19 of 300 with negative items [ours]. `rei/study.py` can already mark rivals as contested; it has no answer |
| **4-R record:** the expectation written *before* the try, then outcome, work, library version | 4-0 | MISSING | traces and snapshots exist (`rei/observe.py`, `rei/counterfactual.py`); no stored expectation. One small build |
| **4a success** before trying | 4-R | WEAK, not missing | META1V2 predicts whether *one step* will gain or lose, and is in the default (244/9 against 243/9); nothing predicts solving the task [ours] |
| **4a-cost** work needed | 4-R, unfinished runs counted as unfinished | MISSING | EFFORT-1's budget predictor was positive on generated tasks, then flagged 0 dev592 tasks and failed (243/9 against 244/9) [ours] |
| **4b** estimate follows knowledge | 4a with library state as input | UNKNOWN | SELF-1 tests it with supplied concepts |
| **4c** what is missing | a solved trace, or a bound on her reach (section 3) | MISSING | 8 signals, AUROC 0.41 to 0.55 [ours] |
| **4d** choice | 4a, 4a-cost, 4c for "what to study" | WEAK, not missing | META1V2 is a learned choice, over one action only |
| **4e** did learning work | 4-0, plus a later use of the learned piece | WEAK, not missing | `rei/study.py` and `rei/admission.py` check agreement on her own probes, which is not correctness |

Dependencies: 1c → 4-0 → 4-R → 4a, 4a-cost → 4b → 4d. 4e is 4-0 applied after a lesson, so it comes early, not last. 4c hangs on 1b and on
the teacher, not on 4a.

## 2. Methods for each missing part

| part | method and evidence | what it assumed that REI lacks |
|---|---|---|
| 4-0, 4e | **Separating inputs from near variants:** change the learned program in one place, search for inputs where variant and program differ, ask only those [guess, from mutation testing]. **Agreement among many sampled programs** as confidence (arXiv 2210.00848, 2605.02611) [abstract] | an answer source. Agreement needs independent samples; REI's rivals come from one ordered search and can share a mistake |
| 4-R | **Expectation, then outcome, then symptom** (Cox and Ram 1999) [part]: contradiction and surprise are only defined against an expectation. MIDCA `abd41ab` [code]: `midca/metamodules/interpret.py:5,57` holds hand-written expectations, `:408` maps an anomaly to a repair by a fixed table, and `metaeval.py:15` `goal_achieved` is only `pass` | expectations written by people. This public architecture does not implement 4e at all |
| 4a | **Practice competence model** (arXiv 2402.15025) [part], `predicators` `5bd3f5b` [code]: `competence_models.py:75,125` tracks success per skill in cycles, a new cycle after each relearning (`:37,177`) | many noisy repeats of a fixed skill set. REI is deterministic: a repeat gives no information, only a changed library does. The cycle idea carries over, the repetition does not |
| 4a-cost | **Survival model** (arXiv 2007.02816) [part], code `0c7006a` [code]: an unfinished run enters as "at least this long" (`surrogate.py:186-206`), and the choice weighs the whole time distribution (`:107-147`). Throwing unfinished runs away was the worst option | training and test from one distribution. EFFORT-1 failed when moved from generated tasks to dev. 410 of 592 runs are unfinished, inside the paper's range (up to 73.5 %) |
| 4a drift | **Adaptive conformal update** (arXiv 2106.00170) [abstract], code `b7fff0c`, `ACCode.R:52,96` [code]: loosen or tighten after each error | the true outcome after every prediction (4-0 again). Gives a correct error rate over time, not a good estimate for one task |
| 4b | SELF-1 as planned; the count rule (s+1)/(n+2) in `engine/exnihilo/selfknowledge.py` is its baseline | a count does not unlearn a skill that became useless (LOOK-VALUE) [ours] |
| 4c | **Replay a shown solution** (Cascade, 1992) [part]; **proof of no solution** (section 3) | a shown solution; operators with sound abstract meanings |
| 4d | **Reservation value** (Weitzman 1979) [abstract]: with equal prizes, try options in order of p / cost. **Practice what lowers the cost of waiting tasks** `active_sampler_explorer.py:441-490` [code]. **Value of computation** (arXiv 1408.2048) [part]: one-step lookahead never thinks when it should not, but can stop too early | independent options, known p and cost. A deadline can make the ordering rule arbitrarily bad (arXiv 2610.13775) [abstract] |

Learning-progress curricula were read for `when-to-ask.md`. Our check adds a warning: after round 2 the signal moved on 3 of 21 topics and followed
library growth more than solving (CURIOSITY) [ours]. Progress needs separate probes with honest marks.

**Why earlier attempts failed, and whether that was measured**
- Eight signals (4c): measured. The stop label is identical on 410 of 410 failures and the best partial match is 0 at the median.
- ASK-SPEC (4c): measured. The missing piece matched on 25 of 300 (8.3 %, needed 30 %), falling from 13 of 58 with one missing concept to 1 of 103 with three.
  Better ranking of the same descriptions cannot pass that ceiling.
- EFFORT-1 (4a-cost): partly. It flagged nothing on dev592; a shift between generated and dev tasks is the likely cause, not a measured one.
- META-1 v1 (4d): it modeled what a step adds, not the wrong answers it prevents. Adding that in v2 passed.

## 3. What would have to exist for 4c

The eight signals describe **her run** or **the look of the task**. None describes the distance between the target and what her library can
build. The question put to them was also a weak one: 73 % of failures open with supplied concepts, so "yes" is nearly always a fair guess. The
useful question is **which piece**.

| information | who would produce it | verdict |
|---|---|---|
| **A. The steps of one solution**, as values without names, given after the failure | teacher or lesson pipeline; the ordinary search tries each step | **best method.** Cascade's authors: an impasse on an example line is probably a real gap, because the line shows the path is right; in unaided problem solving the first impasse is usually just a wrong path [part] |
| **B. Proof that nothing in her library reaches the target** | search core, plus a sound abstract meaning for each operator | weak for "what". It can say "not within this size", never which piece. See below |
| **C. A property all her operators keep but the target breaks** | operator signatures, extending `rei/relate.py` | the only proof type that points at a kind of piece. Untested; likely rare [guess] |
| **D. Labels from removing a piece she owns** and watching what fails | `rei/counterfactual.py` | training data for a predictor, not a signal at the time of failure |

**On proofs of no solution.** SIMBA `822ebfa` ends with "no solution" when its top-down queue is empty (`bidirectional.ml:1143`) and otherwise grows its parts;
Absynthe `d752fa4` drops a partial program whose abstract value misses the goal (`synthesizer.rb:44`) [code]. For bit-vector programs, a detector proved
5,581 of 30,310 generated problems unsolvable (18.4 %) and made one synthesizer 1.46 times faster (Kamp 2024, table 8) [part]. Three reasons this
does not give 4c:
1. In LANG-1 only 2 of 60 concepts were outside the language. A concept she lacks is usually a long program she *could* write, so an unlimited proof
   would be false. Only "not within size k" can be true.
2. She already has that certificate: all programs up to level 2 were ruled out on all 409 failures. Being constant, it separates nothing.
3. Those proofs use fixed-width bits; REI works on lists with learned higher-order bodies.

They may save search work. That belongs to node 1a.

## 4. The cheapest test that could kill each method

Numbers are proposals to freeze before any run. Work is in reference core hours, estimated from task count times allowance; at the rate in `when-to-ask.md`
(about 15 h for under $3) every row is under $3. "Custodian" means the session allowed to read concept files; REI and this session get counts only.

| part | test | dead if | cost |
|---|---|---|---|
| 4-0, 4e | The 11 procedures of CURRICULUM-2b and the 12 of CURRICULUM-2. Make one-place variants, pick at most 5 separating inputs each, the runner answers from the hidden rule. **Wait for RULE-CHECK first**; if it already answers this, skip | it misses any of the 3 known wrong ones in 2b, or accepts more than 1 of the 3 inexact ones in 2, or rejects any procedure that is right on a wide fresh check | minutes of work; half a day of building |
| 4a | Leave one family out on saved dev592 outcomes: predict right or not from visible features, before solving | squared error not at least 10 % below the base rate, or AUROC under 0.70 | under 1 h |
| 4a-cost | Same rows, survival model against the simple rule "stop at the time by which 95 % of past solves were done" | it saves less than 10 % more work at equal solves | minutes; no solver run |
| 4b | SELF-1 stage 1, under its own frozen rule | its rule | its plan |
| **4c** | 100 failures that own concepts open (custodian draws them, stratified by number missing). Give each step's inputs and output values, without names; she tries each step for 10 s. Steps she solves become her own entries; the steps she fails are her claim. Then supply only the concepts of the claimed steps. Control: the same number of steps drawn at random | claimed steps open under 80 % of the 100, **or** the claim covers over 75 % of all steps, **or** the lead over random is under 20 points | about 2 h |
| 4d | From recorded outcomes: which concept to study first, by number of waiting failures it opens, against random and against most-frequent-family order, for a quota of 6 | under 1.2 times the failures opened by the better control | minutes if per-concept outcomes are saved, else about 5 h |

Two notes on reading them.
- **4c tests locating, not learning.** From examples alone she acquired 4 of 12 hard concepts (ASK1-PRETEST), so a located gap still needs node 1. A step she
  solves within 10 s was never the gap; a step she fails is the lesson to ask for.
- **4d, search or ask, needs no test now.** With free questions, a perfect chooser can add at most the few tasks that search opens and asking does not:
  no more than 15 of 410. With limited questions, perfect ranking lifts the hit rate from 73 % to 100 %, at most 1.36 times.

## 5. Critical path

1. **4-0, a separating input with an answer** (shared with 1c). 4-R, 4a, 4b in use, 4d and 4e all wait for it. RULE-CHECK is the first evidence.
2. **4-R, the written expectation with library version.** Small, no research risk, but useless with dishonest marks.
3. **4b by SELF-1.** Independent of 1 and 2 at this stage because its marks come from outside. If it fails, treat 4a as a guess of task
   difficulty only, and keep 4d a fixed rule.
4. **4c by step replay.** Independent of 1 to 3; it waits only for solutions given as steps. It feeds node 1b, so it is the part most likely to raise solving [guess].
5. **4a-cost and 4d**, last: least to gain while the fixed rule is this close to the best choice.

If only one new thing is built, I recommend **the 4c step replay**, with RULE-CHECK continuing beside it.

## 6. Limits

- Not found: a paper that finds a missing library function in program synthesis from a failed run alone, or one that does the step replay for
  programs. The search was short, so this is not proof that none exists.
- Cascade models physics students and relies on 44 general rules given by its authors; stuck, it can also invent a wrong rule.
- The 73.3 % comes from exact supplied concepts, an upper bound. All numbers are on dev592 or same-vendor lessons.
- `predicators`, MIDCA (MIT) and Absynthe (BSD-3) could be reused with notice. SIMBA and the survival code are GPL-3.0 and the conformal code has no
  license: ideas only, no copying.
