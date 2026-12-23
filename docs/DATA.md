# Data, models and held-out material kept outside this repository

The complete machine-readable manifest is `data/MANIFEST.json` (built by `tools/data_manifest.py`): every external
dataset, held-out set and model with path, SHA-256 (tree hash for folders), size, author/provenance, license and role.
The tables below are the human-readable summary.

Nothing in this file is copied into git. Held-out and custodian items are referenced by path and SHA-256 only, so a
later run can prove it used the same bytes without anyone reading them here. Hashes were computed on 2026-12-16.

## Held-out and custodian sets (never copy, never open for development)

| set | path | SHA-256 | bytes | status |
|---|---|---|---|---|
| BABEL held-out v1 (80 requests written by Gemini from `lineages/rei2/research/rei2/babel/HELDOUT-BRIEF.md`) | `D:/automata-eval/custodian/babel-heldout-v1.jsonl` | `d9f77586de4e0c730df77301ea5f6476e9bfaa2ba6c4d3b19887212527a39f35` | 16,941 | spent as a final test (BABEL-2 and BABEL-4 ran on it); the next claim needs v2 from another author |
| MASSIVE held-out maths questions | `D:/automata-eval/custodian/massive-heldout-maths-questions.jsonl` | `e5ce4cfca3fb76f136334c04254694229ea9db3839691be5076d185ba276056b` | 418 | REI II custodian material |
| EX NIHILO sealed families | the ex-nihilo checkout, `data/` and paths listed in `engine/research/sealed_hashes.json` | per entry in that file | (data/ is 1.2 GB) | CA2, PROP-1A-EXT and OURO-ACQ families; sealed ones are spent once run |
| GEN-1 items (REI II headline measure) | not yet written: the owner authors them outside any repository | n/a | n/a | owner action pending (`lineages/rei2/docs/rei-ii/GEN-1.md`) |

### Sealed task pools made since 2026-12-17 (added 2026-12-22, from the records only)

These are not in `data/MANIFEST.json`, which was last built on 2026-12-16. No sealed file was opened or hashed for this
table. The hashes are in the records named here. All were written by models of the implementer's vendor, so they are
"sealed, blind-authored", not independent.

| set | path | size | hashes | status on 2026-12-22 |
|---|---|---|---|---|
| AB-2 H1-H4 | `D:/automata-eval/ab1/sealed/` | 4 families | see `experiments/AB-2-search-reach/` | **spent** (AB-2, 2026-12-17) |
| AB-1 F1-F4 and G1-G4 | `D:/automata-eval/ab1/sealed/` | 4 families each | see `experiments/AB-1-recursive-abstraction/` | **spent** (G in AB-1, F in AB-2) |
| CTX-1b F0-F7 | `D:/automata-eval/ctx1b/` | 8 families, 16 sessions, 1,184 tasks | `experiments/CTX-1b-context/PLAN.md` | **spent** (CTX-1b, 2026-12-19); later diagnostics through the custodian |
| CTX-2 G0-G11 | `D:/automata-eval/ctx2/` | 12 families, 24 sessions, 1,770 tasks | `experiments/CTX-2/MATERIAL.md` | unused; reserved for CTX-2 Track R |
| CTX-2 H0-H5 | `D:/automata-eval/ctx2/io-h/` | 6 families, 12 sessions, 888 tasks | `experiments/CTX-2/MATERIAL.md` | unused; assigned to SEALED-1 by the owner on 2026-12-22 (was C2-SEALED) |
| V0-V7 | `D:/automata-eval/pool8/` | 8 families, 16 sessions, 1,182 tasks | `experiments/CTX-2/MATERIAL.md` | no use found in the records |

AB-1's F and G and AB-2's H are different sets from CTX-1b's F and CTX-2's G and H. Hashes of the learned model files in this
repository are in `data/MODELS.json`.

### Exposure of public list-functions tasks (added 2026-12-22)

Of the 250 public list-functions tasks (Rule et al.; 50 development, 200 untouched), two research subagents of the main session saw content of tasks **001** and **194**: examples and settings of 001, and the description, examples and a learned program of 194. The source was a public repository and paper (arXiv 2408.12212) read for its method. One of them also ran a script over the published learned programs of all 250 tasks that printed counts and sizes only. The paper's introduction shows a small list example that may match a further task. REI was not run or trained on any of them. **Treat 001 and 194 as exposed: exclude both from any claim on untouched tasks.** No content is in our records. The local copies were deleted the same day. Sessions building the position-question method may not open that repository.

## Model weights (referenced, never committed)

| model | path | SHA-256 |
|---|---|---|
| BABEL-2 fine-tuned verifier (PyTorch) | `D:/automata-eval/babel/ft-verifier/ft-verifier.pt` | `1007b350870da0d802dace6adbe2c010c9da32cef595d9fcdd8e809c4feb4315` |
| BABEL-2 verifier, ONNX fp32 | `D:/automata-eval/babel/ft-verifier/ft-verifier.onnx` | `9cb70883f19d4ee3fca5cce7187a181ced969bf94619931946d76fcf2d6c4713` |
| BABEL-2b verifier, fused unsigned INT8 (phone candidate) | `D:/automata-eval/babel/ft-verifier/ft-verifier-int8_fu8.onnx` | `66b41d31e2b6c7011c4bc8819af95accde8f0d696b54640aa2ee882eb7690030` |
| NEURO-1 MiniLM INT8 encoder | `D:/automata-eval/models/minilm-onnx-1110a24/` | see `lineages/rei2/research/rei2/neuro/DEVICE-TRIAL.md` |

## Raw evaluation outputs

- REI II: `D:/automata-eval/` (about 1.2 GB; aggregates, logs and opaque failure ids). The write-ups that cite them are
  under `lineages/rei2/research/rei2/*/README.md`.
- EX NIHILO: `results/` in the ex-nihilo checkout (644 MB, never rewritten). Only the result folders a runner here needs
  are imported under `engine/results/` (listed in `PROVENANCE.md`).

## What is in git

- REI's canonical lineage checkpoints `engine/lineage/rei/checkpoints/0000`-`0014` (JSON, 0.05-0.44 MB each). They hold
  programs, provenance and accounting, no weights. The lineage code refuses `judging` or `sealed` partitions, so no
  held-out material can enter them.
- Engine-mined development material: `engine/results/ob2-factorial-2026-12-02/laws.json` and
  `engine/results/law-mine2-2026-12-06/*.json` (laws the engine mined itself; development material, used for
  evaluation before, never sealed).
- REI II development data written by the implementer (synthetic people and requests), as in the source branch.
