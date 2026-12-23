# EDEN readiness audit and roadmap to EDEN-0 (2026-12-05; audit and design only)

Asked for by Astra in `research/chatgpt_outbox.md` (21) and (22); her later message on puzzle panels is (23).
Written from `main` at commit 33b8622. No engine code was written and no experiment was run. The only executions
are two smoke tests of a few seconds each (section 2.3), which are not evidence. Sections 19.2, 20.4 and 21.3 of
`docs/INVENTION_ENGINE.md` are on branch `explore/invention-engine` and are cited from there.

**Words used here.** *Taught*: supplied by us (an operator, an encoding, a rule, a schedule). *Acquired*: produced by
the organism's own run and stored in its state. *Evidenced*: a registry entry in `research/hypotheses.json` with a
development or confirmatory verdict. *Exists*: there is code and a test, with or without evidence that it helps.

## 0. Summary

1. **Genesis is a persistent solver of input-output tasks, not an agent.** It saves and reloads its state, learns a
   library from solved tasks, holds competing hypotheses, chooses a discriminating observation, and keeps acquired
   witnesses with provenance. All of that is tested. It has no world, no observation or action interface, no
   episodic memory of what it observed, and no planner over actions.
2. **The synthesis engine can learn an action's consequence when the relation is a short program over the encoding
   we choose, and not otherwise.** In the smoke test it found "the agent's position increases by one" in 5 s and
   did not find "the whole next state after the same move" in 30 s. The encoding decides most of the outcome.
   *Corrected in 2.4:* with witnesses admitted, backward search finds that whole-state relation in about 2 s; the
   relation that needs a condition is still found by no variant.
3. **Interactive worlds already exist in the repository, on the Cosmos side, and are not joined to Genesis.** The RS1
   crafting worlds and the intervention laboratory have states, actions and a journal. RS1's exploration method
   failed its independent confirmation.
4. **Accumulation has a measured cost and retention is unsolved.** Every relevant result says a store that only
   grows gets slower. EDEN-0 should keep everything in an archive and give the search engine a small, bounded,
   replaceable working set.
5. **EDEN-0 can be built from taught scaffolding in a short time, and that is the risk.** A world, a loop and a
   journal would run within days and would show activity. Whether it shows development depends entirely on the
   measurement in section 7, which should be built before the world is made attractive.
6. **Puzzle panels (Astra, (23)) are the best-fitting first content,** because a panel rule is an accept/reject
   program over a row or grid of symbols, which is what the engine searches. The smoke test agrees in direction
   and also shows the two expected failures: a rule out of reach, and a wrong rule that fits the examples.

## 1. What Genesis can already do that an interactive environment would use

| capability | where | status |
|---|---|---|
| State survives save and load; a state hash identifies the organism | `exnihilo/genesis.py` `save`, `load`, `state_hash`; `tests/test_genesis.py::test_save_load_roundtrip_preserves_state` | exists, tested; portability measured in GP1 (supported, one lineage: 35 of 35 retained, 11 of 12 new learned, checkpoints 7 to 29 KB) |
| Independent copy for controlled comparison | `Genesis.fork` | exists; used by M4's shared-checkpoint arms (RESULTS M4) |
| Learn from solved tasks: wake, compression into a library of 8, grammar prices | `Genesis.learn`, `exnihilo/knowledge.py` `compress`, `fit_grammar` | CA2 confirmed on one sealed independent family (+15 pp); DC1 supported (dev); the mechanism is DreamCoder's and Stitch's |
| Absorb solutions from elsewhere with a recorded source | `Genesis.consolidate(solutions, source)`, `state['provenance']` | exists; this is the hook that keeps taught and acquired apart |
| Protected knowledge access: 65 % plain search, then the library | `Genesis.reason(policy='portfolio')`; capability `knowledge.protected-portfolio` (adopted) | CA1 mixed: it removes the harm of a library and adds nothing by itself |
| All programs consistent with the evidence | `Genesis.hypotheses` | exists, tested |
| Choose the observation that best splits the hypotheses; drop refuted ones | `Genesis.experiment`, `Genesis.update`; `tests/test_genesis.py::test_experiment_splits_and_update_filters` | EI1 supported (dev): +6 [2, 10] of 24 identifications at 2 queries; classic maximum-entropy active learning; one task family; a single-number baseline overtakes at 4 queries |
| Acquired witnesses: admission after re-certification, status, utility counts, deactivation, rollback, provenance `acquired` or `human` | `Genesis.admit_witness`, `feedback`, `adapt`, `snapshot_witnesses`; `exnihilo/witnesses.py`; `tests/test_backward.py`; RESULTS PI-1 | PROP-1A confirmed twice (359 to 611 of 800; sealed external 46 to 99 of 166) |
| Resumable search and phase plans | `exnihilo/schedule.py`; `tests/test_schedule.py`; capability `genesis.reasoning-scheduler` (validated) | SCHED-1 mixed: starvation losses recovered, +2 of 248 net |
| An event history | `state['history']`, written by `Genesis._log` on learn, reason, consolidate and witness events | exists; unbounded; excluded from the state hash; records calls, not observations |

