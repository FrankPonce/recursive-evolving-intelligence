# GUIDE-2b: small guides that learn from REI's own search, measured by work until the target is built

**Status:** FROZEN (2026-12-22) with its harness, after dream1's yes on b444a6c (protocol v4); the freeze commit adds only a guard on the constants.
Development material only. It replaces GUIDE-2 (`experiments/GUIDE-2`, freeze 650b551, superseded before any run; see
`experiments/GUIDE-2/SUPERSEDED.md`).

**Rules:**
- `smart-search.md` build G, with Amendments 1 to 3.
- The shared protocol `docs/research/small-guide/BAKEOFF-PROTOCOL.md` **v4**. The shared modules
  `experiments/SMALL-GUIDE/split.py`, `replay.py`, `arms.py` and `cards.py` are imported unchanged.
- This is the single merged ranker run of the SMALL-GUIDE bake-off: neuro-a runs it, and dream1's arms come from
  `arms.py`. dream1 approves this plan before the freeze.

**No solver change.** The build (off by default; the final test unchanged at +5 of 724, no set down more than 2, wrong
fits at most +2, lifelong not lower) is a later plan, and only after a GO here.

**Files:**
- `guide2b.py`: the harness.
- `featk.c` and `featk.py`: the native feature kernel and its Python reference.
- `verda_guide2b.sh`: the run script.
- `tests/test_guide2b.py` and `tests/test_guide2b_kernel.py`: the unit gate.

## Source

Root-LTS (arXiv 2612.27053), read in code at `google/root_lts_cm` @378fe67 (Apache-2.0; nothing copied):
- **Policy:** π(a) = (1 - ε) softmax(Σ known-context rows β[row, a]) + ε / |A|.
- **Rerooter:** the cost of a node is the minimum over its ancestors of Δdepth / (w · π).
- **What is lost here:** REI's pool is a shared DAG, so the tree guarantee does not carry over. `replay.path_keys` is
  the protocol's nearest rule for a shared pool, and restarts are a value bonus on it.
- **What carries over:** dream1 verified that the 10x on Boxoban Hard is fair inside the paper and that restarts earn
  it, so restarts are a measured variant here.

## Data (protocol v4)

No dev592, dev83, SM55, concept, custodian or sealed material is used for training, tuning or offline judging.

**Worlds.** 300 worlds. World w has 5 distinct integer lists, length uniform in 3..8 and values uniform in -5..20,
drawn from `random.Random(sha256('guide-2b-worlds-v1', 'inputs', w))`. Only integer lists are used: text and
multi-argument inputs are out of scope, and this is stated with every result.

**Two vocabularies,** half the worlds each (seeded hash of the world):

| vocabulary | what | record | completes |
|---|---|---|---|
| base | REI's single-shot language and substrate, her library entries as named operators | to level 4, cap 300,000 executed candidates | level 4 (about 210k; level 3 about 12.8k) |
| taught | base plus the 64 entries of TEACH's default store as named operators | to level 3, cap 400,000 | level 3 (264k and 297k in the smoke) |

**Split.** `split.part(program, world, held_out_entries)`, imported unchanged. Family and world must fall in the same
part. Any target that uses a held-out operator (the 4 in `HELD_OUT_BASE` and the 16 `held_out_entries` of the taught
store) goes to `new_ops`, on test worlds only. `replay.overlap` is printed for every part. On `val` and `test`, all three
shares must be 0, or the run stops and the result does not count.

**Record.** `replay.record(xs, max_level, cap)`, unchanged: every executed candidate, in today's order, with its
operator, argument values (element bodies as body ids), result value and level.

**Targets.** Values that meet all of the following:
- first kept at depth 3 or more, on a **completed** level (the record's last level counts only if it ended before the
  cap);
- not constant over the inputs;
- in a defined part.

Per world, at most 8 `train`, 4 `val`, 8 `test` and 4 `new_ops` targets, stratified by depth with a seeded RNG.

