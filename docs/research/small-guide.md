# SMALL-GUIDE: a small, cheap guide for REI's program search (2026-12-22)

**Status:** research and plan. Nothing was run on search data. The plan (section 5) was
accepted on 2026-12-22 and is carried out inside FILTER-1 and GUIDE-2.
Brief: `D:/Repos/rei-build/briefs/small-guide.md`. Background, not repeated: `how-others-scale-search.md`.

**Sources.** Five research subagents wrote notes from code at pinned commits, in [`small-guide/`](small-guide/):
A game engines and Levin search, B compression, SAT and provers, C high-dimensional vectors, logic networks and e-graphs,
D evolution, algebra and biology, E pruning and one-way distances. Six scouts of the main session swept the newest papers
(`D:/Repos/rei-build/scouts/`).

**Labels.** [code] read in a repository; [paper] the authors' claim; [record] a committed REI result; [inference] mine.
"(checked)" means I verified it at the source myself, beyond the note that reported it.

## 1. For the owner (plain words)

**The question was wrong in a useful way.** We asked for a smaller guide that picks the next step as well as the big
networks. Two findings changed that:
- The big networks do less than their fame suggests. They never choose which operation to use; they only choose its
  ingredients, mostly by comparing each ingredient with the wanted answer. Much of their success comes from ordinary
  bookkeeping around them.
- The strongest recent results without big networks do not guess better. They **rule things out**, or look up the missing
  piece directly.

**The unused idea I would test first: operator cards.** When REI learns a new operation, she runs it a few thousand
times on random inputs and writes down what is always true of it: "the result is never longer than the input", "every
number in the result was already in the input", "the result is sorted". That takes under a second and needs no training.
During a search, the card says at once which ingredients can never give the wanted answer, for thousands of ingredients at
a time. Each part is known: software engineers mine such facts, databases use such indexes, chip designers filter this
way. I found nobody who builds the card at the moment a system learns a new operation.

**The same card also works as a guide.** "Always true" rules out; "usually true" ranks. One small table does both, grows
with REI's vocabulary, and never needs retraining.

**The best non-neural guide to compete with it** comes from a DeepMind paper of 16 December 2026: small tables decide what
to try next *and* which half-finished result deserves more time. On hard Sokoban puzzles, the second part cut the search
about tenfold for the same training time, on one ordinary computer. It has only been shown on puzzles.

**What to be sceptical about.** REI once ran almost five times faster and still got no level deeper. So a saving of two or
three times is not worth building. My bar is at least five. Most ideas will probably miss it, and the test is designed to
show that for a few dollars.

**What happens now:** two other sessions test this on recorded searches, filters first. It changes nothing in REI until
an idea clears the bar.

## 2. What the big guides really learn

Read in CrossBeam (`c43cb52`) and LambdaBeam (`61986dc`), plus `how-others-scale-search/notes-A-guidance.md`.

| function | learned? | where |
|---|---|---|
| which operator | **No.** The loop visits every operation in turn, each round | [code] notes A-guidance 1.1, 2.1 |
| which arguments | **Yes.** One pointer per argument position over the values built so far; an LSTM carries the earlier choices | [code] `crossbeam/model/op_arg.py:26-49, 64` (checked) |
| how close is this value to the target | **Yes, but the input already says it.** Values enter as property signatures computed *against the output*, plus a character LSTM for strings | [code] `crossbeam/model/encoder.py:270-327` (checked) |
| do not repeat yourself | **No.** Deduplication by outputs, and sampling argument lists without replacement | [code] notes A-guidance 1.1, 2.1 |

**How much is the ranking worth?**
- CrossBeam trained on uniformly random argument lists is "worse than normal CrossBeam but better than all prior
  approaches" [paper, figure only]. The training distribution matters less than the loop around the model.
- BUSTLE's model is a 25-10-1 network [code]. It only delays values.
- PCCoder without intermediate values: 4 % against 83 % [paper, tabled]. Seeing executed values matters most.

**So the function to replace is small:** score a value for an argument slot from its relation to the target, the operator
and the other arguments. **[inference]**

**REI's own facts point the same way.** [record: FAILURE-PROFILER RESULT.md, `claude/failure-profiler-freeze`]
- The stages that work backward from the target (deduce, compose1, const1) made 763 of 919 finds with about 36 % of the
  work. Blind enumeration (bidir) made 81 with 22 %. *Caution:* the backward stages also run early, so they get easier
  tasks. This is a hint, not proof.
