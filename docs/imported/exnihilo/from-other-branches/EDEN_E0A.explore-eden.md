# EDEN E0-a: the measuring instrument (design, 2026-12-05; fixed before any EDEN code; development only)

Follows `docs/EDEN_READINESS.md` (sections 7 to 9) and Astra's approval and additions in
`research/chatgpt_outbox.md` (24). Nothing here has been built or run. Code goes on a new branch `explore/eden`:
new modules under `exnihilo/eden/`, runner `examples/eden0a_instrument.py`, tests `tests/test_eden0a.py`. No edit
to `exnihilo/search.py`, `cosmos.py` or `memory.py` (in the import closure pinned by PREREG_PROP1A). Genesis is
used through its public methods.

**What E0-a is.** A world generator, an observation and action interface that counts steps, a frozen test, and
the control organisms. There is no learning organism in it. Its one question: *does this instrument have room to
show development, and where?* If an organism that is handed the true rules does not beat an organism with no
experience, no later stage can show anything on this instrument, and it is redesigned before a world is built
around it (the ID1 and REACH-1A lesson).

## 1. The world (logical; Python is the source of truth)

A world is bounded JSON produced from a seed. It is deterministic, and it can be copied for a control organism at
no cost. Any graphical scene is a renderer of this state and of the journal and never holds state of its own.

**Garden of Patterns: panels.** A panel has a hidden rule from a rule family. It shows rows of symbols (integers 0
to 3, length 3 to 7) with their verdicts, and accepts a row submitted by the organism, answering accepted or
rejected. Shown rows are balanced: half accepted.

**Garden of Causes: mechanisms.** A mechanism has a state of 2 to 4 integers in 0 to 8 and 2 to 4 actions. Each
action has a hidden rule from state to next state. The organism may set up a state from a permitted set (an
experiment) and apply an action.

**The interface.** `observe()`, `submit(panel, row)`, `set(mechanism, state)`, `act(mechanism, action)`. Each call
is one real step and is counted. Observations are structured lists of numbers; the encoding is taught and
versioned. The interface never returns a rule, a family name, or whether a prediction was right other than by the
next observation.

**Rule families.** A family is a parameterised generator of rules of one kind. Written by us, in three sets fixed
before any run:
- LIVED: families the organism will live with in later stages (panels: symmetry, parity of a count or sum, a
  fixed symbol at a position, ordering; mechanisms: one element changes by a constant, an element copies another,
  a flag flips, an element changes only if a condition on another holds).
- FAR: families the organism never meets before the test, of the same kinds and other structure.
- SEALED: authored by Codex from a specification that contains the interface and the bounds, without the engine's
  operator table and without this repository's rule families. Stored under `research/sealed/`, hashes only in
  `research/sealed_hashes.json`. Not opened in E0-a. It is for a confirmation later and is used once.

For every rule in LIVED and FAR the generator records the length of the shortest program for it that we know in
the engine's language. That number is reported with every result (the generator problem).

## 2. The frozen test

Generated from seeds disjoint from every development world, written to disk and hashed before the first control
organism runs. Scored by a separate process on hidden cases. An item counts as valid when at least 19 of 20 hidden
cases are right (panels have two verdicts, so anything less is too close to chance).

| part | what it asks | what an organism can bring to it |
|---|---|---|
| A, retention | a panel or action of the organism's own world; hidden rows or states; no examples given, no search | its rule store |
| B, near | a new panel or mechanism from a LIVED family; 6 shown cases; a small search budget | library, grammar prices, witnesses |
| C, far | the same from a FAR family | the same |
| D, abstract | list tasks with no world: CA2-generator families from seeds that no result, runner or preregistration has used (enumerated before freezing, as PREREG_PROP1A did for 54 to 63) | the same |

Parts B, C and D are answered by `Genesis` at a budget counted in generated candidates
(`schedule.ResumableEnumerator.slice(cands=...)`) plus backward operations (`ops`), with CPU seconds reported
beside them. Wall-clock time is not a budget.

The test is taken by a fork that is discarded. Only counts reach the organism's journal.

Sizes, fixed here: 12 development worlds (seeds 200 to 211), each with 6 panels and 4 mechanisms of 3 actions
(18 rule-bearing things for part A); 20 items each in B, C and D per world. Worlds are the unit of analysis.

## 3. The organisms

All start from the same saved Genesis state (empty library, the 15 confirmed acquired witnesses admitted, profile
`pulsar.dev_default()`, stamp recorded) and take the same test at the same budgets, in one shuffled pool.