**Labels: `replay.decision(rec, target, level, drop_ops)`, unchanged.** For each target and each level up to its depth,
the decision is that level's candidates:
- **right:** new at that level and on a derivation of the target;
- **left out:** rebuilds of an already-built value;
- **dropped:** candidates of held-out operators, for `train` and `val`.

At most 15 right and 80 wrong per decision, seeded, and at most 3,000 training decisions. M1 uses the same labels.

**Realism set (test only, opened once, never in the smoke).**
- **Source:** REI's own hidden-valid solutions to TEACH's generated tasks (`experiments/TEACH/results/2026-12-21/solve`).
  Each task is regenerated from its id with `families.make_task`, and its world is the task's visible inputs.
- **Counted and skipped:**
  - programs with a CONST-1 literal (`c_`; 53 of 558 solutions);
  - programs equal to a taught entry (27);
  - programs with fewer than 3 operators;
  - targets below depth 3, on an incomplete level, constant, or missing from the record.
- **Size:** at most 60 solutions, seeded, on the taught vocabulary.

## g (reported only; Amendment 3)

g is the growth into each record's last completed level (candidates at that level over candidates at the level before),
as a geometric mean over records, per vocabulary. Every result says whether its factor exceeds g.

**Known before the freeze:**
- A 6-world laptop toy on the taught vocabulary gave g ≈ 67 (levels 1 and 2: 96 and about 6,500 candidates).
- The smoke below gave 16.6 for base (into level 3) and 41.4 for taught (into level 3).

## M3, the bar: work until the target is built, guide time charged

**Replay:** `replay.replay(rec, target, key)`, unchanged, a best-first search over the record:
- An entry becomes available when its argument values are built.
- The smallest key is taken; ties go to today's order.
- The search stops when the target is built.
- It returns taken (picks), scored (entries made available), built values, and whether the target was reached.

**In-task arms** (LIVE, SOFT+TASK, PRE+LIVE) change their scores during the search. They use `heap_replay`, which the
unit gate checks equals `replay.replay` exactly on random fixed keys, including an unreachable target (the smoke checks
it again on every world).

**Today's order:** key = level, ties by record index. It replays to exactly the record index of the target's first
construction.

**Work** (protocol v3 charge unit), in candidates of REI's native enumerator:

W = taken + (scored × us_per_choice + built values × us_per_value + per_target_us + fixed_us) / t_native

- **t_native:** the mean time of one **executed** candidate of REI's native enumerator (`rei/native_enum.py`, the work
  meter's `executed`; picks are executed candidates), on 6 records' inputs to level 3 or 2 seconds. Only `e.run` is
  timed, not the constructor or the warm-up. The time per generated candidate is reported beside it.
- **us_per_value:**
  - Values the kernel encodes are charged the native kernel's time per value: bits only for arms that use no card
    relation, bits plus the 41 relations for the others.
  - Values it cannot encode (floats, bools or floats inside structures, integers beyond 2^62) are computed by the Python
    reference and charged Python's time per value.
  - The replay returns a count of built values, not the set, so the flagged part is charged at the flagged share among
    the record's values kept up to the target's depth. This is an expectation, not an exact count, and it is disclosed.
  - If the target itself cannot be encoded, every value goes through Python, and the flagged share is set to 1.
  - In the smoke, 9.6 % to 12.7 % of values were flagged, almost all of them lists of bools. The kernel now encodes
    those too (kind 6 below).
- **us_per_choice and per_target_us:** each arm's numpy scoring time, including per-candidate feature assembly, split
  into an intercept and a slope:
  - per_target_us is the time to score 1 row (for example, PRE's per-target table);
  - us_per_choice is (time for the whole record − time for 1 row) / (rows − 1).

  There is no native kernel for scoring, so both are charged as measured. In-task arms use their base arm's values (PRE
  or SOFT).
- **fixed_us:** time measured during the replay, at its Python duration:
  - in-task checkpoints: Python features, fitting, and re-scoring of the entries available at that moment (entries that
    become available later are charged through us_per_choice);
  - PRE's restart bonus (the value table's logits).