- On failures the best partial match is 0 visible cases at the median. Any signal that needs a solved example is silent.
- A native candidate costs about 2 to 5 microseconds. A guide that scores every tuple must cost far less than that, or
  score each *value* once.

**A warning that sets the bar.** Applying 5,231 certified rewrite laws skipped 11.5 % of candidates and gained +0.1 valid
per family; PULSAR's 4.8x speedup completed no additional level. [record: `docs/imported/exnihilo/RESULTS.md`, OB2;
note C] Each level is several times larger than the last, so a constant factor below that growth buys no full level.
[Later the same day: Amendment 3 sets the ranker bar at 5 times, with the reason in the protocol, v4.]

## 3. Survey

Fourteen fields. "Evidence" is the best case of a small method beating or matching a big one *inside a search*.

| field | best evidence | fair? | verdict for REI |
|---|---|---|---|
| **Levin search with tables** (A) | Root-LTS: 20,560 -> 1,951 expansions on Boxoban Hard, 34 vs 38 min of training, same contexts and machine (checked in the paper's Table; code `378fe67` read). LTS with tables beats the neural version by 1.2 to 5 times in expansions | Yes for both ratios. Puzzles, fixed actions, hand-made contexts | **Candidate 3** |
| **Theorem proving** (B) | ENIGMA: boosted trees solve 24,347 problems, a graph network 23,262, no guide 14,966; one core, 10 s each; 40 min of CPU training against about a day on 4 GPUs. The network was *more accurate* | Yes at evaluation | **Candidate 4.** Also a lesson: judge guides by solves, not accuracy |
| **Logic resynthesis** (scout 5) | Filtering arguments by a necessary test, then pairing survivors: 1,589 problems against 1,248 for enumeration, 0.34 vs 0.28 s (checked) | Yes. Pools of about 14 values | **Core of candidate 1** |
| **One-way distances, Merlin** (D, E, scouts) | 697 -> 711 of 730 by pruning, 718 with learning (checked) | Own ablation: yes. Against rivals: no, 4 to 5 threads against single-threaded tools (note E) | Mechanism in candidate 1; distances there are hand-written |
| **Invariant mining (Daikon)** and **bitmap indexes** | Not used inside a search | n/a | **Core of candidate 1** |
| **Fitting during the task, COGS** (scout 5) | tasks solved: 550 with a model learned during the task, 535 by size order, 552 with a hand-written score (checked) | Same solver and limit | **Candidate 2** |
| **Tiny reasoners** (scout 3) | FrugalCube: a 0.22M network trained in 45 min on a laptop beat large RL systems at circuit synthesis; a wider beam helped more than a bigger network [scout, not checked] | Invertible moves, one fixed goal; REI has neither | Lesson kept: score all operators once per value, not per combination. Recursive networks are a dead end |
| **Compression** (B) | None in a search. Mixers need an answer after every prediction; REI gets one only when a task is solved | n/a | Dead end as a guide |
| **SAT** (B) | LRB 1,279 against 1,179 for VSIDS. NeuroCore's gain was matched by resetting activity *at random* | Yes | Bandit reward is empty here (median match 0). Arm only |
| **Game engines** (A) | History tables; NNUE | Not transferable: a value is not a small edit of its parent, and there is no deep-search teacher | Dead end, except novelty history as an arm |
| **High-dimensional vectors** (C) | ARC-VSA: 0.854 against 0.782. But without any vectors, the same search scores 0.823 (checked) | Counts proposals, not time | Vectors dead end. Restarting from a partial result is what works, and is in candidate 3 |
| **Logic-gate, Tsetlin, lookup networks** (C) | Tie small networks at equal features | Yes | Dead end: they speed up inference, which is not our bottleneck |
| **E-graphs** (C) | COGS: e-graph 380 tasks, value grouping 535 (checked) | Yes | Dead end, and REI measured it (OB2) |
| **Evolution** (D) | Lexicase; approximate equivalence (SyMetric) | GP only; hand-made distances | Arm only |
| **Compressed sensing, Boolean Fourier, group testing** (D) | None usable | n/a | Dead end: they need linear operators or new queries |
| **Biology** (D, `mushroom-body.md`) | None in a search | n/a | Mushroom body as an arm, at the owner's request |

**The pattern.** Three independent lines (chip design, string and bit-vector synthesis, REI's own profiler) favor removing
and joining over ranking. Where ranking won, the model was a table or a tree, trained on the system's own search.

## 4. Candidates

Ranked by expected value per dollar. Candidates 1 and 2 share one table and could ship as one component.

### 1. Operator cards: mined facts, bitset join (not neural; the unusual combination)

- **Replaces:** functions 2 and 3, ruling out instead of ranking.
- **Mechanism:**
  1. When an operator or library entry is learned, run it on about 2,000 random typed argument tuples.
  2. For each argument slot, test about 40 fixed relations between argument and result: length, set and multiset
     inclusion, prefix, suffix, subsequence, maximum, order, parity, elementwise bounds. Keep those never violated and
     not trivially true.
  3. In a search, compute each pool value's relations to the target once. Store one bitset over the pool per (relation,
     example).
  4. For an operator, AND the bitsets its card requires. Only survivors are paired; the second argument is then filtered
     by what the first leaves open (remaining length, remaining elements).
  5. For element bodies the "relation" is exact: a bitset of bodies F with F(x) = y, ANDed over the list's positions.
- **What REI already has, and what is new:**

  | | REI today | new here |
  |---|---|---|
  | invertible operators | exact inverse, then lookup (`engine/exnihilo/backward.py:232`) | nothing; keep it |
  | max, min, multiply | forced values, posting-list intersection (`rei/compose1.py:339`) | nothing; keep it |
  | length | index in guarded passes (`backward.py:352`) | one of about 40 relations |
  | no inverse: filters, dedup, sort, mod, take, drop, intersect | paired blindly | **filtered** |
  | new library entries | no witness until one is acquired and certified | **a card at acquisition** |
  | element bodies | scanned one by one (`rei/deduce.py:113` `find_body`; `search.py` `[op, F, p]`) | **looked up** |
- **Evidence:** logic resynthesis and Merlin's pruning ablation above, both with hand-written tests. For mined ones:
  none, so this is a bet on the mechanism.
- **Prior use:** Atlas (CAV 2018, arXiv 1804.04152) learns abstract domains for a *fixed* language offline; Merlin,
  Synthphonia and Blaze hand-write theirs. I found no prior use of facts mined per operator at the moment it is learned,
  after searching invariant detection, learned component specifications, abstract transformers, derived witnesses and
  property-based testing (web, and arXiv newest first).
- **Cost [inference]:** a card takes under a second and about 1 KB. A query over 4,096 values is 64 machine words per
  bitset, so about a microsecond for a dozen bitsets. No training.
- **New operator:** gets a card immediately. An operator with no useful fact is searched as today.
- **Plugs into:** a card builder beside `rei/value_pool.py`; the join in `rei/compose1.py` `stage`; the body index in
  `rei/deduce.py` `find_body`.
- **Likeliest failure:** it acts mainly on the *last* step, because only the target's relations are known. If the last
  level is not where the work goes, or survivors stay above a tenth, it gains less than one level, like OB2.
- **Safety:** a mined fact can be false. Zero violations in 2,000 runs bounds the rate at about 0.15 % (95 %) *on the
  inputs tried*. So cards defer candidates; they never delete them.
- **Tried before?** No. The backward witnesses are the closest.
- **First test:** filter track, section 5.3, run by FILTER-1.

### 2. Soft cards: the same table, counted instead of thresholded (not neural)

- **Replaces:** functions 1, 3 and 5; ranks operators and arguments.
- **Mechanism:**
  1. Keep the counts behind the cards: how often relation r holds between an operator's argument or input and its result.
  2. Score a choice by naive Bayes: how much likelier the observed relations are under this operator than under any.
  3. During a task, every value REI builds is a solved task whose last step is known. Add those counts at once.
  4. Apply the counts to the real target.
- **Evidence:** COGS (550 against 535 for size order, fitted during the task). MaSh's naive Bayes and nearest neighbors:
  60.3 % against 48.5 % for a hand-made filter on one corpus, worse on another [paper, note B]. Modest.
- **Cost [inference]:** additions and table lookups, once per value and slot; tens of KB; no training.
- **New operator:** its counts come from its card.
- **Plugs into:** NEURO-A's cost tiers (`NativeEnumerator.OP_COST`) for operators; the order of `compose1`'s survivors.
- **Likeliest failure:** self-made values do not resemble real targets, so the counts learn only shallow steps. Also, the
  signal overlaps GUIDE-1 (neutral) and NC2 (+2). What differs: per-operator counts, no fixed vocabulary, in-task data.
- **Tried before?** NEURO-A did the same job with a network (+5 at work, parked). It needed retraining.
- **First test:** ranker track, section 5.3.

### 3. Context tables with restart weights (Root-LTS, adapted; not neural)

- **Replaces:** functions 1 to 5, and adds one REI lacks: *which built value deserves its own budget*.
- **Mechanism:**
  1. A context is a small discrete key: operator family, slot, and a few relation bits of the child against the target.
  2. Each context row has one weight per operator (what next) and one extra number (how promising as a restart point).
  3. A candidate's cost is the smallest, over its promising ancestors, of steps since that ancestor divided by (its
     weight times the probability of the steps).
  4. In REI's level loop this is a level offset: a promising value is treated as if it were cheaper.
  5. Both parts are fitted together with a convex loss, on REI's own solutions.
