# NEURO-C2: learned operand selection (frozen rule, committed before any screen result)

**Status:** frozen 2026-12-21, before any screen result. COMPASS-1 item B. Branch `claude/neuro-c2`, from main bac4afe
with `claude/scheduler2` cc8a14a merged in (value-pool export). Development material only; sealed material is never
read. Training uses only generated tasks from known programs.

## Mechanism (`rei/neuro_c2.py`, single-shot extra `NC2`; off by default)

- **Adapted from CrossBeam** (github.com/google-research/crossbeam @ c43cb523fa9887513fb18bf088eb588f3fec5835, Apache-2.0;
  algorithms reimplemented, no code copied; see `third_party/README.md`):
  - the bottom-up proposal loop;
  - sequential pointer scoring of argument positions, P(a | op, T) P(b | a, op, T), with incremental type masks;
  - UniqueRandomizer sampling of argument tuples without replacement (K = 10 tuples, at most 100 samples per operator
    per round);
  - on-policy training: a ground-truth tuple missing from the beam is added as the positive, and the miss is recorded.
- **REI's parts:**
  - the value pool: `rei/value_pool.py`'s native bulk export where the enumerator is native, otherwise the same fields
    from a Python enumerator;
  - property-bit and encoding-equality features;
  - a per-(operator, position) linear scorer trained with numpy (`experiments/NEURO-C2/train.py`) and evaluated in plain
    Python (`rei/neuro_c2_model.json`);
  - behavioural duplicates counted apart from syntactic ones;
  - every pointer score and proposal charged under `rei/work.py`.
- **Operators:** concat; element-wise combinations of two lists (+, b−a, a−b, ×, max, min, mod); number arithmetic;
  list × number (take, drop, snoc, nth) and number × list (cons); comparisons; conditional selection (d_ifl, d_ifn).
- **Order:** REI's ordinary solve, with every default mechanism (exact inverse witnesses, COMPOSE complements, D_COVER4,
  MH2V), runs first on 90 % of the allowance. NEURO-C2 runs only when that solve returned no program, on what remains.

## Run (Verda, launched by the main session; `experiments/NEURO-C2/verda_neuro_c2.sh`)

- **Arms:**
  - `NEW+ALL+M2r+W2` = the current main default (D_COVER4 + MH2V);
  - `NEW+ALL+M2r+W2+NC2` = the default + NEURO-C2.
- **Runs:**
  - single shot, work 10 s, fresh state, native3, seq-8192, on dev592, dev83 and SM55;
  - wall 10 s on dev83.
- **Unit gate:** tests.test_neuro_c2, test_mh2, test_multihyp, test_profiles, test_value_pool, test_v7, test_work must
  pass.

## Frozen adoption rule

NEURO-C2 is adopted (NC2 joins the default) if, against the current default, all of these hold:
1. hidden-valid is **not lower on any work set** (dev592, dev83, SM55);
2. hidden-valid is **higher in total** over the work sets;
3. wrong fits are **not higher in total**;
4. hidden-valid on **wall 10 s dev83 is not lower**.

**Reported regardless:**
- NEURO-C2 stage runs and solves;
- proposals, behavioural / syntactic duplicates and scores (from the rows' route `neuro_c2` and the stage statistics);
- per-task gains and losses;
- the training log (missed actions per iteration, held-out generated-task solves).
