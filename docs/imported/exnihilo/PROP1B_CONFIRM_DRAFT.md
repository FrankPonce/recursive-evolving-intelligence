# PROP-1B confirmation: DRAFT protocol (not frozen, not run; 2026-12-02)

Status: draft for Astra and Frank. The dev pilots (docs/RESULTS.md "PROP-1B") were positive for discovery only, so this
draft covers discovery. Downstream utility needs a different task source first (see section 6).

## 1. Hypothesis
Discovery equipped with Cosmos's acquired witnesses (v2 archive, 18 certified, sha256 pinned) certifies more witnesses
for unfamiliar operators than forward-only discovery, than forward discovery with 4x the candidates, and than discovery
with matched sham witnesses. All arms use the same samples, the same forward run, and count budgets.

## 2. Fresh, independently authored operators (the main change from the pilots)
- **Who writes them.** About 20 operators, written by someone other than this session (Codex in authoring mode, or
  Astra), as Python implementations over int/list values.
- **What is withheld from the author:** the acquired archive, the witness forms Cosmos found, the pilots' operators.
- **What is withheld from the runner until freeze:** no inverse is written; the operator file is hashed at freeze.
- **Required mix:**
  - concat-shaped and d_mul-shaped operators (to separate acquired from human witnesses, which the pilots could not)
  - operators whose inverse needs two or more chained steps
  - operators with no inverse expressible in the substrate (false-discovery control)
- **Tiers** are assigned by the author before any run, from the definition alone.

## 3. Arms and budgets (fixed in advance)
- **Arms:** FWD, FWD+ (k = 4), COSMOS, HAND, SHAM, exactly as in `examples/prop1b_discover.py`. The runner, `Gen1Counted`
  and the archive are pinned by hash.
- **Budgets:** C = 20,000 forward candidates; O = 200,000 backward operations; depth 3.
- **Sampling:** 5 sample seeds per slot; seed list fixed. At most 6 workers.
- **Machine load** is recorded. It cannot change outcomes (counts), only the CPU columns.

## 4. Endpoints
- **Primary:** per-operator difference in certified slot instances, COSMOS − FWD+. Bootstrap 95 % CI over operators.
  Pass if the lower bound > 0.
- **Controls:** COSMOS − SHAM (lower bound > 0); false discoveries on author-declared inexpressible slots (must be 0 for
  COSMOS, or no more than FWD).
- **Secondary (reported, not decisive):**
  - COSMOS − HAND
  - derivation mix (single / composed), also at C = 5,000
  - discovery CPU

## 5. Compromised-run rule
- A slot instance is invalid if its samples cannot be drawn (fewer than 5). The run is void if more than 10 % of
  instances are invalid.
- Any change to the runner after freeze voids the run.

## 6. Downstream utility: not ready
- **Why:** in the pilots, the acquired generic witnesses already solve almost every `f(P(x))` task (ORACLE ceiling
  +6 of 132), and adding new witnesses raised budget exhaustion.
- **What is needed before a downstream confirmation:**
  - **(a)** a task source where the new operator's inverse is required. Example: tasks whose sub-programs are deeper
    than the forward table, with the new operator at the top or nested.
  - **(b)** an access policy that tries new-operator witnesses only on goals that could come from that operator, e.g.
    a cheap rebuild test before recursion, as a dev step.
- **Headroom check first:** a confirmation should require ORACLE − BASE >= 15 % of the backward-needing tasks on a
  development run before freezing.