- **Arms without features** (TODAY, UNIFORM, G2, RANDOM, FREQ) are charged no value cost. TODAY is charged picks only.
- **Measuring the constants:** on the run machine, under the replay's load (W processes measure at once, one per
  physical core), each a median of 3, with the median over processes kept, on records of the run's sizes. They are
  written to `constants.json` before any choice on `val`.
- **Not charged:** converting a value from its JSON key into the kernel's arrays (`featk.encode`). REI's native core
  already holds values in typed native form. Its cost is measured and reported as `encode_us_per_value`. For every
  candidate, the summary also gives the factor with it charged (`factor_with_encode`, descriptive).

**Descriptive charge modes,** never deciding:
- picks only;
- Python features over t_native;
- Python features over t_python (one Python enumerator candidate).

For each arm, the summary says whether it fails on picks alone or only after the charge.

**Summary:** `replay.summary`, the geometric mean over targets of W_today / W_arm, with a 95 % bootstrap interval over
worlds (2,000 resamples), plus the share of targets never reached. A target the arm never reaches counts the whole record
as its picks.

**Can the interval tell 5x from 3x?** That needs a high/low ratio below 5/3, which is a half-width of 0.255 in log
terms.
- In the smoke records, a noisy fixed-key arm had a standard deviation of world-mean log factors of 1.1 (4 worlds; a
  crude estimate).
- With about 90 test worlds that gives a ratio of about e^(2 × 1.96 × 1.1 / √90) ≈ 1.58. That is under 5/3, so 300
  worlds are used.
- The summary reports `interval_tells_5_from_3` for every candidate. If the run's spread is larger than estimated, the
  interval is reported as it is and the verdict still follows the frozen rule below.

## Keys and scales (every scoring arm, chosen on `val`)

Each arm's raw scores are divided by their standard deviation over training candidates, giving z. Then `val` chooses:
- **form:**
  - **level:** key = level − m · z;
  - **path:** step = max(0, log Z_level − m · z), summed by `replay.path_keys`. log Z is a constant per level, arm,
    multiplier and vocabulary, estimated on `train` as log mean N_level plus the log mean of exp(m · z) over wrong
    candidates.
- **multiplier:** m in {1, 2, 4, 8, 16}.

This is done for every arm, FREQ included.

**Restarts** (PRE only): path keys with a value bonus. The bonus is max(0, the logit of a value table trained on values
on the target's derivations against other values), passed to `replay.path_keys(rec, step, bonus)`.

**G2:** REI's old context table (`engine/exnihilo/guidance.py:fit_context` on the train targets' programs, tier 2 for
unused contexts). Its step is the operator's own cost (level − Σ vlevel of the arguments) plus Σ adj(op, slot, root of
the child), summed by `replay.path_keys`.

**Uniform-LTS:** path keys with every step 1. It separates the replay's own effect from the guide's.

## Candidates (five) and their variants

| candidate | arms | variants scored on `val` |
|---|---|---|
| 1. **PRE** | context tables trained beforehand | level and path forms × 5 multipliers; path with restarts × 5 |
| 2. **LIVE** | the same model fitted from zero inside the task | level form × 5 multipliers |
| 3. **SOFT** | `arms.SoftCards`; SOFT+TASK adds in-task `observe` | SOFT: 2 forms × 5; SOFT+TASK: weight {5, 20, 80} × multiplier {1, 4} |
| 4. **TREE** | `arms.Trees` on `arms.features(X, T, D, desc)`, one or two rounds | 2 forms × 5 for each round count |
| 5. **MB** | `arms.Mushroom`, random or learned expansion | 2 forms × 5 for each mode |

The best variant on `val` (charged M3 factor) speaks for its candidate on `test`. The choices are written to
`choice.json` before `test` is opened.

**PRE.**
- **Contexts per argument slot:** each of the 14 property bits of the argument against the target; the 14-bit code; the
  argument's kind.
- **Score:** Σ contexts (β[ctx, op] + γ[ctx] · descriptor(op)). γ is shared across operators, so an operator unseen in
  training is scored through its card.
- **Loss:** −ln(Σ_right e^s / Σ_decision e^s). With one right candidate this is root-LTS's convex loss; with several it
  is not convex, which is disclosed.