- **Evidence:** the strongest search result in this survey, and very recent; authors' own, unreviewed, puzzles only.
- **Evidence against, from REI:** G2, a grammar of (parent, slot, child) tiers, went from 70 to 108 of 160 on its own
  distribution and **did not transfer** [record: `docs/STATE-OF-REI.md:34, 67`]. G2 ignored the task. Contexts that
  include the relation to the target are the reason to try again.
- **Cost:** about a microsecond per value in C [code, `clib/softmax.c:198-233`; inference for REI]; a few MB; CPU minutes.
- **New operator:** a new column that starts from its card's counts instead of zero (my extension; theirs is fixed).
- **Plugs into:** per-value level offsets in the native enumerator. This needs a native change, the most work of the four.
- **Likeliest failure:** the bound assumes a tree, while REI shares values; and true stepping stones may look like any
  other value.
- **Tried before?** G2 (half of it, blind to the task). DeepCoder-style restarts, no.
- **First test:** ranker track, with and without the restart column (GUIDE-2 builds it).

### 4. Boosted trees on nameless features, trained in rounds (ENIGMA's recipe)

- **Replaces:** functions 1, 3 and 4.
- **Mechanism:**
  1. Describe a (value, slot) by its relations to the target, its type and size, and the operator's *card*, never its name.
  2. Train small trees on values that were on a solution path against values that were not.
  3. The model only sorts values into "good" and "rest"; size breaks ties [code, `che_enigmaweightlgb.c:333-336`
     @`65490f2`, checked].
  4. Half the budget keeps today's order, so nothing becomes unreachable.
  5. Solve again with the model, add the new solutions, retrain. ENIGMA's gain grew over three rounds: 38, 58, 63 %.
