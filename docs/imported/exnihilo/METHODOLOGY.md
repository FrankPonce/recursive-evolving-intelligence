# EX NIHILO — Methodology

How claims are made in this project, why, and which held-out data has already been spent. Read this before running a new
experiment or quoting a result.

## 1. Why so strict

Two lessons, learned the hard way and repeated many times:

1. **Small pilots mislead.** Positive 3–20-seed pilots for the learned operator arm and the delayed-credit bandit both failed
   their preregistered replications (−0.06 and −0.08). Dev effects routinely shrink on fresh data (generator 1.30 → 1.10;
   certifier on TreeHacks +0.082 → fresh events +0.052; adjacent-possible ideas 4.0 → 2.7).
2. **The engine games every measure it is given.** At least eight self-defined measures were exploited (self-pairing,
   reading serialized text, re-encodings, world spawning, observer-space noise, numeric text, rounding noise, bin count).
   The idea benchmarks showed the same pattern in data: "atypical" ideas were really ideas with more tags.

So: development data can only suggest; only a sealed, preregistered, one-shot test can confirm.

## 2. The protocol

1. **Develop on dev data only.** Look as often as needed; every look is recorded in the preregistration.
2. **Write the preregistration** (`PREREG_*.md` or `results/<run>/protocol.json`): data, split, arms, measures, primary and
   secondary hypotheses with exact decision rules, and the interpretation of each outcome, *before* the sealed run.
3. **Freeze hashes** of the scripts, the engine files and the data. The runner refuses to run if any hash changed.
4. **Run once.** Runners refuse to run twice (they check for an existing result file).
5. **Report everything**, including failures, in the preregistration file and `EXPERIMENTS.md`, with the verdict
   exactly as the rule says (no "almost confirmed").

## 3. Measures and adversaries

* **Every new measure gets an adversary** that a cheating solution would fail: partitions for novelty, the resolution
  adversary for real-data dimensions, stratification for idea features.
* **Every adversary gets a legitimacy test**: a known-good invention must still pass. (Missing this made halving impossible
  in the lower-substrate v1 test.)
* **Outcomes never steer search.** In real-data runs the outcome (e.g. season) is used only for reporting; a shuffle test in
  `tests/test_realdata.py` proves it.
* **Effort is the incumbent in idea tests.** Description length predicts hackathon prizes (AUC ≈ 0.63–0.64). Idea measures
  are judged within event, stratified by effort, tag count, capability count, domain count, and (for loops) whether the
  project closes any sense→act loop.
* **Statistics**: within-event AUC with bootstrap over events; Mantel–Haenszel risk ratios stratified as above with
  bootstrap over events; hierarchical bootstrap over projects and LLM generations when LLM randomness matters; paired
  bootstraps for differences between arms; ≥ 50 seeds or sealed panels for engine claims; seeds are fixed and reported.

## 4. LLM experiments

* The LLM proposes; it never judges or scores. Scorers are frozen before any idea is generated.
* Arms receive byte-identical briefs except the certifier section and output paths; agents are fresh, have no web access,
  and are forbidden to read data, results, scorers or preregistrations.
* **Contamination**: events before the model's training cutoff (June 2026) may be memorised; both LLM arms share that
  contamination, so arm *differences* are partly protected, absolute scores are not. Clean tests use events after the cutoff.
* The analyst (Claude in Claude Code) never views rows of a sealed event before scoring; user-exported data are checked by
  counts only.

## 5. Ledger of held-out data (spent = may not be used again for confirmation)

| Held-out set | Used by | Status |
|---|---|---|
| Fresh deep panel (`examples/confirm_panel.py`) | portfolio vs blind, 50 seeds | spent |
| Sealed panel `examples/sealed_panel_dc.py` (sha f00c9ca2…) | delayed credit | spent |
| PowerCons (UCR) | substrate confirmation; lower substrate v1, v2 (new arms) | spent for positional-primitive claims |
| Devpost 262k, salt `exnihilo-judge-v1`, 1,500 sealed events | judge (H1–H3), generator (G1–G3) | spent |
| devpost-hacks `treehacks-2026` | LLM + certifier (T1–T3), replication R1 | spent |
| Cal Hacks 13.0 + HackGT 13 (user export) | fresh-event test F1–F4 | spent |
| Devpost 262k, salt `exnihilo-imagine-v1`, sealed cutoffs 2019–2022 | imagination I1–I3 | spent |
| Devpost 262k, cutoff 2024-01-01 window to 2025-01 | situation-level loops (PREREG_SITUATIONS.md) | see that file |

New confirmations need new data: new events exported after their date (`examples/data/devpost_export.js`), new datasets,
or newly generated sealed panels written before any development touches them.

## 6. Compute

The engine is deterministic given seeds, so local runs reproduce cluster runs. The local machine (20 cores) ran every
confirmation so far. CSC Roihu scripts (`slurm/`, `ROIHU.md`) exist for larger seed counts; the user's allocation belongs to
another project and must not be used without that project manager's approval.

## 7. External validation (added 2026-12-01)

* **Timestamped preregistration**: from now on, register the frozen protocol hash of every confirmatory experiment on OSF
  (https://osf.io, free) before running it, not only in private git history.
* **Blind evaluation**: `REPLICATION.md` + `examples/external_eval.py`. A peer writes private tasks, records their sha256
  publicly, runs the frozen engine once and reports aggregates. Development agents never see the tasks.
* **Replication**: give an evaluator the code, seeds and `docs/REPRODUCE.md` and let them re-derive a reported number.
* **Archiving**: result packages (protocol, rows, analysis) on Zenodo (free, DOI) once results are meant to be cited.
* **Two AI assistants agreeing is not verification.** Astra and Claude can share reasoning errors; the authority is
  reproducible evidence on data neither has seen.
* **IP**: decide what is patented or kept proprietary *before* publishing implementation details. Reproducibility packages
  can be separated from proprietary components, at the cost of what reviewers can verify.