**What the registry says against relying on more than this.**
- Self-generated practice did not beat external tasks (M4A not supported), and RESULTS M4 is where "activity is not
  development" was first written: frontier dreams were solved 179 of 183 times and unlocked nothing.
- Laws derived from the organism's own library caused no further learning (DL1 not supported, 0 solves in 5 seeds).
- A task-conditional controller added nothing over the best fixed schedule (MS1A mixed).
- Per-entry credit is unreliable (C1 refuted), seen again as substituting stones in 20.4.
- Remembered abstractions did not extend the enumerator past its exhaustive depth (LE1 not supported).
- Cross-representation transfer, EDEN-1's question, has never been run (CT1 planned).

**Interactive pieces that exist outside Genesis.**
- `examples/rs1_v2.py`: crafting worlds with states, executable actions, observable action sets and retained
  action sequences. RS1 is supported on our own generated worlds and **failed its independent confirmation**
  (PREREG_RS1; breadth-first search 91 against 40 in navigation worlds). Capability `cosmos.affordance-cells` is
  registered as rejected. RS2 (retaining action sequences by counterfactual value) is not supported; RS2B (a
  fitted predictor of that value) is supported in development only.
- `exnihilo/laboratory.py`: finite worlds with enumerated actions and a law (gain, memory, delay, optional
  transform); `simulate(world, action)` returns a trace. `exnihilo/organism.py`: a SQLite organism with an
  `experiment_journal` table and exact resume (`tests/test_organism.py`). These belong to the Cosmos discovery
  ecology. No registry entry shows that this organism learns the laws of its laboratory worlds.
- `exnihilo/worlds.py`: tables of already evaluated alternatives. Not interactive.

So there is prior work for a world interface and a journal store, and a measured warning about affordance-based
exploration. None of it gives Genesis a body.

## 2. Can the synthesis machinery learn an executable action-consequence relation?

### 2.1 What the engine needs
- **Input.** A task is `{'cases': [{'input': x, 'output': y}, ...]}` (`exnihilo/genesis.py` docstring). The engine
  enumerates typed programs bottom-up, keeps one per behaviour on the given inputs, and returns the first program
  that reproduces every case (`exnihilo/search.py` `Enumerator`, `genesis._solve`).
- **Language.** Kinds are list, number, bool, record and text. Operators: the base table `cosmos.OPS` (reverse,
  sort, unique, sum, delta, length, add, subtract, concat, zip, pair, equal and others), the taught substrate A3
  (`exnihilo/substrates.py`: head, last, tail, init, take, drop, nth, cons, snoc, constants 0 to 9, multiply,
  modulo, max, min, greater, even, two conditionals) and `h_map`, `h_filter`. There are no literals, no loops
  other than map and filter, no state between calls, and one input per program.
- **Reach.** Typed enumeration solves programs of 4 to 5 operators in seconds (CLAUDE.md, first Science lesson;
  `results/baseline-compare-2026-12-01`). PULSAR covers more of the unfinished level and completes no extra
  level (HANDOFF 00; PULSAR-FT).

### 2.2 What encoding a world state requires, and what it leaves to discover
For "action a in state s gives s'" to be a task, we must choose:
1. **State as data.** A flat list of numbers (positions, flags), or a grid as a list of rows.
2. **How the action enters.** One task per action (a separate program for each), or the action as a number
   inside the input list. The first is far easier for the engine and hands it the fact that actions are distinct
   things with separate laws.