| organism | what it gets | in E0-a |
|---|---|---|
| NO-EXP | nothing; never steps in a world | yes |
| NO-EXP-3X | nothing, and three times the test budget | yes |
| CEILING | the true rules of its world as programs in its rule store, passed through `Genesis.consolidate(source='taught:ceiling')` so that library and prices are refitted on them | yes |
| SHUFFLED | the full loop, at the same steps and operations, in a world built from the same families with other seeds: as learnable as the real one, and about other rules | from E0-c |
| FROZEN-LIB | the full loop in the real world with `consolidate` switched off: rules are learned and stored, library and prices stay as at the start (Astra, (24)) | from E0-c |
| NO-RETAIN | the full loop in the real world, with rule store, library and prices reset at the end of every period (Astra, (28)): lives in EDEN and keeps nothing | from E0-c |
| CONVENTIONAL | never enters a world; spends the same search operations on `Genesis.learn` over CA2-generator training tasks from seeds reserved for it (Astra, (28)): compute-matched conventional practice | from E0-c |
| ORGANISM | the full loop in the real world | from E0-c |

SHUFFLED separates experience of this world from experience and compute in general. FROZEN-LIB separates what the
organism accumulates in its reusable knowledge from what the taught loop and the rule store do by themselves:
ORGANISM minus FROZEN-LIB on parts B, C and D is the only quantity in EDEN-0 that speaks about cumulative
knowledge.

## 4. Readings for E0-a, fixed now

Per part, over the 12 worlds:

- **Headroom:** CEILING exceeds NO-EXP by at least 4 valid items of 20 (part A: of 18) in at least 8 worlds.
- **Not compute:** CEILING exceeds NO-EXP-3X by at least 3 in at least 8 worlds.
- **Not at an edge:** median NO-EXP at most 14 of 20, median CEILING at least 6 of 20.

A part that meets all three is *usable*. Expected before the run, so that the result can be compared with it:
part A usable trivially (NO-EXP has no rules, so near 0 against near 18; it measures acquisition and nothing
more); part B usable; part C doubtful; part D probably not usable, because CA2's gain came from libraries learned
on related tasks and these rules are not related to list tasks.

**Consequences, fixed now.**
- B not usable: the families are too easy or too hard for the test budget. Adjust budget or families on *new*
  development seeds and re-run E0-a. No organism is built until B is usable.
- C or D not usable: recorded as "this instrument cannot show far transfer / transfer to abstract tasks even with
  perfect knowledge of the world's rules". EDEN-0 proceeds on A and B, and the transfer claims of (21) and (24)
  are left unaddressed by it and said to be so in every report.
- If NO-EXP already solves most of B from the 6 shown cases, experience has nothing to add there; shown cases go
  down or families get deeper, again on new seeds.

### 4a. Calibration on world 100 and what it fixed (2026-12-05; before the runner's commit and before any judged world)
World 100 is the calibration world and is never judged. Counts are deterministic. Thresholds above are unchanged.

- **Shown cases 6 → 16.** With 6 shown cases, 14 of the 40 answers to parts B and C were wrong rules that fit the
  shown cases, returned by plain search before any knowledge was consulted; the items measured ambiguity. With 16
  shown cases that count is 0 to 1.
- **Budget: 200,000 generated candidates per item** (600,000 for NO-EXP-3X). At 40,000 the instrument had no
  headroom on world 100: part B valid items NO-EXP 12, NO-EXP-3X 13, CEILING 12 of 20; part C 8, 16, 9. A
  diagnostic on the 8 part-B items of length 7 or more, each variant given 120,000 candidates: plain search finds
  1; the CEILING library **with its fitted prices** finds 6 (at 16,000 to 67,000 candidates); the same library
  with flat prices finds 1. So the taught knowledge can reach those items, the reach comes from the prices and not
  from the entries alone, and at 40,000 the 35 % share (14,000) starved it. 200,000 gives that share 70,000.
- **This is tuning the instrument on one world,** which is what a calibration world is for. Whether headroom
  holds on 12 fresh worlds, and against three times the compute, is what the run decides. If it does not, the
  consequences of section 4 apply as written.
- **Structure of the families, as built** (`exnihilo/eden/rules.py`): every rule is outer(concept(x)); a world has
  4 two-step concepts; LIVED and FAR differ in the outer. Rule lengths 4 to 9 nodes.
