# STEPPING-STONES material: specification for the custodian (mbx), revised, one page

**Status:** revised (2026-12-22). For the main session to pass on.

**Purpose:** does REI's score on new tasks rise when she first learns a concept's parts, keeping each part only after
an honest check (`PLAN.md`)?

**You author everything. The builder (neuro-a) never opens it.** The runner reads it on Verda inside the frozen run and
prints aggregates only.

## What to write

**16 new concepts** on integer lists and whole numbers. Allowed inputs: one integer list, or a list plus one whole
number.

**Do not use:** the ASK1-PRETEST concepts (H01 to H12, E12), anything derived from failed development tasks, ORACLE-2's
concepts, or family files. Make them concepts a programmer would name.

**Mix by FORM and SIZE (required):**
- at least 6 concepts whose shortest program is short (6 to 14 nodes) but uses a window, index or filter-predicate
  body;
- at least 6 long, plain compositions (20 or more nodes).

The two groups are reported apart; if only the long group gains, the claim covers only that group.

**For each concept:**

| field | what |
|---|---|
| `id`, `types` | neutral id (S01 to S16); input and output types |
| `generator`, `reference` | `gen(rng) -> input` in the dev592 range; `f(input) -> output`, raising `Undefined` for every input outside the concept's domain (the reference answers the gate's broad typed inputs; undefined ones never count) |
| `witness` | a REI kernel program, verified exact on 64 generated cases |
| `parts` | 2 to 4, in teaching order, each a natural task with its own `generator`, `reference`, `witness` and `types`. Types follow the concept: **at least a third of all parts must not be list → list** (predicates, element functions, lookups) |
| `placebo_parts` | the same number, witness sizes within ±2 nodes and the same types, but no use for C or its transfer tasks |
| `transfer` | 4 tasks that need C, never C itself: **2 chains** (C, then a further step) and **2 non-chains** (C as one branch of a condition, on a derived input, inside a map or filter body, or combined with another concept of this set) |

## Cases and checks

- **Generators:** the runner draws all cases with its own seeds (visible 8, gate inputs from broad typed inputs, hidden 32). Generators must give at least 6 distinct outputs in 8 draws.
- **Your checks before handing over** (counts only):
  - every witness is exact on 64 cases;
  - each transfer witness uses C as a step;
  - placebo sizes are within ±2 nodes of the parts they match;
  - the form/size mix above holds.

## Format and custody

- **Layout:** `stones/concepts.json` (ids, types, fields, sizes, regularities) and `stones/concepts.py` (generators,
  references); witnesses in `stones/witnesses.json`, read only by the runner's checks.
- **Location:** outside the repository (for example `D:/Repos/rei-build/stones/custodian/`), with SHA-256 hashes sent to
  the main session. Never in git.

**Disclosure on every result:** "concepts, parts, placebo parts and transfer tasks written by a same-vendor model (mbx),
which also wrote the witnesses."

**Questions back to the main session:** is 16 × (parts + placebo + 4 transfer) feasible today, and does any concept need
an input type beyond the two above?
