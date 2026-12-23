# AB-1 pre-registration: does REI's learning compound? (recursive abstraction over a graded curriculum)

ADR 0003. Recursive Evolving Intelligence, operationalized as a loop:
1. solve with the current library;
2. compress REI's own solutions into new abstractions;
3. solve harder tasks with the grown library.

This is written and committed before the single run on the sealed families. The code is in this folder:
`ab1v2.py`, `materialize.py` and `substrate_a4.py`. The engine (enumerator `exnihilo.search` via `examples/ca2_diag.solve`) is
unchanged. Label: **independent machine-authored tasks (Sonnet, same vendor as the implementer), development
algorithm, one author.**

## 1. Questions

- **Q1 (evolving, decisive):** on harder tasks (levels 2 and 3), does a library that keeps growing from REI's own
  solutions beat a library learned once from the starting experience?
- **Q2 (recursive):** are later abstractions built from earlier ones?
- **Q3 (harm and baseline):** does the recursive library hurt on unrelated control tasks? How much does any library
  help over plain search?

## 2. Material (sealed; written blind)

Four families, G1-G4, each by a separate Sonnet subagent that could read only
`D:/automata-eval/ab1/authoring/brief-v2.txt` and run the validator. The authors wrote Python reference functions over
lists of 3-9 integers in 0..99, structured as a curriculum:
- level 0: 12 single steps;
- 6 hidden concepts, each built from 2-3 of the steps;
- level 1: 12 single-concept tasks;
- level 2: 20 two-concept compositions;
- level 3: 20 tasks with 3-4 concepts, at least half reusing level-2 pairs;
- 10 controls that use no concept.

The implementer has not seen the code or the I/O. `materialize.py` ran with `python -I` outside the repository; it
printed counts only and dropped tasks whose reference failed on a generated input.

| family | source SHA-256 | I/O file SHA-256 | tasks (dropped) |
|---|---|---|---|
| G1 | `45ac6b2e4cebbd39704bac92f3abb51cb64882751307d291a8de87e94d51adef` | `8af2a92a667fbd4e25e43db98d20d5dcd67f936958828278dc619f2bdb0a4bdc` | 73 (G1-L3-13) |
| G2 | `21d3bdb525ef10b80e1e1e4df942ee2514509bf43da84b90a602aafd045687b7` | `f10e971aeda7463fe5b9ae468305a97b88ef95044c99deb2b64bd043ceac2182` | 74 |
| G3 | `faf484dbe395e4296788ac8da7016826252b0a6a3ff0f13bcef47d7be70259cb` | `258784a2e074d138a67f54f273b609b233eca27244d6187b62cc88ce83d6d22e` | 74 |
| G4 | `6719a3c120c77c28ccad2b809a1824eda00daff9031294e8527bccbd32c2e452` | `a7dc096eb3878f3679d9eb251f86e7b7b091e06450a52f1e6cc00ceab12a90e4` | 73 (G4-L3-18) |

Levels 2 and 3 together hold 158 tasks across the four families.

## 3. Procedure (fixed)

```
python experiments/AB-1-recursive-abstraction/ab1v2.py D:/automata-eval/ab1/sealed/G1-io.json \
    D:/automata-eval/ab1/sealed/G2-io.json D:/automata-eval/ab1/sealed/G3-io.json D:/automata-eval/ab1/sealed/G4-io.json \
    --out D:/automata-eval/ab1/ab1-sealed.json --seconds 10 --workers 18
```

- **Arms** (`ab1v2.py` docstring):
  - **none:** plain enumeration;
  - **onestep:** the top 12 abstractions from the level-0 solutions, then frozen;
  - **recursive:** adds the top 12 new abstractions after every level, from all of its own solutions so far;
  - **onestep+:** a size control drawn from level-0 solutions only.