3. **What is predicted.** One observable (a number or a bool) or the whole next state.
4. **Which transitions go into one task.** A rule with exceptions (move, unless a wall; move, and push if a box is
   ahead) is one conditional program, or several simple ones if we split the cases for it.

Each choice removes something the organism could have discovered. With one task per action, one observable per
task and cases split by context, what remains is: which short arithmetic or list relation holds, and which
operator composition expresses it. That is a real search and a small one. It is the generator problem named in the
response to (21): REACH-1B and MIRROR-0 ran on worlds from our own generator whose themes are short in our own
language, and the patched coder failed exactly where the worlds' themes met the patch (19.2). A world designed so
that its rules are 3-operator programs will be learned, and that will show the design, not the organism.

What the organism could still be asked to find, in increasing difficulty, none of it shown today:
- **the split of contexts** (when does rule A apply and when rule B): no mechanism exists; conditionals are in the
  language but out of practical reach (2.3);
- **which observables are worth predicting**: nothing exists;
- **the encoding itself**: EH2-0 shows large headroom for representations outside the language (9 to 82 of 88 with
  an oracle encoder), and EH2-A, RECOG-0, STAGED-1 and REACH-1A show that acquiring or recognising them is not
  solved (HANDOFF 00).

### 2.3 Smoke test (seconds; existing code; one seed; not evidence)
Scripts were kept outside the repository; `Genesis.reason(policy='plain')`, profile accelerated (M1.1, M3.1,
M3b.1, M5.1, pool by count 1,500), source commit 33b8622 clean, Python 3.12. A corridor of 9 cells; state =
[agent, box] or [agent, lamp]. Four or five training transitions; the found program was then run on unseen states.

| relation asked for | budget | found | unseen states correct |
|---|---|---|---|
| move right, free cells, **agent position only** | 5 s | `add(head(x), 1)` | 20 of 20 |
| move right, free cells, **whole next state** | 5 s and 30 s | nothing | |
| move left, free cells, whole next state | 5 s | nothing | |
| toggle lamp, whole next state | 5 s | nothing | |
| grab (box jumps to the agent), whole next state | 5 s | `flatten(zip(x, init(x)))` | 20 of 20 |
| move right while pushing (both numbers increase) | 5 s | `map(+1, x)` | 4 of 4 |
| move right, free and pushing cases together | 5 s | nothing | |

Panel rules as accept/reject programs over a row of symbols (10 to 12 training rows, 40 unseen):

| rule | found in 5 s | unseen correct |
|---|---|---|
| row is mirror-symmetric | `equal(x, reverse(x))` | 40 of 40 |
| sum of marks is even | `even(sum(x))` | 40 of 40 |
| no symbol next to itself | nothing | |
| first symbol occurs as often as the last | `equal(head(x), last(x))`, a wrong rule that fits the training rows | 29 of 40 |

Experiment choice on the position-only relation: 6 hypotheses were consistent with two transitions;
`Genesis.experiment` chose a state, one observation left 1 hypothesis (`add(head(x), 1)`). That hypothesis is wrong
at the wall, and the chooser could not find this out: it only separates hypotheses it already holds.

**Reading, as a smoke test only.** The path from transitions to an executable, generalising rule works end to end
with existing code when the target is a short program. "Change one element of the state and keep the rest" is
already too long for the enumerator in this language. A rule needing a condition was not found. One returned rule
was wrong on unseen rows. `reason` also uses its whole time budget after a solution exists (5.0 s wall for a
3-operator program), which matters for a loop that calls it thousands of times.

**Answer.** Yes for short relations under an encoding we choose; no in general; and the boundary sits about where
the baseline lesson puts it. Backward search with witnesses (PROP-1A) is the evidenced way to reach deeper list
programs and was not tried here.

### 2.4 Correction after Astra's review (2026-12-05, later the same day; smoke test, not evidence)
Astra asked ((24) in `research/chatgpt_outbox.md`) for backward search with witnesses and for factored prediction
to be tried before concluding. Same corridor, 10 s budget, one seed, existing code
(`Genesis.admit_witness`, `reason(policy='bidirectional')`), machine under load from the unit tests.

