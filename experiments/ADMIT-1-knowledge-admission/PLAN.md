# ADMIT-1: can REI keep what she learns without it damaging her future reasoning? (development plan)

Written 2026-12-18, frozen at this commit, before any ADMIT-1 run.
- Approved direction: the owner and the advisor (Astra), with Astra's 10 requirements of 2026-12-18.
- Design: `docs/research/knowledge-admission-proposal.md`.
- Code: `rei/admission.py`, `Rei(retention=..., activation=...)`.
- Tests: `tests/test_admission.py`.

**Milestone: positive lifelong transfer.** Accumulated experience should make REI more capable on genuinely new
problems under a fixed 10 s reasoning budget.

## What is new

**Knowledge tiers:**

| tier | holds |
|---|---|
| episodic | every solved experience (`Rei.pool`, visible cases only) |
| procedural | semantic memory |
| quarantine | kept, never offered |
| probation | offered (at most 6 per task) **during learning only** |
| concept | admitted |

**Admission and activation are separate decisions.** Admission decides what becomes a concept; activation decides
which concepts a task is offered. Concepts are never demoted for disuse.

**Activation modes:**
- `all`;
- `relevant` (top-k, `Rei.select`);
- `random`: k random concepts, a **size-matched control** for `relevant`.

**Entering probation** uses learner-available signals: recurrence and compression, ranked together, with novelty on
REI's own probes and size as gates. No single signal is required.

**Promotion** happens when a probationer is used in a solution found after it entered probation: demonstrated
utility on an independent experience, which removes the admission paradox. **Expiry**: 3 unused rounds → quarantine,
revivable if the candidate recurs.

**Chronological:** every decision uses only REI's own solutions so far. No hidden or evaluator information is used.

## Material

8 fresh Sonnet development families, from the unchanged brief and unread by the implementer:
- **pool families Q0-Q3** (`D:/automata-eval/ab1/dev7/`);
- **evaluation families R0-R3** (`D:/automata-eval/ab1/dev8/`).

The hashes are in `RESULT.md`. Nothing sealed is used.

## Part 1: frozen-pool diagnostic (`run.py --part pool`, then `--part frozen`)

1. **Pool.** One REI (today's default) learns L0 → L2 of Q0, Q1, Q2 and Q3 in order. Every solved experience is
   written chronologically.
2. **Arms.** Each arm replays the same pool chronologically under its own policy, consolidating at the same level
   boundaries. In Part 1, admission uses the signals only (`probation=False`), because nothing is re-solved during
   replay.
3. **Evaluation,** with learning off, at 10 s per task:
   - the Q families' L3 and controls (*held-in* compositions);
   - the R families' L1-L3 and controls (*transfer*).

| arm | retention | activation |
|---|---|---|
| F-A | all | all (REI before ADMIT-1) |
| F-B | episodic only | — |
| F-C | procedural only | — |
| F-D | admit | all |
| F-E | admit + canonicalization | all |
| F-F | admit | relevant |
| F-G | admit | random, size-matched to F-F |

**Readings (descriptive, the diagnostic):**
- storage tier vs damage: A vs B vs C;
- admission: D vs A;
- canonicalization: E vs D;
- activation: F vs D;
- intelligent vs merely fewer operators: F vs G.

## Part 2: genuine continual learning (`run.py --part continual`)

- **Lifelong arms** run R0 → R1 → R2 → R3 in order. For each family: learn L0-L2, consolidating after each level;
  evaluate L3 and controls with learning off; carry everything to the next family.
- **FRESH** is a new REI per family (today's default).

| arm | retention | activation |
|---|---|---|
| C-A | all | all (REI before ADMIT-1) |
| **C-D** | admit + probation | relevant (**the full design**) |
| C-G | admit + probation | random, size-matched (control) |
| C-H | admit + probation | all concepts active (separates admission from activation) |

## Decision rule (Part 2; frozen)

Sums are of L1-L3 hidden-valid solves over the families **after the first** (R1, R2, R3), where carried knowledge can
matter.

**The full design (C-D) is adopted** as REI's default (retention `admit`, activation `relevant`, for new forks; the
living lineage only after a separate commit) **only if all four hold:**
1. **Positive lifelong transfer:** Σ(C-D − FRESH) > 0, with more families positive than negative;
2. **better than the current behaviour:** Σ(C-D − C-A) ≥ +3;
3. **better than fewer random operators:** Σ(C-D − C-G) ≥ +2;
4. **controls:** C-D's controls (all 4 families) ≥ FRESH's controls − 2.

Everything else is descriptive:
- C-H (admission alone);
- tier counts and promotions;
- realized compute per phase (reasoning including selection, consolidation/admission, replay);
- Part 1 readings.

A negative result is recorded as such, without tuning on Q or R.

## Execution

- **Verda,** within the owner's $50 for the day; on-demand, deleted after each run; the watchdog armed.
  - Machine 1: pool, then frozen.
  - Machine 2: continual.
  - Both CPU.16V.64G, or the same available type for both. Each Part runs entirely on one machine, so its arms
    compare on the same hardware.
  - Workers: at most 14 on 16 vCPUs.
- **Smoke tests:**
  - **local** (done): all three parts on tuned-on G0/J0/K0/K1 at 1 s and 2 tasks per level; 0 errors; the lifecycle
    is active (probation → promotion → quarantine);
  - **Verda smoke**: the same archive and command with `--smoke --secs 1`. It must fetch complete outputs before the
    full run.

## Material hashes (I/O files; materialized before freezing; nothing dropped)

| family | I/O sha256 | | family | I/O sha256 |
|---|---|---|---|---|
| Q0 | `4cf09deb…2c6f` | | R0 | `f29c124c…8d2e` |
| Q1 | `1a758096…5006` | | R1 | `fc389a91…ec84` |
| Q2 | `21578659…aeb2` | | R2 | `849c4243…689d` |
| Q3 | `2a4870a8…e45e` | | R3 | `1fce3aef…85a9fa` |
