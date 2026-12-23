# DREAM-1: offline replay and dreams for GUIDE-1 (CROSS-1, 2026-12-20)

**Status:** implementation done behind a switch (`rei.replay.ENABLED`, off by default). Local smokes, determinism checks
and a development evaluation are done. Heavy generation runs on Verda (`verda_dream1.sh`), launched by the main session.
GUIDE-1's model and scoring belong to MBX; DREAM-1 only generates the data.

## Method (from DreamCoder, PLDI 2021 / arXiv 2006.08381, main text and supplement S4.3, S4.6)

DreamCoder's dreaming sleep trains its recognition model Q(program | task) on two kinds of data:
- **replays:** the best programs found while awake;
- **fantasies:** programs drawn from the library, run on inputs taken from the training tasks.

Its Algorithm 5 keys fantasies by observable behavior and keeps only the shortest program per behavior. Training on that
MAP target is what breaks syntactic symmetries. Q is a bigram over trees: Q(child | parent, argument index, task).
Replays and fantasies are mixed 50/50.

`rei/replay.py` adapts this to REI, using only REI's own acquired knowledge:

| kind | what | rules |
|---|---|---|
| replay | acquired programs: `Rei.pool`, `Rei.solutions`, named library entries `d_l<hash>`, memories with provenance `acquired` (optional `taught` / `transferred`) | run on generated inputs; REI-best-only operators go through STORE-1's `translate` when importable; a shorter program with the same behavior is recorded as `canonical`, usually the named library call |
| dream | `q o p` (p fills q's outer input) and splices (p applied to one subterm of q), over replays; with `depth3`, a second round adds the surviving dreams as parents | rejected when: ill-typed; erroring on more than half the probe set; constant; near-constant (one output on more than 75 % of valid inputs); identity; over 40 nodes or over 200 kernel nodes per execution; behaviorally duplicate (shortest program per behavior wins, ties by dump order) |
| specialization | replays and dreams whose outputs commute with relabelings of the input's elements, tested on probe values 100..199 (disjoint from lengths and constants) | `equality`-generic (any bijection) is run on number, char, word and event sequences; `order`-generic (order-preserving bijection) on number, char and word only. Every target domain is re-verified; specializations share one `family` id |

**Inputs.** Inputs are generated deterministically per signature from a sha256-seeded RNG. Probe sets mix three value
scales: REI's own visible-case ranges, 0..99 and -50..50. Edge cases come first: empty, singleton, sorted, reversed,
repeated. Authored inputs are never copied. Examples are chosen output-diverse.

**Records.** Each record follows `dream1-record-v1`:
- always `generated: true`, `authored: false`;
- program, canonical, library closure, type, examples;
- GUIDE-1 property signature: MBX's `io_signature` when importable, else a fallback, version recorded;
- ABSTRACT-1 signature when importable;
- operators, abstractions, shape, DreamCoder bigrams, cost, origin, family.

**Provenance.** Each batch writes `records.jsonl` and `manifest.json` (git sha, config, source fingerprint, counts by kind
and by rejection reason, work counted but not charged to any solve, file hashes). It also appends a line to
`ledger.jsonl`. `replay.register_model(...)` appends a model line that cites the manifests the model trained on.

**Feeding GUIDE-1.** `replay.to_guide1(batch)` runs MBX's `rei.guidance.generate.from_program` inside REI's language
context, with the record's library closure installed, and returns `guide1-example-v1` rows. Each row's provenance points
back to its DREAM-1 record. `replay.training_examples(batch)` yields (task view, MAP target with bigrams) pairs for a
DreamCoder-style recognition model.

## Interfaces with other sessions

- **MBX (GUIDE-1):** `rei.guidance.properties.io_signature` and `generate.from_program`. Verified against MBX's
  uncommitted `rei/guidance` in `D:/Repos/rei-wt-mainmerge`, mounted read-only on `rei.__path__`.
- **const-compose (ABSTRACT-1):** `rei.abstract1.sources_of` and `signature`, used when importable.
- **STORE-1:** `rei.translate.translate`, used when importable.
- **lang-str (POLY-1):** element domains are pluggable (`_domain_map`). Events are text tokens until POLY-1 defines them.
  Text-operator programs need `rei.lang_str`'s context, which is not wired yet.

## Results (development, local, laptop at most 2 workers)

| check | result |
|---|---|
| unit tests (`tests/test_replay.py`) | 10 OK, about 1 s |
| smoke: living lineage HEAD (186 solutions, 178 library entries; read-only) | 292 sources: 181 replays, 135 dreams, 156 specializations in 67 families, about 6 s |
| determinism | byte-identical records and manifest across PYTHONHASHSEED 1 / 777, and across fresh processes (`run.py --det`) |
| runner (`run.py`, 2 seeds, 1000 dreams, depth 3, 2 workers) | 2,197 records in 41 s; `--det` identical |
| GUIDE-1 integration (MBX's trainer on one batch) | 5,106 `guide1-example-v1` rows in 10 s; model trains (AUC 0.97 on MBX's random, leaky holdout) |

**Evaluation 1: random split of HEAD's replays (`eval_guide1.py`). Superseded by evaluation 2.**
- The value-ranking AUC is at ceiling in every arm (0.99 or more), so it cannot separate the arms.
- Bigram bits per node are confounded by the library: HEAD's library was mined from all solutions, the held-out ones
  included, so dreams built from library entries contain held-out structure.

**Evaluation 2: temporal (`eval_temporal.py`, the clean design).**
- Setup: one DREAM-1 batch from lineage checkpoint 0003 (100 solutions, 102 library entries; 120 replays, 582 dreams,
  156 specializations). The targets are the 35 programs REI solved later, by checkpoint 0007.
- GUIDE-1 value-ranking AUC on the later programs: replays only 0.960; replays + dreams 0.977; replays + dreams +
  specializations 0.978; dreams only 0.977.
- Bigram bits per node: no consistent ordering. Replays only is best at smoothing 0.05; replays + dreams is best at 2.0.
- Reading: dream data improves GUIDE-1's ranking on REI's future solutions by about 0.017 AUC. This is descriptive only:
  one split, 35 targets, one seed.
- The confirmatory question is solves at equal work with GUIDE-1 in search, trained with versus without DREAM-1 data.
  That is MBX's experiment, run on Verda.

## How to run

```
python -I experiments/DREAM-1/smoke.py --dreams 300 --out scratch/dream1/smoke
python -I experiments/DREAM-1/run.py OUT --source lineage --seeds 0-3 --dreams 2000 --depth3 --workers 2 --det
python -I experiments/DREAM-1/eval_temporal.py OUT --past 0003 --future 0007 --guidance-path D:/Repos/rei-wt-mainmerge/rei
bash experiments/DREAM-1/verda_dream1.sh smoke     # Verda: about a minute; then `full` (32 seeds x 20000 dreams, about 4-5 CPU-h)
```

Outputs go to `scratch/` (gitignored) by default, and on Verda to `results/dream1/`. `data/`, `benchmarks/`, `engine/`
and `D:\automata-eval\` are refused as output paths. `run.py` refuses sources whose path names sealed or custodian
material.

## Open items

1. **POLY-1:** when lang-str's shared types land (`rei/seqtypes.py`?), map `_domain_map` domains to them, and execute
   text-operator programs inside `rei.lang_str.task_context`.
2. **STITCH-1:** if its abstractions live outside `Rei.library`, add them as a source.
3. **Richer sources:** pickled end states of development cascades (larger pools with visible-case ranges) give better
   input profiles than the lineage. `run.py --source state.pkl` accepts them.
4. **Mix:** DreamCoder trains on a 50/50 replay / fantasy mix. The trainer should sample by kind instead of taking the
   raw counts: dreams outnumber replays about 5 to 1 at 1000 or more dreams.
