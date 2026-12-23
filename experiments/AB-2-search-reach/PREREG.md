# AB-2 pre-registration: search reach, and the recursive loop on top of it

ADR 0003; AB-1's finding was that level-1 reach gates the recursive loop. This is written and committed before any run
on the sealed families. The code is in this folder: `solvers.py`, `deduce.py`, `loop.py` and `run_natural.py`. The
engine code is used unchanged:
- `exnihilo.search` (the enumerator);
- `exnihilo.pulsar` (fast paths);
- `exnihilo.genesis` and `exnihilo.backward` (bidirectional reasoning);
- `exnihilo.witnesses` (the PROP-1A confirmed archive of witnesses REI acquired herself).

Label: **independent machine-authored tasks (Sonnet, same vendor as the implementer), one author.**

## 1. What was audited and reused (owner's instruction: audit before building)

- **PULSAR** (`exnihilo/pulsar.py`) was in the engine but **OFF by default**, so AB-1 ran on the reference path. Its
  `accelerated` profile gave about 8× more candidates in 20 s on our tasks (81,748 against 10,172), one level deeper.
  The source documents ×4.62 enumeration and 63 → 107 valid solves at fixed time.
- **VOID/CONSTELLATION PROP-1A:** REI's acquired, certified witnesses are already confirmed (sealed family 46 → 99 of
  166). They are used through Genesis's bidirectional reasoning (W20R).
- **Structured synthesis.** The engine's Σ2 synthesizer (`sigma2_synth.py`) targets a different language (Σ2), so
  `deduce.py` reimplements its core decompositions for REI's list DSL:
  - structural chain → map / filter / filter-map core;
  - per-element subgoals;
  - data-derived parameters.
- **MBX (mushroom-body associative selection)** is not in this repository and has never been tested on search. It is
  **deferred to a separate arm** (AB-3). If used, it will be imported verbatim from Automata with provenance.

## 2. Arms (all 10 s per task, equal wall-clock; every program is verified on the visible cases)

| solver | what it is |
|---|---|
| `ref` | AB-1's search: reference enumerator |
| `full` | structured decomposition (30 % of the budget), then PULSAR forward search (20 %), then backward search with REI's acquired witnesses, then forward search resumes |

Library arms, as in AB-1:
- `none`;
- `onestep`: the top 12 abstractions from the solver's own level-0 solutions, frozen;
- `recursive`: grows by the top 12 new ones after every level.

That gives 6 arms in `loop.py`. Both solvers use substrate A5: AB-1's A4 plus a cumulative sum, a standard idiom
added during AB-2 development.

## 3. Material

**Primary: four new families, H1-H4.** Each was written blind by a separate Sonnet subagent from the same graded brief
as AB-1 (`D:/automata-eval/ab1/authoring/brief-v2.txt`). The implementer has not seen them.
- Validator: 0 errors for each.
- Materialized: 74 tasks each, 0 dropped.
- Levels: 12 at level 0, 12 at level 1, 20 at level 2, 20 at level 3, and 10 controls.
- Totals: level 1 has 48 tasks; levels 2 and 3 have 160.

| family | source SHA-256 | I/O SHA-256 |
|---|---|---|
| H1 | `a7d362bd76195a1df49a4c231deaf29a57dd42dee7c34bad5d64cc53ae7c5a0c` | `2e828a9234c30e08fdeca180726daa0feffb564eb98f21e676f7825bf86cff4c` |
| H2 | `cf36bf0e8811c64269cb1e33255f03517d62f3373872f786e7ff1eae64d6201f` | `086a92452c878a7e852a7596e74e74d77bed7d65094cdec81511771ffad30de6` |
| H3 | `fe566616a37dac0a89f2696816817f4bd86693a09c33639cf860bbff7a26cc05` | `a755a737a7e12a6839503c57c0133c7575ec196d7a5c103d67ec39b7b9e6f02e` |
| H4 | `b43a7824cc04ce9d3e0489b397576d4e496f193f3067931e46bd44bec9cf157f` | `631bb3a7d7bcb873e9d3dfcc3d858a05e332ffd0a35284adbd5bdaa9a0655714` |

**Secondary: natural reach on F1-F4.** These are AB-1's first, ungraded families, written as natural Python. They were
sealed and never run.

