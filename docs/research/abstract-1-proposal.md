# ABSTRACT-1: typed schemas by anti-unification, retrieved by structure (design and one-run development check)

**Status:** owner priority (transfer-plan.md, pieces 2 and 3). Development prototype behind a switch; one development
run, then a decision.
- The readings in §5 were fixed on 2026-12-20, before any result.
- Development material only: dev9, plus EXT-3's 77 development tasks.
- Nothing changes the living lineage.

## 1. Why

- REI's knowledge is concrete programs over integer lists, retrieved by surface behaviour. That prevents moving it
  across families and domains.
- A schema keeps a program's shape and turns its constants and sub-bodies into typed parameters. Retrieval by
  domain-neutral structure finds a schema for a task whose values look nothing like the source's.
- **Lesson from CONST-1 + B1:** more knowledge can crowd out search. So schemas live apart from the library, never
  enter an enumerator's operator table, are capped in number, and compete by measured reuse.

## 2. Mechanism (`rei/abstract1.py`, switch `S`; off = nothing patched)

**Schemas** (built outside solves: at memory load and after every consolidation; recorded, not charged, like
consolidation):
- **Sources:** REI's solved experiences with their visible cases (`rei.pool`), plus the preloaded memory corpus and
  lessons. The corpus makes schemas available even in a static screen.
- **Normalize:** constants become single literal leaves (CONST-1's `compacted`).
- **Group** sources by task signature (below), and anti-unify pairs within a group: Plotkin's least general
  generalization, with typed holes.
  - Two different constants give a `const` hole.
  - Two different higher-order bodies give one `body:<op>` hole; bodies are parameters, never descended into.
  - Any other difference gives a hole of the kind the parent operator expects there (`number`, `list`, `bool`, `*`).
  - Repeated identical differences share one hole.
- **Keep:** at most 3 holes, at least 2 fixed operator nodes, and coverage of at least 2 sources.
  - Score = covered sources × fixed nodes × (1 + measured reuse); the top 24 are kept.
  - Each hole remembers its observed fillers (at most 8).
- **Generic element type:** holes are typed by the kernel's kinds, and schemas use REI's list operators. A schema
  learned on integer lists therefore applies unchanged to any sequence type that shares those operators (LANG-STR's
  strings).

**Signatures** (domain-neutral: only equality, order and lengths of visible values, never the values):
- output kind;
- length relation: eq, d±k, const, var;
- element relation: subsequence, permutation, subset, new;
- dependence, for equal lengths: pointwise, prefix-state, window, other;
- monotone output.

The same signature arises for integers and characters; this is unit-tested.

**The ABSTRACT stage** (share 0.05 of each solve, before REI's plan; unused time passes on):
1. Compute the task's signature and retrieve up to 6 schemas: exact match, then coarser keys, ranked by score.
2. Instantiate the holes:
   - `const` and `number` holes: observed fillers, then CONST-1's data-derived constants;
   - `list` holes: observed fillers, then deduce's structural steps;
   - a root map's body hole (`h_map`, `e_mapi`, `e_mapw` over a hole-free list argument): LANG-2b's
     `induce.synthesize` on the element constraints, then observed fillers;
   - other holes: observed fillers.
3. Verify at most 48 instances per schema on all visible cases with the kernel. Constants are digit-built, so programs
   are storable.

**Measured reuse:** a learned solve via `abstract1` increments its schema's `uses`, which raises the schema's score at
the next rebuild.

**Work:** signature reads (`visits_logical`), each scored retrieval (`retrieval`), each instance (`generated`), kernel
verifications, and clock reads (`structural`), all through `rei/work.py`.

## 3. Integration and harnesses

- **Screen** (`experiments/CONST-COMPOSE-1/screen.py`): arms X1 and B1+X1 (abstract1 on FIXED, or on DECOMPOSE).
  `--jsonl` takes EXT-3's converted development tasks.
- **Trajectories** (`experiments/MBX-A0-S0-diagnostics/cascade.py`): arms X1 and B1+X1, added additively.
  - Schemas are rebuilt after every consolidation.
  - Per solve: abstract1 route and schema id.
  - Per session: schema count, total reuse, top schemas.
- **"New default" stand-in:** main is adopting DECOMPOSE on every solve (= B1) as the default, with STORE-1 and
  native3. Until that lands, the pair is **B1 vs B1+X1**. Merge main and rerun when it lands.

## 4. Run (one Verda job; `experiments/CONST-COMPOSE-1/verda_abstract1.sh`)

| part | arms | material |
|---|---|---|
| static | B0, OFF, B1, B1+X1 (X1 reported) | 592 dev tasks; EXT-3 77 dev tasks |
| trajectories | FIXED, B1, B1+X1 (X1 reported) | dev, 4 rotations × 8 sessions |

10 reference seconds, v7.

## 5. Readings fixed before the run (development; one run, then a decision)

- **Integrity:** OFF ≡ B0 on every row; exam fingerprints unchanged; cascade FIXED rows unchanged by the harness edit.
- **Static:** B1+X1 vs B1 — hidden-valid net and wrong-fit delta on dev and on EXT-3, plus the number of abstract1-route
  solves.
- **Trajectories:**
  - B1+X1 vs B1: exam hidden-valid (cold, eval L3, controls), wrong generalizations, controls per session (the
    interference check);
  - schema count and reuse (solves via abstract1, hidden-valid) by session.
- **Decision rule:**
  - **Promising**, and worth a preregistered Stage B with transfer material (TRANSFER-1): B1+X1 ≥ B1 + 3 in
    trajectory exams, with controls and wrong generalizations no worse by more than 1 per stream, and schema reuse ≥ 4
    hidden-valid solves.
  - **Construction-only:** static gains without trajectory gains.
  - **Negative:** below B1 in trajectories. If so, check controls per session for interference.

## 6. Open

- Library entries lack visible cases, so they enter schemas only through the solved programs that contain them.
- Schemas over strings arrive with LANG-STR; the signatures and holes are already element-generic.