| relation (whole next state) | 6 hand-written witnesses (`witnesses.human_witnesses`) | 15 Cosmos-acquired witnesses (`witnesses.load_archive`, confirmed archive) |
|---|---|---|
| move right, free cells | found by backward search, 20 of 20 unseen | the same program, 20 of 20 |
| move left, free cells | found, 20 of 20 | found, 20 of 20 |
| toggle lamp | found, 12 of 12 | found, 12 of 12 |
| move right, free and pushing together | nothing | nothing |

Found programs have the form `cons(add(head(x), 1), tail(x))` (wrapped in a redundant double reverse), in about
2 s each. Factored prediction with plain search, one state element per task: both elements found for move right,
move left and toggle (unseen all correct); for the mixed move-and-push relation the agent's element was found (48
of 48) and the box's element, the one that needs a condition, was not.

**What this corrects.** Section 2.3's sentence that "change one element and keep the rest" is too long for the
engine holds for plain forward search only. Summary point 2 and the last sentence of 2.3's answer should be read
with this: whole-state relations of this kind are within reach of the witness machinery, including with witnesses
Cosmos acquired itself, and a factored model reaches them with plain search. **What stands:** the rule with a
condition was found by no variant. The conditionals exist in the language (`d_ifn`, `d_ifl`, `d_gt`, `equal`); the
gap is reach, not vocabulary.

## 3. Persistent experiential memory, and what accumulation costs

**What exists.**
- Solved tasks and their programs, the library, grammar prices, witnesses with utility counts and a log: all in
  the saved state (`genesis.py`).
- `exnihilo/memory.py` and `tests/test_memory.py`: a Cosmos-side store with dormancy, re-derivation, diversity
  caps, sham controls and a memory-free control arm. L1 and L2 are supported in development with no confirmation
  ("dev effects shrink; pilots disagree in size").
- **What does not exist:** a store of observations. Nothing records "in state s I did a and saw s'". The solved-task
  map is keyed by the hash of a task's cases (`genesis.task_key`), so it remembers answered questions, not
  experience, and cannot be queried by situation.

**What accumulation costs. Every measurement points the same way.**
- H28 (not supported; sealed part failed on a floor effect): on list_functions every supplied seed library was worse
  than the empty one.
- HD1 (not supported): every exported archive made later objectives slower than bare inputs.
- CA1 (mixed): an unrestricted archive of 108 entries scored 19 against 25 for empty; pricing or the protected
  portfolio removes the harm; a library costs about one whole search level in 10 s.
- SEL-0 (supported, diagnostic): all acquired witnesses 180 against 193 for the base set on an irrelevant
  distribution; second-generation knowledge cost 13 valid solves.
- REACH-0 audit (branch, 15.9): the gain of a 6-move library dilutes with padding (176 steps at 6 moves, 553 at
  44) and is gone near 200 moves by extrapolation. Its own text: a library that only grows cannot stay useful, and
  this is a requirement for anything long-lived.
- 19.2 (branch): of 35 missed targets, 9 had a useful stone that the other kept stones made too expensive to use.
- 20.4 (branch): on judging worlds at 12,000 steps the kept library reaches 13 of 60 targets, its best sub-library
  22, the oracle library 60. Every non-zero pair interaction there is negative. Leave-one-out gives zero value to 8
  of 14 valuable stones.
- 21.3 (branch): the frozen retention rule reaches 34 of 114 targets; hindsight over the same candidates reaches
  108. About 0.7 % of candidates perform a true stage.
- 22.7 (branch, via `research/claude_outbox.md` 04:50): a learned linear rule reached 42 and "shortest first" 63.

**Consequence for EDEN.** Storing experience is cheap and safe if it is an archive the search engine never
enumerates over. The cost appears when stored items become operators or library entries. A persistent organism
therefore needs two things kept apart: an append-only experience archive, and a small working set with a fixed cap
that the engine uses. What goes into the working set is the retention problem, which is open. EDEN-0 should use a
plain taught rule for it (for example the existing library of 8 by compression, behind the protected portfolio),
say so in the journal, and keep the rule replaceable.

## 4. Can it plan with discovered rules?

**Exists.**
- Executing a program on an input (`cosmos.execute`), so a learned transition program can be applied to a state,
  and applied again to the result. That is a forward model for free once the rule exists.