| family | I/O SHA-256 | tasks |
|---|---|---|
| F1 | `edcd2f65752eae84e10ec3cfca80c7f87698649eef61c7abec5e26238eaf4f33` | 62 |
| F2 | `a102df5c1a6c8425013a8ae338f2bd4d10d66b71f447032544a5a98fb7f214c7` | 62 |
| F3 | `c204c7a41ca87ca62d44d9b949aed01d9f78aada8b3fb57f3ca4a3f3d8475bd7` | 62 |
| F4 | `5b4be0e58d98a3cb04029669620fa6718aec62ea46416c62463eca82381f8ece` | 62 |

## 4. Runs (once each)

```
python experiments/AB-2-search-reach/loop.py D:/automata-eval/ab1/sealed/H1-io.json ... H4-io.json \
    --out D:/automata-eval/ab1/ab2-H.json --seconds 10 --workers 18
python experiments/AB-2-search-reach/run_natural.py D:/automata-eval/ab1/sealed/F1-io.json ... F4-io.json \
    --out D:/automata-eval/ab1/ab2-F.json --seconds 10 --workers 18 --arms ref,full
```

## 5. Endpoints (paired by task; 95 % bootstrap with 4,000 resamples, seed 0, as computed by the runners)

- **P1 (reach, decisive):** `full:none` − `ref:none` on level 1 (48 tasks). All three must hold:
  - the difference is at least +6;
  - the interval lies above zero;
  - at least 3 of the 4 families are positive.
- **P2 (the loop, decisive; AB-1's primary, rerun):** `full:recursive` − `full:onestep` on levels 2 and 3
  (160 tasks). All three must hold:
  - the difference is at least +8;
  - the interval lies above zero;
  - at least 3 of the 4 families are positive.
- **P3 (combined, descriptive):** `full:recursive` − `ref:recursive` on levels 1-3.
- **P4 (recursion, descriptive):** the share of round-2 entries built on earlier ones.
- **P5 (harm):** `full:recursive` − `full:none` on controls must be at least −2.
- **S1 (natural reach, secondary):** `full` − `ref` on all F1-F4 tasks (248, no library). It counts as positive if the
  difference is at least +8 and the interval lies above zero.
- **Decision.**
  - **If P1 and P2 hold:** search reach and recursive abstraction together are REI's working core loop. The next
    step is AB-3: search improves itself, through new witnesses or learned search guidance (MBX against simple
    baselines), measured the same way.
  - **If P1 holds and P2 fails:** reach is fixed, but the loop does not compound on fresh families.
  - **If P1 fails:** the dev reach gain did not transfer.

## 6. Development record (readable families G0 and F0 only)

**Ablation with no library** (G0 + F0, 10 s per task):

| arm | L0 (of 12) | L1 (of 24) | L2 (of 40) | L3 (of 39) | natural controls (of 20) |
|---|---|---|---|---|---|
| ref | 10 | 5 | 1 | 0 | 2 |
| pulsar | 10 | 6 | 1 | 1 | 2 |
| bidir | 10 | 7 | 1 | 1 | 5 |
| deduce | 11 | 11 | 1 | 1 | 3 |
| **full** | **11** | **12** | **1** | **1** | **6** |

**Loop on G0** (`loop.py`):

| arm | L1 | L2 | L3 | controls |
|---|---|---|---|---|
| ref:recursive | 7 | 9 | 4 | 0 |
| **full:recursive** | **10** | **14** | **7** | **2** |
| full:onestep | 10 | 2 | 0 | 2 |
| full:none | 10 | 1 | 1 | 2 |

- `full:recursive` − `full:onestep` on L2 and L3: +19, with 19 wins, 0 losses and interval [13, 25].
- `full:recursive` − `ref:recursive` on L1-L3: +11, with 13 wins and 2 losses.
- Round-2 entries built on earlier ones: 12 of 12.

**`deduce.py` design choices made while looking at G0 and F0:**
- the structural operator set;
- the constant set (0-10, 20, 25, 50, 100, and data-derived values);
- the preference for round thresholds;
- prefix chains of up to 3 steps, with reverse as the only suffix.

## 7. Disclosures and limits

- **Same vendor, one task style.** The authors are Claude Sonnet and the implementer is Claude. The tasks are
  integer-list functions only.
- **Shaped toward composition.** The graded brief shapes tasks toward composition. The ungraded F1-F4 (S1) are the
  check on natural tasks.
- **Some design was fitted to dev families.** `deduce.py` was developed on G0 and F0. Its operators and constant
  preferences encode common list idioms, which is built-in knowledge, labelled as such.
- **Wall-clock budgets.** Counts depend on machine speed. The paired comparison within one run is the claim.
- **Clustered tasks.** Tasks within a family are clustered, so the per-family sign criteria matter.
- **MBX not tested here.**