- **Substrate:** A4 (A3 plus numeric sort, floor division, every-other) plus map and filter.
- **Budget:** 10 s per task.
- **Scoring:** the first program fitting the 8 visible cases must also fit the 8 hidden cases.
- **Scheduling:** all jobs of a level run shuffled in one pool, and levels run in order.
- **Library rule** (all arms): subtrees of size at least 3, including whole solutions, scored by count × (size − 1).

## 4. Endpoints and success criteria

- **Primary (Q1):** recursive − onestep on levels 2 and 3, pooled over G1-G4, paired by task. All three of the
  following must hold:
  - the difference is at least +8 tasks (5 % of 158);
  - the paired 95 % bootstrap interval lies above zero (4,000 resamples over tasks, seed 0, as computed by
    `ab1v2.py`);
  - at least 3 of the 4 families show a positive difference.
- **Q2 (recursion):** pooled over families, at least half of the entries the recursive arm adds at round 2 (after
  level 2) contain an earlier entry as a proper subtree.
- **Q3 (harm):**
  - recursive − none on controls must be at least −2 (pooled, 40 tasks);
  - recursive − none on levels 2 and 3 is reported;
  - onestep − none on levels 1-3 (a CA2-style one-step library) is reported, descriptive.
- **Decision.**
  - **If the primary holds:** REI's learning compounds on independently written tasks. That is the first direct
    evidence for the "recursive evolving" claim. Next comes search reach (the deeper fix), measured as the gain in the
    level-0 and level-1 solve rate.
  - **If the primary fails:** report it as a failure. The G0 development gain did not replicate, and the loop needs
    rework before any claim.

## 5. Development record (seen and used)

**F-series (`NOTES.md`).** With ungraded families, plain search solved 1 of 22 starter tasks at 60 s. That finding led
to:
- the graded brief (level 0);
- substrate A4, whose three operators were chosen after seeing F0's failures;
- the new library rule. CA2's rule needs a subtree to recur in at least 2 solutions, so a level of single steps
  yields nothing. Whole solutions are now kept.

The F-series families F1-F4 were never run, and stay unused and sealed.

**G0 (readable development family, 73 tasks), 10 s per task, one run:**

| level | none | onestep | recursive | onestep+ |
|---|---|---|---|---|
| L0 | 9 of 12 | — | — | — |
| L1 | 3 | 5 | 5 | 5 |
| L2 | 0 | 0 | **8** | 0 |
| L3 | 0 | 0 | **2** | 0 |
| controls | 0 | 0 | 0 | — |

- **Recursive − onestep on L2 and L3:** +10, with 10 wins and 0 losses, interval [5, 16].
- **Recursive library growth:**
  - round 0: 4 entries;
  - round 1: 8 entries, 4 of them built on earlier ones;
  - round 2: 12 entries, all 12 built on earlier ones.
- **onestep+ equaled onestep:** level 0 yields only 4 candidates, so the size control cannot grow. On G0 it does not
  separate library size from library content.

## 6. Disclosures and limits

- **Same vendor, one task style.** Every task author is Claude Sonnet, and the implementer is Claude. The tasks are
  integer-list functions only.
- **Shaped toward decomposition.** The brief shapes families toward composition (concepts built from steps, and
  level 3 reusing level-2 pairs). That is the curriculum the loop needs, but it is also why reuse is possible at all.
  A positive result shows that REI's loop exploits compositional structure when it exists. It does not show that
  this structure is common in the world.
- **Weak size control.** onestep+ cannot exceed the level-0 candidate pool, so it is a weak control for library size.
- **Clustered tasks.** Tasks within a family share concepts, so the task-level bootstrap overstates precision. The
  per-family sign criterion partly addresses this.
- **Wall-clock budgets.** Exact counts depend on machine speed. The paired comparison within one run is the claim.
- **Engine operator bug, not fixed.** The engine's text-order `sort` remains (changing it would alter earlier
  results). A4's numeric sort is additional.
- **One author** (Claude) designed everything.