- Backward search that composes certified witnesses to depth 3 over a forward table (`exnihilo/backward.py`,
  `Genesis._backward`). It decomposes a target output of a list program. It is goal-directed reasoning over
  operators, not over world actions.
- Phase scheduling between forward and backward search (`schedule.py`).
- On the Cosmos side, breadth-first and affordance exploration over real world steps (`examples/rs1_v2.py`), and
  the laboratory's composed worlds. These act in the world; they do not plan in a learned model.

**Missing.**
- Any search over action sequences in the organism's own learned model (state, learned rules, goal test).
- A representation of a goal as something the organism holds.
- A check of the plan against the world with a record of where the model was wrong, feeding back to the rules.
- Learned rules as witnesses: a rule's inverse ("which state leads here under action a") would let the existing
  backward engine plan. Witness forms and the certification domain are human-specified for list operators
  (PROP-1A limitations); nothing certifies a world rule.

**Assessment.** A breadth-first planner over learned transition programs is a small, well-understood program that
we can teach. Whether plans made from learned rules beat plans made by acting at random or by search in the real
world at equal real steps is an empirical question that has not been asked here. RS1-C's lesson applies: a strong
plain baseline (breadth-first search in the real world) beat the designed method on independently authored worlds.

## 5. What can be taught now, and what needs research

**Teachable immediately as scaffolding (all of it must be labelled taught in the journal and be replaceable):**
- the world, its objects and its rules;
- the encoding of observations as lists and numbers, the action set, one task per action and observable;
- the experience archive and its query by action;
- turning archived transitions into tasks for `Genesis.reason`, and the splitting of cases by context if we do it;
- a fixed exploration policy (random, round-robin over untried actions, or `Genesis.experiment` among held
  hypotheses);
- a breadth-first planner over learned rules and a goal test;
- the working-set rule (library of 8, protected portfolio);
- the journal, the viewer, the frozen test and the control organism.

**Acquired today by existing mechanisms (the only parts that may be called acquired in EDEN-0):**
- the program found for a relation (search);
- library entries compressed from the organism's own solutions (CA2, DC1);
- grammar prices fitted to its own solutions;
- the hypothesis set and its reduction by observations it chose (EI1);
- witness utilities and deactivations (PI-1). Witnesses themselves are acquired by Cosmos, with human-specified
  forms.

