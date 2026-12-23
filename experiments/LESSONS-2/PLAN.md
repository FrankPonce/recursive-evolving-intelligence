# LESSONS-2: the SMALLER-LESSONS kill test on fresh concepts, pieces hidden against visible (plan, before running)

**Status:** plan, runner and tests, 2026-12-23, written before any run and before the material exists. Builder: neuro-a.
Material and custody: mbx (fresh concepts). Launch: the main session, once. Development evidence (same-vendor author).

**Why:** the owner decided on 2026-12-23 that decisions use the paired comparison against the baseline, not a fixed
count. On the spent SMALLER-LESSONS steps, VISIBLE-1 won 32 steps and lost 0 against hidden pieces, with 1 wrong piece
of 33 (`../SMALLER-LESSONS/VISIBLE-1.md`, "Owner decision after the result"). This test asks whether that carries over
to whole concepts REI has not seen.

**Question:** on fresh hard concepts, does making the current step's own pieces visible to ordinary search let the
kill-test chain acquire concepts that the chain with hidden pieces does not?

## Material (mbx; the builder never opens it)

- **Concepts:** 40 fresh concepts in sl1's format: `concepts.json` (ids, `group`), `concepts.py` (`draw`,
  `draw_hidden`) and `witnesses.json` (one witness program per concept, written before seeing any result of this
  test).
- **Hard:** today's single-shot REI should not acquire them directly at 10 s, as with sl1's set. mbx reports this
  count, or the main session arranges it.
- **Staging:** by the main session. mbx sends the SHA-256 hashes and the counts: witnesses exact on 64 cases, steps per
  concept.

## Arms (the same concepts, each concept and arm in its own process)

Each chain arm is the kill test's chain, unchanged: the frozen `killtest.py` functions, the mechanical post-order cut
of the witness, the same skip rules, 10 s per step, and the STEPPING-STONES gate (20 inputs, one relearn at 5 s).
Kept pieces are offered in every later step. The arms differ only in how **the current step's own pieces** reach
ordinary search. The step's own pieces are the kept pieces of its direct child steps that are learned procedures.

| arm | the step's own pieces | everything else in the store |
|---|---|---|
| **HIDDEN** | hidden, as in sl1 (only rei/relevant.py's one-call stage sees procedures) | hidden |
| **VISIBLE** | visible to ordinary search (`rei.taught.visible`, off by default elsewhere) | hidden |
| **SEEDED** (only if SEEDED-1 is net positive) | visible, and seeded at level 0 of BIDIR's forward enumerator (`rei.seeds`) when their declared input type is the step's input type | hidden |
| **CONTROL** (no lesson) | a fresh REI with no pieces learns the concept directly, through the same gate and relearn, at the **largest** chain work among the concept's arms (cap 300 s) | none |

List → list pieces are library entries and visible in every chain arm, as in sl1.

**Acquired** means the concept's last step was kept by the gate and is exact on its 32 hidden cases. **Kept wrong**
means it was kept by the gate but not exact on the hidden cases. A wrong answer is counted as bench_mode counts it,
reported apart.

## Rule (written before the run)

**Main comparison, VISIBLE against HIDDEN, paired by concept:**

  net = (concepts acquired by VISIBLE and not by HIDDEN) − (the reverse) − 2 × (VISIBLE's concepts kept wrong − HIDDEN's)

| verdict | condition | what follows |
|---|---|---|
| **INVALID** | a row error, or a witness not exact | no conclusion |
| **GO** | net > 0, **and** the one-sided paired sign test over the concepts that differ gives p < 0.05 (at least 5 wins with 0 losses) | the next step toward a default: VISIBLE's own frozen tests, including no harm on the 724 |
| **PROMISING** | net > 0, not significant | report the counts; the next step is **more concepts**, not a stop |
| **NOT POSITIVE** | net ≤ 0 | the line ends |

**Also reported** with the same measure (net, wins, losses, extra kept wrong, p):
- VISIBLE against CONTROL;
- HIDDEN against CONTROL;
- if SEEDED runs: SEEDED against VISIBLE, HIDDEN and CONTROL.

**Descriptive, per arm:**
- acquired, kept wrong, and final programs that use a piece;
- steps taught, kept and kept wrong;
- pieces offered and seeded;
- kept steps calling an offered piece;
- work.

**What GO would not show:** that VISIBLE is harmless on the 724, which needs its own frozen check before any default.
It also says nothing about independent material, since the author is same-vendor.

## Budget and run

- **Steps:** per concept, the chain runs about 5 to 20 asked steps at at most 15 s each, per arm. The control gets at
  most 300 s.
- **Estimate:** sl1's rate was 1,719 reference s in about 140 s on 2 workers. 40 concepts × 2 to 3 arms plus the control
  is about 5,000 to 8,000 reference s, so expect **10 to 20 minutes on 4 CPUs**.
  - The SEEDED arm runs BIDIR on the Python enumerator (no native seeding API), which is slower in wall time but
    identical in charged work.
- **Workers:** `WORKERS=N` may exceed the physical cores without changing results (work budgets; one process per job).
- **Smoke:** `SMOKE=1` on the builder's toys (`../SMALLER-LESSONS/toys_kill.py`), all three arms, budgets 2 s, 1 s and
  5 s. It fails (exit 3) unless VISIBLE wins at least one toy concept against HIDDEN. Locally, toy K3 at 2 s was missed by
  HIDDEN and acquired by VISIBLE and SEEDED, both calling the offered piece, and the control missed it.
- **Command:** `MATERIAL=<staged dir> ARMS=HIDDEN,VISIBLE[,SEEDED] bash experiments/LESSONS-2/verda_lessons2.sh`
- **Files:** `lessons2.py`, `verda_lessons2.sh`, `tests/test_lessons2.py` (sign test, paired measure, rule).

## Disclosures

- Development evidence: concepts and witnesses by a same-vendor model (mbx).
- The chain's steps come from the teacher's program: a pass says a teacher can raise her with visible pieces, not that
  she finds the steps herself.
- The rule was changed by the owner after VISIBLE-1's result, and this plan records it before LESSONS-2 runs.