- **Deviations from the text above, recorded:** forward search only, so no witnesses are admitted (section 3);
  part D is 10 related and 10 unrelated tasks of CA2-generator seed 1000 + world seed, valid when all 8 hidden
  cases are right; 8 workers; one 600,000-candidate search used 477 MB and 93 CPU-seconds on this machine.

Also reported, without a threshold: rule lengths per family; valid items by rule length; CPU seconds per arm;
the share of B and C answers that fit the shown cases and fail the hidden ones.

## 5. The first developmental reading after E0-a (registered here so that it is not fitted later)

Astra's milestone (24), for E0-c: in each world, panels and mechanisms are marked *blocked* when NO-EXP fails them
at the item budget and CEILING solves them. The organism meets a blocked item, fails, spends a fixed number of
steps elsewhere, and returns. The reading counts blocked items solved on return by ORGANISM, by a matched fork
that spent the same steps and operations in a SHUFFLED world, and by FROZEN-LIB. For each item ORGANISM solves and
the matched fork does not, the rules or library entries acquired in between are removed one at a time from a fork
and the item is retried; the journal may name a cause only where removal makes the item fail again. Thresholds are
set after E0-a reports how many blocked items exist, and before any organism runs.

## 6. Persistence and operations, from the start

- State is three files per organism (Genesis state, rule store, world) plus an append-only archive and journal.
  A period ends with a save, a state hash in the journal, and a copy to a second location.
- Exact resume is a test: stop after any period, reload, continue; hashes equal an uninterrupted run.
- Bounded: a cap on archive bytes per period, on the working set given to the engine, and on operations per
  period. A period that would exceed a cap ends early and says so.
- **Snapshot.** A checkpoint is the Genesis state (portable already: GP1, one lineage) plus the rule store, the
  encoding version and the code commit. It runs the test parts without a world. Developer changes to code or
  encoding are a new version in the journal, so that a later gain can be assigned to us or to the organism.
- **Lineage.** One canonical organism. Every fork gets an id, its parent hash, its purpose (test, control,
  intervention) and its fate, as journal lines of the canonical organism. A fork never replaces the canonical
  state. Nothing a test fork did is merged back.
- **Interventions.** Any change a person makes to the world or the organism while it runs is a journal line with
  the person's action in the fixed request schema.
