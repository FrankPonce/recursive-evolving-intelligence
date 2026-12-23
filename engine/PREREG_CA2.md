# Preregistration — CA2 confirmation on an independently authored family (frozen 2026-12-01, before authoring)

**Hypothesis (CA2).** A library compressed from the learner's own solutions to easy training tasks raises the number of
evaluation tasks solved (hidden cases correct) compared with plain enumeration at equal per-task wall-clock, when the
evaluation tasks share latent structure with the training tasks.

**Family.** Authored by Codex in an isolated folder containing only `research/task_spec_ca2.md` and the language code
(`orchestrator.py author ca2-sealed-v1 --sealed --isolated --spec task_spec_ca2.md`). The author never sees libraries,
results or this repository. Programs only; sealed (contents never viewed by Claude; hash committed before evaluation).
Inputs and outputs are generated deterministically by `examples/ca2_confirm.py` (seeded; 8 visible + 8 hidden cases;
lists of 3–9 integers in 0..99); programs that fail on a generated input are excluded and counted.

**Procedure (fixed).** Substrate base + A3 (no higher-order operators, matching the spec). Training: plain enumeration,
10 s per training task; library = top-8 compression (`ca2_diag.compress`, unchanged). Evaluation: 10 s per task,
answer = first program fitting all visible cases, scored on hidden cases. Arms run shuffled in ONE pool on this laptop
(12 workers): `empty`, `learned` (unrestricted, every macro cost 1), `learned-portfolio` (65 % empty, then 35 % learned).

**Primary endpoint.** `learned` − `empty` on the pooled reuse categories `shared` + `novel` (60 tasks).
**Success criterion:** difference ≥ +5 percentage points (≥ 3 of 60 tasks) AND paired 95 % bootstrap interval
(4,000 resamples over tasks, seed 0) above zero.
**Secondary (descriptive, no claims without correction):** per category (shared, novel, partial, misleading, unrelated)
for both learned arms; harm on `misleading` and `unrelated`; acquisition wall-clock and amortised end-to-end benefit
(acquisition seconds divided over the 150 evaluation tasks, compared with per-task seconds saved).

**One run.** No reruns, no parameter changes after the family exists. A failure is reported as a failure.

## Limitations recorded before execution (Astra's audit, 2026-12-01; endpoint unchanged)
* Tasks built from the same 8 concepts are not independent observations; the task-level bootstrap overstates precision.
  A success establishes evidence on THIS independently authored family, not universal transfer.
* Acquisition is wall-clock of a parallel phase; evaluation seconds are summed per task across workers: the amortised
  comparison is indicative only. Solution scanning happens after the timed enumeration (same for every arm).
* Eight hidden cases per task: a wrong program can pass by coincidence (same for every arm).
* Added before execution (procedural only): the runner refuses an existing output file and a family whose sha256 differs
  from `research/sealed_hashes.json` (`--allow-unregistered` exists only for smoke tests on fake families).