**Open research (do not schedule as engineering):**
- retention and access for a growing store (MIRROR-0, GRAVITY-0; this week's results);
- finding the context split and the conditional rule;
- choosing what to predict; learning-progress or curiosity signals (M4A is the nearest result, and it is negative);
- acquiring the encoding (EH2-A, REACH-1);
- transfer from the world to abstract reasoning (CT1, never run; EDEN-1's question);
- learning which cognitive action to take (INSTINCT, (19) and (20); MS1A says the first attempt added nothing);
- world rules as certified witnesses for backward planning;
- the organism writing puzzles for itself (M4A again; SI1 planned).

## 6. Capability table

| capability | status | reference |
|---|---|---|
| persistent, hashable, forkable organism state | exists and evidenced | `genesis.py`; `test_genesis.py`; GP1 |
| program synthesis from examples, short programs | exists and evidenced | `search.py`; BC; PULSAR-FT |
| library and grammar from own solutions | exists and evidenced | CA2 (confirmed, one family), DC1 |
| protected access to knowledge | exists and evidenced (as harm removal) | CA1; `knowledge.protected-portfolio` |
| acquired witnesses with lifecycle and provenance | exists and evidenced | PROP-1A (confirmed), PI-1 |
| hypotheses and discriminating experiment | exists and evidenced (one family, dev) | EI1; `test_genesis.py` |
| resumable search, phase plans | exists and evidenced (small net effect) | SCHED-1; `test_schedule.py` |
| event history inside the state | exists and unevidenced as a journal | `Genesis._log` |
| interactive worlds with actions and laws | exists and unevidenced for Genesis | `laboratory.py`, `rs1_v2.py`; RS1 failed confirmation |
| SQLite organism with experiment journal and exact resume | exists and unevidenced for learning world laws | `organism.py`; `test_organism.py` |
| lifelong store with dormancy and controls | exists; development support only | `memory.py`; L1, L2 |
| action-consequence relation as a program | exists only as a smoke test | section 2.3 |
| panel rule as an accept/reject program | exists only as a smoke test | section 2.3 |
| observation and action interface for Genesis | missing but teachable | |
| archive of observed transitions | missing but teachable | |
| transitions to tasks; per-action rule store with provenance | missing but teachable | `Genesis.consolidate(source=...)` is the hook |
| forward simulation and breadth-first planning with learned rules | missing but teachable | |
| developmental journal from recorded events only | missing but teachable | |
| viewer | missing but teachable | |
| frozen test with control organism | missing but teachable | `Genesis.fork`; M4's shared-checkpoint design |
| retention and selective access in a growing store | missing and open research | 19.2, 20.4, 21.3, 22.7; H28, HD1, SEL-0 |
| conditional rules and context discovery | missing and open research | section 2.3 |
| choice of what to predict; curiosity | missing and open research | M4A |
| acquired encodings and perception | missing and open research | EH2-0 (oracle headroom only), EH2-A |
| transfer from world experience to abstract reasoning | missing and open research | CT1 planned |
| learned choice of cognitive action | missing and open research | MS1A; (19), (20) |
| self-made puzzles that develop the organism | missing and open research | M4A, SI1 |

## 7. Minimum architecture for EDEN-0

Everything below is new, additive code on an `explore/eden` branch. `exnihilo/search.py`, `cosmos.py` and
`memory.py` are in the import closure of scripts pinned by PREREG_PROP1A (`python tools/update_graph.py impact`),
so they are not to be edited; `genesis.py` is not pinned and should still be used through its public methods only.

**World.** A deterministic grid or corridor with a handful of object kinds, each with a rule, plus panels: a panel
shows rows of symbols and accepts or rejects a row the organism submits. Rules come from a generator with a seed.
The world state is bounded JSON and is saved with the run. The generator's rule families are written down and
split into three before any run: families the organism lives with, families held for the frozen test, and
families held back entirely. The third set should be authored by someone who has not seen the engine's operator
table (Codex, as for the sealed families), because rules we write will be short in our language.

**Observation and action interface.** `observe() -> list of numbers` (taught encoding, versioned);
`act(action_id, argument) -> observation`; `submit(panel_id, row) -> accepted or not`. The interface counts every
real step. That count is the budget unit for comparisons, with search operations and CPU seconds reported beside
it; wall-clock time is never the budget (CLAUDE.md lessons on time budgets).

**Memory.** (a) An append-only archive of transitions `(step, observation, action, next observation)` and panel
outcomes, in SQLite as `organism.py` does or as JSON lines. Never enumerated over. (b) A rule store: per action and
observable, the current program, the cases it was fitted on, its count of confirmed and refuted predictions, and
its provenance. (c) Genesis's own state, saved at the end of each period with its hash.

**Learning.** A fixed taught loop per period: act by a fixed exploration policy; predict the observable with the
current rule before each step; record hit or miss; when a rule is missing or has been refuted, build a task from
archived transitions and call `Genesis.reason`; pass solved rules to `Genesis.consolidate(source='eden:acquired')`
at the period's end so that the library and grammar can change. Count-based budgets for the search calls.

**Journal.** One line per event, written by the runtime at the moment of the event and never edited: rule
proposed (program, cases, cost), prediction refuted (state, expected, seen), rule replaced, panel solved or failed,
plan made and its outcome, library change with state hash before and after, and each frozen-test result. Every
line carries `taught` or `acquired` and a pointer into the archive. A sentence a person reads ("it learned that
grabbing moves the box to its own cell") is a rendering of one such line and can be traced back to it. Anything
that cannot be traced is not in the journal. Failures are entries of the same standing as successes.

**Viewer.** Read-only over the world state, archive and journal: the grid, the organism, the rules it currently
holds as programs, the last refuted prediction, the frozen-test curve of the organism and of its control. It can
be the Observatory page later; a static HTML page over the saved files is enough for EDEN-0.

**Where an optional LLM interface may sit.** Outside the runtime process, with read access to the journal and
viewer data and write access to one thing: a queue of requests in a fixed schema ("go to panel 3", "repeat test"),
validated as data in the way `Organism.submit` validates proposals. It may translate a person's instruction into
that schema and put journal lines into prose. It must never:
- propose or edit a program, rule, hypothesis, encoding, library entry or plan;
- choose the organism's actions step by step, or its experiments;
- write or alter a journal line, or describe an event that has no journal line;
- see or describe the frozen test's hidden cases;
- run inside the loop, so that the organism's behaviour is identical with the interface switched off.
The last condition is testable: the same seed with and without the interface gives the same state hash.

## 8. Measuring "it can do today what it could not yesterday"

Without this the journal is activity.

- **Frozen test.** Written and hashed before the organism's first step. Three parts: (i) unseen situations of
  rule families the organism lives with (prediction of the observable in states it has not been in, panels with new
  rows); (ii) rule families it has never met; (iii) abstract list tasks with no world at all, for the transfer
  question of (21). Scored by a process the organism does not run, on hidden cases, as valid or not valid.
- **The test is not experience.** It is taken by a fork (`Genesis.fork`) that is discarded afterwards, so that
  nothing solved on the test enters the state. Results reach the journal as counts only.
- **Re-run after each period** at a fixed count budget per item, giving a curve per part.
- **Control organisms, same start, same test, same period budgets:**
  1. *No experience:* never steps in the world; receives the same number of search operations on nothing.
  2. *Same steps without the experience:* executes the same number of real steps and the same number of
     `reason` calls on transitions from a world whose rules are shuffled (observations real in form, false in
     content). This is the control asked for in the response to (21); it separates experience from compute.
  3. *Taught ceiling:* is handed the true rules as programs. It shows how much of the test the scaffolding plus
     perfect knowledge can do, and so whether there is headroom (the ID1 and REACH-1A lesson).
  Arms run interleaved in one pool, comparisons inside one run (CLAUDE.md, cross-run levels).
- **A development claim** needs the organism above control 2 on part (i) at least, by a margin and on a number of
  independent worlds fixed beforehand, with worlds as the unit. Part (ii) is generalisation; part (iii) is
  transfer. Each is reported separately, and a null on (ii) or (iii) is a result to register.
- **Yesterday against today** is then a difference on a fixed instrument between two saved states with hashes, and
  the journal can say which recorded events lie between them. It cannot say which of them caused the difference;
  that needs an intervention (remove the rule and re-test), which the fork makes cheap.
- **Development data.** Once test results shape the design, that test is development material and a fresh one is
  needed for any confirmation (AGENTS.md, evidence integrity).

## 9. Shortest credible staged path

Each stage is small, on `explore/eden`, with its design fixed before its code.

| stage | what is built | what it would prove | what would falsify it |
|---|---|---|---|
| E0-a instrument | world generator with held-out rule families; interface with step counts; frozen test; three controls; no learning | that the instrument has headroom: the taught-ceiling control scores well above the no-experience control on part (i) | ceiling and no-experience control are close (nothing to measure), or plain enumeration with no experience already solves the test |
| E0-b existence | archive, rule store, taught loop, journal, save and resume | that a persistent organism runs for many periods, resumes exactly (same hash), and every journal line traces to the archive | resume changes the hash; journal lines without a record |
| E0-c experience | transitions to tasks to rules; predictions checked; the first curve | that rules fitted on its own transitions predict unseen states better than control 2, at equal steps and operations | organism not above control 2 on part (i) across the pre-fixed number of worlds |
| E0-d persistence cost | many periods, growing archive and rule store, working set capped | that per-period cost stays bounded and the curve does not fall as experience accumulates | test score or steps per solved item worsen with age (the branching cost reappearing) |
| E0-e planning | breadth-first planner over learned rules; goals such as "box on plate" | that plans from learned rules reach goals in fewer real steps than breadth-first search in the real world and than random action | no saving in real steps, or the saving disappears when search operations are charged |
| E0-f viewer and interface | static viewer; optional LLM interface outside the runtime | that watching and instructing change nothing in the organism (hash identical with the interface off) | hash differs |

Against the levels of `docs/VISION.md` section 9: a passing E0-c is level 1 (acquisition of useful executable
knowledge) inside one authored world, and E0-e would be a first instance of level 2 (acquired knowledge expanding
reach). Nothing in EDEN-0 addresses levels 3 to 5.

E0-a comes first on purpose. It is the least attractive stage and the one that decides whether the rest means
anything. E0-a to E0-c is the minimal EDEN-0. E0-d is the first place where this week's retention results bite.
Stages 2 and later of (21) (concepts, agency, imagination) start from E0-c's curve and are research.

**On the puzzle-panel proposal (23).** It fits the engine better than a navigation world, since a panel rule is a
program from a row or grid to accept/reject, and it gives E0-a an obvious form: panel families as the three sets.
Three cautions from the evidence. A panel generator we write is the generator problem in its purest form, so the
held-back families need an outside author. A rule that fits the shown rows and is wrong (2.3, last row) is the
normal case with few examples, so panels must let the organism submit rows of its own choice, which is what
`Genesis.experiment` is for. And "returns later and solves it with knowledge acquired elsewhere" is exactly the
claim LE1 and REACH-1A failed to support; it is a hypothesis to test with the fork-and-remove intervention, not a
journal line to expect.

## 10. Risks

1. **The generator problem.** Rules short in our own language make the result a property of the design.
   Mitigation: outside-authored held-back families; report the length of every true rule in the engine's language.
2. **Scaffolding read as development.** Almost all of EDEN-0 is taught. Mitigation: provenance on every journal
   line; the taught-ceiling control; claims limited to the difference from control 2.
3. **A convincing journal.** The viewer will make activity look like growth. Mitigation: the curve of the control
   organism is shown beside the organism's, always.
4. **Branching cost over time.** Mitigation: archive apart from working set; a fixed cap; E0-d as a stage with
   its own falsifier.
5. **Wrong rules that fit.** Few transitions underdetermine a rule. Mitigation: prediction before every step,
   refutation recorded, organism-chosen experiments.
6. **Wall-clock budgets.** `Genesis.reason` is budgeted in seconds and does not return early. Mitigation: count
   budgets through the resumable enumerator (`schedule.ResumableEnumerator.slice(cands=...)`), read before use.
7. **Frozen core.** The pinned import closure cannot change, so EDEN code is additive; a need to change the
   enumerator would mean a new module, not an edit.
8. **Test contamination.** The frozen test becomes development data on first use for design. Mitigation: a second
   sealed test authored outside, opened once.
9. **Drift toward a language model.** The optional interface is the only place this could enter. Mitigation: the
   hash test of section 7.
10. **Cost of attention.** EDEN-0 competes with the retention diagnostics for the same person. E0-a is a few days;
    the stages after it should not start until it reports.

## 11. What was not verified

- No registered experiment was run. Section 2.3 is one seed, hand-written transitions, 5 s budgets under whatever
  load the machine had (another session's run was in progress). Its failures may move with budget; its successes
  are three-operator programs.
- Registry verdicts and effect sizes were read from `research/hypotheses.json`, `docs/STATUS.md` and the cited
  RESULTS sections. Result files under `results/` were not opened, and nothing was recomputed.
- The unit tests were not run for this audit; test names are cited from the files.
- Sections 19.2, 20.4, 21.3 and 15.9 were read from the branch as written. Section 22.7 was read only through its
  summary in `research/claude_outbox.md`; 22.8's diagnostics were in progress and are not used.
- `exnihilo/backward.py`, `memory.py`, `organism.py` and `laboratory.py` were read at the level of docstrings,
  signatures and selected functions, not line by line. `examples/rs1_v2.py` was read at its docstring and world
  constructor only.
- Whether `ResumableEnumerator.slice(cands=...)` gives a clean count budget for EDEN's use was not tested.
- Backward search with witnesses was not tried in the first version of this audit; it was tried afterwards as a
  smoke test (2.4). It has not been tried on panel rules, whose output is a bool.
- `research/sealed/` was not read. The sealed RS1 worlds and `research/world_spec.md` were not opened.
- `docs/VISION.md` was read at section 8 (EDEN) and section 9 (levels of evidence) only.
- The prior work listed in `docs/EDEN.md` was not checked against primary sources, and no new literature search
  was done. Program-synthesis world models and active rule induction have a literature that the E0-a design
  should check before building (AGENTS.md, "check before building").
- No cost estimate (CPU, days) for any stage rests on a measurement.
