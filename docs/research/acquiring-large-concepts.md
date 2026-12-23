# Acquiring concepts too large for one search (backward map, node 1)

**Status:** node 1 merged (2026-12-22): 1a (neuro-a), library learning and curricula readings, 1b, 1c, 1d from the other agents
(key claims checked in code where custody allows), and one ranking.

**Owner of node 1:** neuro-a. Map and method: `rei-build/briefs/backward-map.md`.

**Labels on every claim:**
- [code]: read in code at a pinned commit;
- [paper]: full paper read;
- [abstract]: abstract only;
- [ours]: our own measurement, with its record;
- [guess].

## For the owner (plain words; to be finished with the ranking)

REI's search can be thought of as climbing a ladder, one operator per rung. Each rung has 16 to 70 times more programs
than the one below [ours]. With today's budget she climbs about three rungs. A concept whose shortest program needs ten
rungs is therefore out of reach by a factor of millions, and no amount of extra time or better ordering closes that gap.

Size is not the whole story, though. Some concepts she misses have short programs (6 to 11 nodes) of a form her search
does not build well: window, filter and index bodies [ours, via dream1's review]. Extra work helps a little on single
concepts (6 times the work opened 10 of 62 single-concept tasks) and almost not at all on composed ones (3 of 311)
[ours, ASK-RETRY, split by dream1].

What can work is making the ladder shorter:
- give her named steps, so a whole sub-program counts as one rung;
- or meet in the middle, with search from both ends.

Both need the right pieces to exist and to be found without flooding the search. Earlier tries flooded it.

## Node 1, split again

The map split node 1 into 1a (search reaches the concept), 1b (split it into parts she can solve), 1c (choose the right
rule among rivals) and 1d (learn from failed tasks).

**Correction:** 1a is not a separate capability that better search can fix. How far search reaches is set by how many
levels the concept needs *in her current vocabulary*. So 1a splits into:

| part | what | status |
|---|---|---|
| 1a-i | the steps that shorten the concept exist in her library | depends on 1b and 1d, and on the teacher |
| 1a-ii | they are offered to this task without crowding out the rest | node 2b |
| 1a-iii | within the levels she can afford, the right candidates come early | guides: a constant factor, GUIDE-2b running |
| 1a-iv | search meets the concept from both ends or in parts, so the levels needed per search are halved | bidirectional search and decomposition, partly in REI |
| 1a-v | the concept's FORM is one her search builds: element-function bodies (window, index, filter predicates) come from fixed pools, so a short body outside them is unreachable at any depth | added after dream1's review; status WEAK (LANG-2b body induction found new forms alone, F 1 to 5 of 36, but cost exams in streams) |

Only 1a-iii is "better search"; it buys a constant factor, at most one level. 1a-i, 1a-ii and 1a-iv change the number of
levels. 1a-v changes which programs exist at all.

## 1a: why her search does not reach large concepts

### Measured reach

| fact | value | source |
|---|---|---|
| growth per level, base vocabulary | 16.6 (into level 3) | [ours] GUIDE-2b smoke, completed levels |
| growth per level, with the 64 taught entries | about 41 to 70 | [ours] GUIDE-2b smoke and the 6-world toy |
| executed candidates within 10 reference s, if all of it went to candidate execution | at most about 185,000 (5.4e-5 s each, `rei/work.py` RATES) | [code] [ours] |
| bidir's forward share of a solve | 0.3 × 0.2 of the allowance (`rei/solver.py` DEDUCE, BIDIR, FORWARD), about 0.6 s, so about 11,000 candidates | [code] |
| level sizes, base vocabulary on 5 list inputs | 32, 774, about 12,800, about 210,000 | [ours] GUIDE-2b |

**Consequence:** within one 10 s solve, the forward search completes level 3 and part of level 4, programs of about
3 to 4 operators. That is about 7 to 10 nodes with leaves [ours, from the level sizes].

### What the records show

- **ASK1-PRETEST:** concepts with witnesses of 6, 6, 10 and 22 nodes were acquired from 8 examples. None larger than
  22 nodes was, although the witnesses' operators were offered [ours].
- **Budget:** 60 times the budget added one concept [ours, ASK1-PRETEST]. Six times the work opened 15 of 410 failures
  [ours, ASK-RETRY]. That pools two things (dream1's review): 10 of 62 single-concept tasks (16 %), against 3 of 311
  composed L2 and L3 tasks (1 %). More work is weak for composing, but not negligible for acquiring.
- **Witness size is a poor measure of difficulty:** H09 (witness 22) was found with 15 nodes, and H12 (witness 10) also
  with 15 [ours, ASK1-PRETEST]. Of 29 F concepts no search found, at least 9 have verified programs of 6 to 11 nodes,
  mostly window, filter and index bodies [ours, dream1's review a0cc11a]. That is part 1a-v.
- **The first break is finding a concept even when it is shown alone:** on the older F families, 355 of 398 missing
  concept instances had an earlier single-concept task that REI failed, and 41 were solved but not kept. On today's
  solver, 12 of dev592's 24 concepts are never solved alone [ours, dream1's review].
- **Why more work buys so little for composed tasks:** at g ≈ 17, 6 times the work is about 0.6 of a level. A 22-node concept of about 10
  operators needs about 10 levels, so about 17^6 ≈ 2·10^7 times today's forward work [guess, from the measured g].
- **TRACE-LOOP:** 75 % of candidates repeat a known behaviour, but only about 1.2 % (at most 5 %) of the charged work
  could be saved by pruning repeats before execution [ours]. So repetition is not the limit.
- **AB-1:** the binding limit was level-1 reach, not abstraction: +7 of 158 against +8 required. All 14 round-2 entries
  built on earlier ones [ours].
- **AB-2:** with stronger search, the recursive library added +31 of 160 over a one-step library on a graded
  curriculum, in 4 of 4 families [ours]. Library steps shorten the ladder once the first rungs are reachable.
- **LIFE-1 and LIFE-2:** a growing library hurt later curricula (−21; the library reached 229 entries). Relevance
  recovered +44 but stayed −8 against fresh. Named abstractions alone gave −52 [ours]. Every offered entry raises the
  growth per level, which is 1a-ii.
- **L3 diagnosis (LIFE-1):** only 6 of 66 chains had every concept in the library. Inlined compositions came to 41 to
  161 nodes, over the kernel's 48-node limit (`engine/exnihilo/cosmos.py` MAX_NODES = 48), which is why entries are
  named operators [ours].

### Reconciling the two readings (after dream1's review a0cc11a and status table 9b7c431)

My first draft said reach is set by levels in her vocabulary. dream1's counts show that is not the only cause. Both
readings hold, for different tasks:

| tasks | what binds | evidence |
|---|---|---|
| composed (L2, L3) | levels in her vocabulary: the pieces exist only as long sub-programs, so the composition is many levels deep | 6x work opens 3 of 311 [ours]; LIFE-1's L3 chains inline to 41 to 161 nodes [ours] |
| single concepts | form first, budget second: some short programs (6 to 11 nodes) use window, filter or index bodies the enumerator does not build | 9 of 29 never-found F concepts are 6 to 11 nodes [ours, dream1]; 6x work opens 10 of 62 [ours] |

**The wrong part of my draft** was using witness size as the measure. H09 (witness 22) and H12 (witness 10) were both
found as 15-node programs [ours], so witness size neither bounds nor predicts what is found. The draft plan's premise
"nothing above 22 nodes" has the same flaw and is annotated there.

**What would decide it,** cheapest first:

1. **No search, minutes (custodian, on existing files).** For each verified program of a never-found concept (the 29 F
   concepts, the 8 missed H12 concepts), take its element-function bodies and check two things:
   - Are they in the body pools the enumerator draws from (`search.make_pools_count` and the typed row pools)?
   - What level does the program sit at under today's operator costs?

   If most short misses have bodies outside the pools, form is the cause (1a-v). If their bodies are in the pools and
   their level is 3 or below, the cause is elsewhere: the rule chosen among rivals (1c), or the order. **Number fixed
   now:** if 6 or more of the 9 short misses have a body outside the pools, 1a-v is confirmed as a main cause.
2. **One run, about 30 minutes on 32 cores.** A crossed set of made-up concepts (form inside or outside the pools ×
   small 6 to 11 nodes or large 20+ nodes), 8 visible cases, 10 and 60 s, today's single shot. Acquisition is checked on
   hidden cases. This separates form from size directly, on today's solver.

### So for 1a

Guides (1a-iii) can at best move about one level. GUIDE-2b's bar is 5 times less work, which is under one level at
g ≥ 16. They matter for the last mile, not for 22-node concepts.

The levers that change the number of levels are:
- named steps (1a-i, fed by 1b, 1d or a teacher), offered sparingly (1a-ii);
- search from both ends or in parts (1a-iv).

REI has both in some form:
- the library and TEACH store offered by name; relevance and LIB-BOUND for crowding;
- `_bidir`'s backward search with witnesses; decompose-v1 and v2; the concept graph.

What is measured to be weak is the supply of the right steps and their crowding cost, plus the forms the enumerator can
build (1a-v), not the raw depth of the engine.

**Consequence for STEPPING-STONES (from dream1):** if it is ever run, vary form and size separately (small window or
index concepts beside large plain ones), because "too large" is only part of the gap.

## Methods by part (to be filled)

### 1a-i: library learning (DreamCoder, Stitch, LILO, AbstractBeam)

Read at pinned commits: dreamcoder-ec cb0e63f, stitch 350804b, lilo 7812c49 (no license: read, not copied),
AbstractBeam 133a63b. Papers through arXiv HTML, not page by page. Reader's notes:
`fp-smoke/research2/library-learning.md`. The two DreamCoder lines below I checked myself.

| finding | evidence |
|---|---|
| **No system learns its library from unsolved tasks.** All four mine complete, verified solutions only. DreamCoder's one exception: a human-supplied ground-truth program attached to an unsolved task replaces the empty frontier before compression | [code] `dreamcoder/dreamcoder.py:679-683` (checked); LILO has a dormant path for programs that solve nothing, off by default [code, reader] |
| **An abstraction must recur:** DreamCoder keeps only candidates that occur more than once across frontiers, so one hard task alone never yields an abstraction | [code] `solvers/compression.ml:611-616`, `occurs_multiple_times` (checked); Stitch the same unless `allow_single_task` [code, reader] |
| **Large concepts come from stacking small ones over iterations, never from one search.** DreamCoder's sort is 32 base-primitive calls and 5 in the learned library, built in about four layers (filter, then maximum, then nth largest) | [paper, reader] |
| **Who supplied the stepping stones:** easier tasks already in the human-made benchmark, drawn in random batches of 10. No system chooses the parts or their order deliberately; the batchers only choose which tasks to attempt | [code and paper, reader] |
| **Keep or rebuild:** DreamCoder and AbstractBeam keep adding; LILO deletes every abstraction and rebuilds from the solved programs each iteration | [code, reader] |
| **"Dreams" train only the neural guide, never the library:** programs sampled from the current library (depth at most 6) run on all tasks' inputs | [code, reader] |
| **Gains under fair comparison are modest:** AbstractBeam +3.4 and +3.6 points on two handwritten halves, none on the synthetic set (arity capped at 1 in the shipped config); LILO +0.47 points on regex over LLM plus search, and its abstractions hurt without auto-documentation; Stitch reports speed, not solve rate; DreamCoder runs take about a day on 20 to 100 CPUs, with no compute-matched baseline. No paper equalized total compute across arms | [paper, reader] |

**Against our records:**
- REI's library rule is DreamCoder's family: recurring subtrees of solved programs, scored count × (size − 1)
  (`rei/solver.py`; AB-1's rule). It already compounds on graded families (AB-2 +31 of 160 [ours]).
- It also hurts when it grows unchecked (LIFE-1 −21, LIFE-2 −8 [ours]). None of these systems measured that crowding
  cost at equal compute; LILO's rebuild-every-iteration is the only built-in answer, and our LIB-BOUND is another.
- The published systems therefore do not show how to acquire a concept whose parts are not already among the solvable
  tasks. They rely on a benchmark that happens to contain the stepping stones. That is exactly the gap between "a
  teacher's curriculum helps" and "she gets there herself".

### 1a-i: ordered curricula and bootstrapping

Reader's notes: `fp-smoke/research2/curricula-bootstrapping.md`.

**Zhao, Lucas and Bramley 2024** [paper, full text]
- **Mechanism:** an adaptor grammar over combinatory logic. Each iteration caches up to 3 favored concepts with their
  subparts. Enumeration stops at depth 2; deeper concepts come only from reusing cached parts.
- **Target:** about 5 leaves.
- **Who ordered:** the authors designed every curriculum; parts were never named, only the order of 6 fixed examples
  changed.
- **Result (n = 570):** construct order 44.7 % against deconstruct 22.6 % (d = 0.4). A wrong early hypothesis did worse
  than all examples at once (41.7 %). Reversed order adopted the alternative concept only 2 % of the time.
- **What makes order matter:** in the model without a cache there is no order effect. The cache is what makes order
  matter.

**Minimalist Machine** (arXiv 2610.06304) [paper, full text; code at commit 7772d349, read through the web view by
the reader, not checked by me]
- **Mechanism:** deterministic enumeration of facts, then two-body Horn clauses over every stored predicate (rule space
  81 × P²).
- **Size per step:** at most 3 literals. A recursive concept is 2 clauses, taught as separate steps.
- **Who supplied the parts:** the authors, entirely: 103 named steps with 1 to 14 examples each, and about ten named
  helpers before multiplication.
- **Search cost per concept** grows with the library: about 100,000 candidates for recursive addition, 205,000 for
  multiplication, 251,000 for division.
- **Not tested:** no ablation, no shuffled order, no removed steps, no seeds.
- **Paper against code:** the paper says the first passing clause is kept; the code scores right answers minus 0.01 per
  node and keeps a strictly better proposal.

**Others:**
- eLife 112526 [abstract]: practicing each new part in harder compositions beats adding parts quickly, and people
  prefer the worse order.
- arXiv 2605.09985 and 2607.09560 [abstract]: abstractions are chosen for expected future tasks, and a primitive's
  value shows only after reuse.
- Playgol [paper]: the learner invents its own practice tasks. Robot domain about 12 % → almost 100 %, strings about
  25 % → 37 %, without matched compute.

**The gap, stated plainly:** no study found compares teacher-supplied parts, teacher order only and learner-made stepping
stones on the same concepts at equal compute.
- In every curriculum result read (Zhao et al., Minimalist Machine, DreamCoder's benchmarks), the parts or the order
  came from the authors.
- What these systems show is that **a cache of learned parts plus a good order** reaches concepts a single search does
  not. They do not show that the learner can find the parts herself.

**Against our records:**
- AB-1 and AB-2 [ours] are the same finding at our scale: compounding works on author-graded families (+31 of 160),
  and fails to start where level-1 reach is low.
- CURRICULUM-2b [ours] adds what none of these papers test: 3 of 11 taught procedures were wrong although every worked
  case passed. A cache that stores wrong parts poisons what is built on them.
- M4A [ours] is the only learner-made sub-goal attempt: 10 of 133 sub-goals solved, all in one seed.

## 1b, 1c, 1d (merged from `rei-build/research-map/`, with key claims checked in code)

**1b, splitting a concept into parts by herself** (`1b-subgoals.md`).
- No published method invents useful subgoals without training on known solutions.
  - ExeDec and SAD learn from programs whose correct steps are known. SAD rewards how easily a frozen solver finds the
    known correct program. Without imitation it scores under 20 %.
  - Methods without a model (λ², Duet, EUSolver) calculate parts from what an operator does; REI already has much of
    that (witnesses, COMPOSE-1, COVER).
- This agrees with the curricula reading: parts and order always come from someone who knows the answer.
- Two recommendations, each with a kill test:
  - position questions for FORM: one small table per output position;
  - a midpoint test for SIZE: the custodian cuts known programs and gives both halves to today's default; drop if
    fewer than 3 of 8 have any cut with both halves exact.
- Checked by me: the ExeDec lines agree with my own reader's independent notes (subgoals from ground-truth traces of
  sampled programs, 1 to 4 statements).
- **Not checked, custody:** the relational-decomposition results (its list-function data and result files are
  mostly held out for REI). The 1b report says its reader counted from that repository's result files and its list
  parser; I did not open them.

**1c, choosing the right rule, and checking a learned one** (`1c-right-rule.md`).
- The gap is mostly the inputs: near-lesson inputs passed two wrong procedures 300 of 300.
- Broad typed inputs, the program's own constants, broken lesson regularities and edits of the learned rule would
  have exposed them.
- Checked by me: EvalPlus moves integers by at most 1 per step (`type_mut.py:154-157` at 26d6d00). The report leaves
  out that with probability 0.5 it instead draws from an ingredient pool built from the inputs.
- SynGuar's and Hypothesis's cited files were not at the cited paths when fetched raw at those commits, so they are
  unverified. The method does not depend on them.

**1d, learning from failed tasks** (`1d-from-failures.md`).
- **No good method found.** In everything read, a failed task becomes pruning, a search bias, guide training data or
  a later retry, never a reusable concept.
- This was tried three times, not two: FAIL-0 0 of 184, STUDY-1 −3, and CURRICULUM-1's C0R. C0R made 186 retries with
  15 fits; later solves went 107 → 112, +5 against +6 needed. I checked C0R in `CURRICULUM-1/RESULT.md` and corrected
  `status.md`.
- Checked by me: Probe's update raises a rule's weight from programs passing a new subset of cases
  (`ProbUpdate.scala` around 98-124 at 4d1d43d). DreamCoder drops empty frontiers from compression (seen above).

**Node 2's finding that bears on node 1** (`node2.md`).
- LIB-BOUND loses the library ranking. `select_abstractions` (`rei/libbound.py:139-155`) asks `rei.select` for the top
  12. `rei.select` returns a *set* (`rei/solver.py:472`), which is then `sorted` by name (a content hash), and the first 4
  proven entries plus 1 probationary are kept. Checked in code: confirmed.
- This applies to the lifelong profile (LIB-BOUND).
- In single shot, own library entries go through `select_with_teach`, which offers **all** own active entries unless
  relevance is on (`rei/teach.py:197-203`). So no cap binds there in code. The STEPPING-STONES harness logs offered
  against held entries per solve to confirm it on real runs.

## The single ranking for node 1

Everything below is development evidence. Each method has the cheapest test that could kill it, its number, and its
cost.

**Changed after RULE-CHECK (2026-12-22): rank 1 below died under its kill test.** Five questions exposed 74.5 % (broad)
and 76.2 % (attack) of the 178 wrong programs, against 80 % needed, and the attack added 1.7 of 10 points (`f194b2d`).
Its replacement in rank 2 is the plain gate: 20 broad typed inputs from the whole natural domain, all right. It is
unproven: inside the domain 5 broad questions exposed only 14.7 % (the 97.0 % figure counted inputs outside the domain),
so STEPPING-STONES measures it on its own terms (at most 10 % of kept pieces wrong; right pieces rejected reported).

**1. (dead) Check a learned rule before keeping it (1c; an enabler for everything that stores pieces).**
- **Mechanism:** after a fit, up to 5 questions to a teacher, built from broad typed inputs, the rule's own constants,
  broken lesson regularities and one-place edits. A mismatch becomes a worked case and the rule is relearned. Then a
  final check of 20 fresh broad inputs that never feeds learning.
- **Kill test:** on TEACH's 736 saved fits, 178 of them wrong, with no search, three arms of 5 questions each.
  - Kill the method if neither broad nor attack questions expose at least 80 % of the 178.
  - Drop the attack part if it does not beat broad inputs by 10 points.
- **Cost:** minutes, under $1.

**2. Teacher-supplied parts, each checked, then transfer (STEPPING-STONES, revised plan).**
- **Mechanism:** parts learned and checked as in rank 1 and kept in REI's existing stores; then the target; then new
  tasks that need the idea, chains and non-chains.
- **Kill:** transfer score B < A + 4 or B < D + 4 over 64 tasks (equal teacher answers per arm). About $6, 30 minutes
  on 32 cores.
- **What a pass covers:** a pass shows that a teacher's decomposition can raise her score. It does not show she finds
  parts herself.

**3. Wider forms of loop and element bodies (1a-v, with 1b's position questions).** Owned by native for the operators;
1b's kill test stays as the check:
- the custodian builds position tables for LANG-2b's 13 spent concepts and 21 controls;
- drop if the tables solve fewer than 3 concepts that the whole task misses, lose more than 1 control, or add more than
  2 wrong fits;
- under $1.

**Below the line:**
- **1b's midpoint test:** cheap (under $1); it decides whether self-chosen parts are worth building, but nothing is
  built before it.
- **1d:** no method. **Retrying old failures is a free extra measurement in rank 2's harness:** the no-harm run of the
  724 already re-solves dev592's 410 failures with each arm's kept pieces, so "failures opened by kept pieces" costs
  nothing. Retrying after *each* kept piece would cost more and is not proposed; C0R's +5 against +6 needed is the
  record to beat.

**What would change the ranking:**
- **Rank 1's kill test fails** (no question generator exposes 80 % of wrong fits): rank 2 cannot trust what it keeps,
  and moves down until a better check exists.
- **Rank 2 passes only for long plain concepts:** form is the binding gap for short concepts, and rank 3 moves up.
- **1b's midpoint test passes on 6 or more of 8:** choosing parts becomes the main problem, and a chooser trained on her
  own solutions enters the ranking.
- **Rank 2 passes on acquisition but fails on transfer:** the gap is in using pieces (nodes 2b and 3: retrieval, steps
  around a call), and node 3's first method (a call's result as a building block for backward search) comes next.