- **Evidence:** the fairest large comparison found, above. Hiding names is what let it work on new symbols (checked,
  `che_enigma.c`).
- **Cost [inference]:** a few microseconds per value, once; under 1 MB; CPU minutes.
- **New operator:** works at once, because the model never sees names.
- **Plugs into:** the value pool's `score` hook (`rei/value_pool.py:57`).
- **Likeliest failure:** REI has thousands of training problems where ENIGMA had 57,880.
- **Tried before?** GUIDE-1 (logistic, no operator description, no rounds): neutral. NEURO-B is close; this must beat it.
- **First test:** ranker track. It should also beat logistic regression on identical features, or the trees add nothing.

### 5. Join every new value, not once (Merlin's loop with REI's own inverses; not neural)

The cheapest test of all, so it should run first even though it ranks last on expected size.

- **Replaces:** nothing. It removes a blind spot in REI's search (checked, `rei/solver.py:473-497`):
  - `_bidir` enumerates for 20 % of its time, runs the backward join **once**, then enumerates for the rest.
  - Values built after that point are only tested for *being* the answer. They are never joined with a partner.
- **Mechanism:** when a value is built, compute the partner each invertible operator would need, and look it up on the
  first example; verify hits on all. Merlin does this for every new value (`ConcatBottomUpDeduction.cpp:45-73`, checked).
- **Evidence:** no isolated number. compose1 already joins its own, smaller pool, so part of the gain is taken.
- **Cost [inference]:** one hash lookup per new value and invertible operator. No training.
- **New operator:** only with a certified inverse, or with a card (candidate 1).
- **Likeliest failure:** few REI solutions end in an invertible operator whose parts appear late.
- **First test:** repeat the backward join at 40, 60, 80 and 100 % of the stage at the same total work, on failed tasks.
  **Go:** at least +5 of the 724 development tasks, no set down more than 2. **Cost:** under $1.