- **Zero-shot and adaptation.** Part A and the first attempt at parts B to D are zero-shot (no state change).
  Adaptation (the fork may learn on a part's shown cases before answering later items) is a separate column.
- Everything runs on the local machine in E0-a. Hosting (Astra, (25)) is a later decision of Frank's; nothing is
  rented and no cost figure here is measured.

## 7. Observatory beside it

A static, read-only page generated from the saved files may be built alongside E0-a. For E0-a it shows the
worlds, the test parts, and the control organisms' scores, and states that no learning organism exists yet. From
E0-c it shows the organism's rule store as programs, its last refuted predictions, its open hypotheses, its step
and operation counts, and its curve beside the curves of SHUFFLED and FROZEN-LIB. Every displayed sentence is a
rendering of one journal line. It adds nothing of its own, and it never attributes feelings or intentions to the organism.

## 8. Not in E0-a

The learning loop, exploration, planning, the case-split learner for rules with exceptions, a body, a 3D scene,
sound, the glyph language ((26)), an internal currency ((27)), Cosmos-made puzzles, hosting, an LLM interface.
Each is either a later stage of `docs/EDEN_READINESS.md` section 9 or an idea recorded in the outbox.

## 9. Capability gates for what comes after (asked for in (28); fixed before construction)

A gate is a result that must exist before a layer is built. Layers with no gate may proceed in parallel.

| layer | gate |
|---|---|
| Observatory page over saved files; persistence, checkpoints, lineage records | none; may be built beside E0-a |
| learning organism in the logical world (E0-b, E0-c) | G1: E0-a finds part B usable |
| any claim of development in the journal or viewer | G2: ORGANISM above SHUFFLED on the readings fixed before E0-c, worlds as the unit |
| a physics engine as part of the world the organism learns from | G3: a benchmark on this machine showing the engine replays a recorded action sequence to the same logical events across runs and machines, and the cost of one control world; until then the engine renders and embodies, and the logical world is authoritative |
| body with taught motor primitives in a 3D scene | none scientifically, if it only moves the canonical organism between logical places; it is taught and is labelled so |
| glyph language | G4: the organism holds rules it acquired (G2), since inscriptions must refer to something; held-back grammar from an outside author |
| internal currency and autonomous spending | G5: a reading, fixed beforehand, on which a learned allocation beats the best fixed allocation (the headroom check of (20)); never an input to the frozen test |
| structured senses replaced by acquired perception | G6: a SPECTRUM result; none exists (spec only) |
| continuous hosting | G7: the stability gate below passed; exact resume and migration tested locally (section 6); measured CPU and storage per period; Frank's approval of item and price |
| Cosmos-made or organism-made puzzles | G8: a result against M4A, which is negative today |

**The stability gate (Astra, (29); a hard gate before continuous operation; this is stage E0-d made explicit).**
Solving retention autonomously is not required to build EDEN or to begin learning in it. What is required before
an organism runs without end is evidence that its age does not make it worse. A long local sequence is run at
fixed budgets per period, counted in operations: at least several hundred experiences over many periods, the
exact numbers fixed after E0-c reports how long a period is. The frozen test is taken by a fork after each
period. A taught retention and retrieval rule is acceptable; it is named in the journal and replaceable. Measured:

| question | measure | fails if |
|---|---|---|
| does acquired knowledge stay useful | part B score by period, ORGANISM against FROZEN-LIB and NO-RETAIN | the late-period advantage over FROZEN-LIB is gone, or NO-RETAIN is as good |
| does experience damage what was known | part A items valid at an earlier period, re-tested at every later one | items once valid become invalid and stay so (forgetting or interference), beyond a margin fixed beforehand |
| do costs stay bounded | operations and CPU per answered item and per period, working-set size, by period | cost per item rises with age at fixed score |
| can it get knowledge back from the archive | rules dropped from the working set are needed again by construction (a puzzle returns after a long gap): steps and operations to restore, against learning from nothing | restoring costs as much as relearning |
| does cumulative experience help on the outside test | parts B to D by period against SHUFFLED and CONVENTIONAL, worlds as the unit | no advantage, or an advantage that shrinks with age |

The first, third and fifth rows are the branching-cost results (H28, HD1, CA1, SEL-0, branch sections 15.9, 19.2,
20.4) turned into a test of this organism. A fail does not stop the world, the Observatory or the short
experiments; it stops continuous operation and says which mechanism to replace. Retention mechanisms from the
MIRROR work enter later as versioned upgrades, tested on this same gate against the taught rule they replace,
with what was engineered and what was acquired stated separately.

## 10. Order of work

1. Tests first: world determinism, interface step counts, test hashing, scoring process isolation, exact resume.
2. Generator and families; rule lengths recorded.
3. Smoke on a calibration world (seed 100) that is never part of a run.
4. Commit the runner; then one run of E0-a on worlds 200 to 211; results to `results/eden0a-<date>/` with the
   stamp; readings of section 4 applied as written; RESULTS and registry entry, whatever the outcome.

## 11. E0-a result (2026-12-05; worlds 200 to 211; runner 1b57558 committed before the run; readings of section 4 as written)
`results/eden0a-2026-12-05/`. 200,000 candidates per item (600,000 for NO-EXP-3X), 8 workers, deterministic counts.

| part | NO-EXP median | NO-EXP-3X median | CEILING median | headroom worlds (need 8) | usable |
|---|---|---|---|---|---|
| A retention | 0 | 0 | 18 of 18 | 12 | yes (trivially, as expected) |
| B near | 17 | 17 | 18 | 1 | **no** (at the edge) |
| C far | 13 | 13 | 14 | 0 | no |
| D abstract | 11 | 11 | 10 | 0 | no |

- **B is not usable; gate G1 is not passed.** At this budget plain search already solves most near items, so
  perfect knowledge of the world adds almost nothing. Where it does add, it is on the long rules: length 8, 8 of 34
  without experience against 18 of 34 with the true rules; length 9, 5 against 8 of 18.
- C and D not usable, as expected beforehand for D; C was "doubtful".
- 28 to 33 answers per arm fit the 16 shown cases and fail hidden ones.
- **Consequence fixed in section 4:** adjust families or budget on new development seeds and re-run E0-a before any
  organism is judged. The evidence points at one change: part B restricted to rules of length 8 or more (where the
  true rules double what is solved), or a smaller budget. Calibration world 100 does not predict fresh worlds.

**Decision after the result (Frank and Astra, 2026-12-05):** the redesign of part B (rules of length 8 or more,
new development seeds) is recorded here and **deferred**; no re-run while the machine is compute-constrained and
the retention machinery is being replaced (MIRROR's composition-aware rule, 95 of 114 development targets against
34, unconfirmed). Engineering continues; formal developmental experiments resume on the integrated architecture.
Engineering smoke tests are not evidence of development.