- **Fitting:** Adam, 3 epochs, L2 1e-4.

**LIVE.** At 1,000, 4,000, 16,000 and 64,000 picks, PRE's model is refitted from zero, using only what the search has
seen so far:
- **values:** at most 100 values built since the last checkpoint, each relabeled as a target;
- **right steps:** that value's producers executed so far (at most 8);
- **wrong steps:** at most 32 entries available so far at the same level.

The queue is then re-keyed. All checkpoint time is charged as fixed time.

**SOFT+TASK.** The cards are copied per task. At each checkpoint, `observe` receives the first executed producer of each
new value, with T and D as **shares** of the examples.

**TREE.** 200 trees per round, with the size prefix (50, 100 or 200) chosen per round count on `val` decision ranking
(M1 top 10), before any replay. The second round retrains on every right candidate plus the 10 highest-scored
candidates per decision under round one.

**MB.** dream1's `arms.Mushroom`. The first `partial_fit` gets 600 decisions (where the learned expansion is trained),
then the rest one decision at a time. The headline is the better of random and learned on `val`. A gain is credited to the
sparse layer only if that variant also beats `none` and `dense` on `test`.

**Descriptive arm:** PRE+LIVE (LIVE started from PRE's weights, multiplier 4).

**References** (the tuned ones choose form and multiplier on `val` like the candidates):
- today's order;
- uniform-LTS;
- random (seeded);
- operator frequency, FREQ (log(1 + count among right training steps); tuned);
- G2;
- logistic regression on `arms.features` (tuned);
- an MLP of 2 × 64 (tuned);
- MB-none and MB-dense (tuned);
- NC2 (M1 only, on its own operators).

**Features.**
- **X:** per slot, the 14 property bits, the kind (4), present (1), and the 41 card relations held on every example where
  defined (and defined at least once). That is 60 bits per slot, with no operator name or index.
- **T and D:** the relation counts.
- **Learned arms on X:** all use `arms.features(X, T, D, desc)` (LOGREG, MLP, TREE, MB).
- **Operator cards:** `cards.mine` for every operator and entry of the taught vocabulary, mined once, seeded. Held-out
  operators get cards too, since a card describes an operator from its own runs and never from targets.

## The native feature kernel

- **What it computes:** `featk.c` computes, per value against one target, the 14 property bits, the kind of example 0,
  and the 41 relations of `cards.RELATIONS` as held and defined counts.
- **What it encodes:**
  - integers, bools and flat integer lists;
  - lists of ints and bools with at least one bool (kind 6: equal to the flat list with the same numbers, as in Python;
    no relation is defined on them);
  - lists without numbers (nested lists, records, text) and other non-numbers, compared by a 64-bit hash of the
    canonical serialization.
- **Fallback:** everything else is flagged and goes through the Python reference, which is also the definition: Python
  `ref_bits` and `cards.holds`.
- **Gate:** `tests/test_guide2b_kernel.py`, required on the run machine (`GUIDE2B_REQUIRE_KERNEL=1`). It checks exact
  equality of bits, kind, T and D on adversarial values of every kind and on a real record, with and without relations.
- **Laptop check before the freeze:** a 32-bit driver gave 0 mismatches in 215,016 value-target pairs (kinds: 7,921
  int, 3,456 bool, 18,805 flat list, 980 int-and-bool list, 4,932 list without numbers, 2,897 other, 4,324 flagged).

## Bar (Amendment 3, protocol v4; fixed now)

**GO** if at least one candidate, in its variant chosen on `val`, reaches on `test`:
- an M3 factor (charged, geometric mean) of at least **5** over today's order; **and**
- an M3 factor higher than both **G2** and **operator frequency** (FREQ in its `val`-chosen variant).

Otherwise NO-GO: stop and report.

**g** is reported only. Every factor is quoted with whether it exceeds g in each vocabulary.

**Expected ceiling on real tasks,** quoted next to every M3 result: ASK-RETRY opened 15 of 410 failed dev592 tasks
(3.7 %) at **6** times today's work (not 5), with real tasks and the unchanged order. In the random 50, it opened 0 at
60 s and 2 at 600 s.

## Reported, not bars

- **M1:** the right step in the top 10 and top 100, at the target's own level (`replay.decision` labels).
- **M2:** microseconds per scored choice and per value (`constants.json`).
- **M4:** M1 and M3 on `new_ops`, with no retraining.
- **M5:** M1 and M3 on the realism set.
- **M6:** training time per learned arm.
- **Breakdowns:** by depth and by vocabulary; the not-reached share; uniform-LTS against today's order.
- **Dropped for cost** (protocol order: variants and worlds first, then the large library):
  - the large-library reading;
  - PRE's learning curve;
  - the family-by-family forgetting reading.

## Integrity counts and stops

**Counts:**
- worlds, records and candidates per level;
- completed levels per vocabulary;
- targets per part and depth;
- training decisions and right rows;
- replay rows per part;
- not-reached shares;
- realism solutions used and skipped, with reasons;
- the flagged share;
- overlap for every part.

**Stops** (the run stops on any of these):
- any error in records, realism, `val` or `test`;
- nonzero overlap on `val` or `test`;
- a missing native kernel;
- a failed unit gate.

## Smoke (Verda `SMOKE=1`)

**What it runs:**
- the smoke salt `guide-2b-smoke-v1` (never the run's worlds), full caps, 24 worlds;
- the `smoke` command on 4 worlds with alternating vocabularies;
- the pipeline through `val`, `test` and `new_ops` replays on smoke worlds (no realism).

**What it prints:** counts, timings and a projection of the full run's CPU time. It never prints M3, a choice or a
verdict.

**If the projection exceeds about 2 hours on 32 cores,** the run is not launched. A recorded amendment then cuts, in
order:
1. `new_ops` targets to 2 per world;
2. SOFT+TASK to weight 20 only;
3. worlds (with the interval note above).

**Laptop smoke before the freeze** (Python backend, 4 worlds, `GUIDE2B_CAPS=20000,400000`):

| | base worlds 0, 2 | taught worlds 1, 3 |
|---|---|---|
| levels (candidates per level) | 32, 774, 12,725 / 12,911, partial 4 | 96, 6,868 / 6,666, 296,847 / 263,821 |
| top completed level | 3 | 3 |
| growth into the last completed level | 16.4 / 16.7 | 43.2 / 39.6 |
| right steps per decision (median, max) | 1, 2 | 2, 8 and 1, 5 |
| heap replay equals `replay.replay` | yes | yes |

- Overlap between the first and second halves of the smoke targets was 0, 0, 0.
- The full `val` arm list ran on one target with no error: 134 variants before SOFT+TASK was trimmed, 131 now. In-task
  arms dominated the time: SOFT+TASK about 2 s per variant, LIVE about 1 s, on a 20k record.

## Outputs, cost, disclosures

**Committed** (aggregates only):
- `offline.json`, `choice.json`, `constants.json`;
- `records.json` (info only), `realism.json`, `overlap-*.json`, `smoke.json`, `tree_n.json`;
- `env.txt`, `unit-*.log`, `run.log`.

Records, decisions, models and replay rows are never committed.

**Estimate:** about 1.5 to 2 hours on 32 cores, under $15:
- records and cards: about 10 min;
- `val`: about 45 min, dominated by the in-task arms;
- `test`: about 20 min;
- `new_ops`: about 10 min;
- realism: a few minutes.

The smoke's projection replaces this estimate before the launch.

**Disclosures:**
- Generated integer-list worlds only; two vocabularies.
- Records are capped; base targets come from levels 3 and 4, taught targets from level 3.
- Restarts are a value bonus on path keys, not root-LTS's minimum over ancestors.
- G2 was fitted on the same training targets.
- PRE's loss is not convex with several right steps.
- The flagged-value charge is an expectation from the flagged share.
- Encoding values into the kernel's arrays is not charged; its cost is reported.
- Scoring and in-task fitting have no native kernel and are charged as measured.
- One run. dev592 and every evaluation set are untouched.