- **Owner:** FILTER-1, which touches the same code.

The mushroom body runs as one arm of the ranker track, at the owner's request. Lexicase, bandit and novelty history were
dropped to keep the limit of five arms.

### How they would work together

They act at different points, so they can be stacked. Candidate 5 is the loop in which 1 is applied:

```
new operator learned -> card (1)
search:  candidate (operator, arguments)
   card rules out what cannot work (1) -> survivors joined through bitsets (1)
   -> survivors ordered by counts (2) or trees (4)
   -> budget split between promising values (3)
task solved -> counts, tables and trees updated
```

- **Expect less than the product.** 1, 2 and 4 all read relations to the target. Once cards remove the hopeless, ranking
  has less left to do. The bake-off therefore tests filter alone, ranker alone, and both.
- **2, 3 and 4 are rivals** for the same place. At most one of them ships.
- **Smallest useful system:** cards plus soft cards. One table, no training.

## 5. The guide bake-off (plan only)

**Question.** Does any small paradigm shrink REI's search by enough to reach a new level, on families and operators it has
not seen? Everything runs outside the solver, on recorded searches.

### 5.1 Data and split

Fixed in [`small-guide/BAKEOFF-PROTOCOL.md`](small-guide/BAKEOFF-PROTOCOL.md) and shared with GUIDE-2; the split is code
(`experiments/SMALL-GUIDE/split.py`). In short:
- 600 worlds of 5 generated inputs, enumerated unchanged and recorded, duplicates included.
- Any behavior first reached at depth 3 or more can become a target. Any step on any derivation counts as right.
- Parts share neither a program family nor a world. Four base operators and 16 taught entries appear only at test.
- A second test set holds REI's own solutions to generated tasks, because random targets may be unlike real ones. A guide
  that wins only on random targets does not pass.

### 5.3 Tracks, owners and bars

Decided by the main session on 2026-12-22, before any result. Details and exact definitions:
[`BAKEOFF-PROTOCOL.md`](small-guide/BAKEOFF-PROTOCOL.md) v4.

| track | runs as | bar |
|---|---|---|
| **F, filters, first** | FILTER-1's replay (native) | one more level completed on at least 25 % of replayed failed searches at the same charged work, or 5 times less charged work for the same levels; no true ingredient lost |
| **R, rankers** | GUIDE-2's offline step (neuro-a) | at least 5 times less work until the target is built, guide time charged, on unseen families; better than G2 and operator frequency |

- **g** is the measured growth from one completed level to the next, reported before any arm; it is not a bar.
- **Ranker candidates, five at most:** GUIDE-2's trained tables, its in-task learning, soft cards, nameless boosted trees,
  and the mushroom arm (random or learned expansion, against no expansion and a dense one of equal cost).
- **Recall and microseconds are descriptive.** ASK-RETRY's share of real failures that open at 6 and 60 times the work
  says what such a factor would buy.
- **Code from here:** `experiments/SMALL-GUIDE/cards.py` (operator cards), `arms.py` (the three arms GUIDE-2 lacks),
  `split.py`. Tested; not run on search data.
- **First look at the cards** (mining only): 0.13 s per operator in Python. They recover what one would write by hand, for
  example `d_take` gives a prefix, `intersect` gives distinct elements of both lists, `d_mul` is divisible by both
  factors. `add`, `sum` and `d_product` get no fact and stay unfiltered. No fact was violated in over 8,000 fresh runs
  drawn from the same input generator.
- **Together:** the best filter and the best ranker are combined only after each has passed alone.

### 5.7 What it cannot show

- Recorded searches stop at a fixed size, so a guide that dives deeper is undervalued, and distractors beyond the record
  are missing. Both are reported as "outside the record".
- Random targets favor guides trained on random targets. Hence the realism check.
- Track F measures the last step best. It says little about long chains.

## 6. Limits

- Nothing was measured on REI. Every cost marked [inference] is an estimate.
- Outside evidence comes from puzzles, provers, circuits and string tasks, not from lists with a growing library.
- One subagent claim was wrong when I checked it (note E, corrected there). Claims not marked "checked" carry that risk.
- arXiv limited automated queries, so the newest-first sweep is incomplete.
- The scouts' claims I did not check myself are cited as theirs.
