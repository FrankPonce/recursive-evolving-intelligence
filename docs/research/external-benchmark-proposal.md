# External benchmarks for REI and language models: proposal (DRAFT, 2026-12-20)

**Status: proposal only. Nothing downloaded into the repository, nothing run.** Requested by the coordinating session
on the advisor's behalf. Every source below was checked on 2026-12-20 against its arXiv record, Crossref or the
benchmark's own repository (license via the GitHub API); anything not checked is marked **unchecked**.

## 1. Why

- **Owner's priority:** solve rate first, and eventually a direct comparison of REI with language models on logic and
  reasoning.
- **Gap in the record:** no result in this repository uses an external benchmark. Every independent set was written
  by same-vendor model subagents (`docs/OVERVIEW.md`, limits).
- **Prior evidence:** the imported EXT-2 comparison scored canonical REI at 31.7 %, a 4B local model (qwen3:4b) at
  44.2 % and plain search at 11.7 % of 120 language-model-authored tasks. Parity was not supported, and compute was
  unmatched by design (`docs/results-ledger.md`, imported row EXT-2; `docs/audit/wallclock-exposure.md`).
- **Fit with SCALE-1:** the external track places REI's compute curve next to language models' compute curves on
  identical items (`docs/research/scaling-curve-prereg.md`, section 9).

## 2. Requirements for a benchmark here

1. **Identical items for both systems.** Each item is a set of input-output examples plus held-back test inputs; both
   REI and a language model see exactly the visible examples.
2. **Expressible in REI's input format today**, or with a declared, separately validated extension. REI solves list
   and number functions (`rei/solver.py`); grids, strings and natural language are not native inputs.
3. **Exact scoring.** An item counts only if every hidden output is reproduced exactly.
4. **A license that permits research use and redistribution of results.**
5. **A held-out portion that can be sealed from tuning** (Section 5).

## 3. Candidates

| benchmark | what | items | format fit for REI | license (checked) | source (checked) |
|---|---|---|---|---|---|
| **List functions** (Rule et al.), as BIG-bench `list_functions` | infer a function over lists of natural numbers from input-output pairs | 250 sub-tasks (`c001`...), 253 entries in the task folder | **direct**: lists of integers in, lists out | Apache-2.0 (google/BIG-bench) | Rule, *The child as hacker*, MIT PhD thesis, 2020, hdl 1721.1/129232 (checked 2026-12-06, `docs/imported/exnihilo/from-other-branches/PAPER1_DRAFT.md` §10); Srivastava et al., BIG-bench, arXiv 2206.04615, TMLR |
| **PSB2** (Helmuth and Kelly) | 25 general program-synthesis problems with training and test data | 25 problems | **partial**: integer and list problems fit; string problems need a string extension | MIT (Zenodo record 5084812, published 2021-04-10) | arXiv 2106.06086, "To be published in GECCO 2021" |
| **ARC-AGI** (Chollet) | abstraction and reasoning on small colored grids from few examples | per its repository | **no**: grids need a grid language (a declared extension) | Apache-2.0 (fchollet/ARC-AGI) | Chollet, *On the Measure of Intelligence*, arXiv 1911.01547 |
| **ARC-AGI-2** | harder successor to ARC-AGI | per its repository | **no** (as ARC-AGI) | Apache-2.0 (arcprize/ARC-AGI-2) | Chollet, Knoop, Kamradt, Landers, Pinkard, arXiv 2505.11831 |
| **FOLIO** | natural-language reasoning with first-order-logic annotations | per its paper | **no**: natural language; needs grounding REI lacks | CC-BY-SA-4.0 (Yale-LILY/FOLIO) | Han et al., arXiv 2209.00840 |
| **ProofWriter** | implications, proofs and abductive statements over natural-language rules | per its paper | **no** (natural language) | **unchecked** (no public GitHub repository found at allenai/proofwriter) | Tafjord, Dalvi Mishra, Clark, arXiv 2012.13048, Findings of ACL 2021 |

**Recommendation, in order:**
1. **List functions first.** Direct format fit, permissive license, an existing draft protocol (EXT-1, below), widely
   used with language models through BIG-bench, and closest to REI's development families.
2. **PSB2's integer and list problems second**, as a different author and style. Strings only with a declared
   extension validated on development material first.
3. **ARC-AGI / ARC-AGI-2 later**, as the standard abstraction benchmark for language models, only after a grid
   extension exists. Reported separately, never pooled with list tasks.
4. **Natural-language logic (FOLIO, ProofWriter) not for REI now.** A language model translating the items into REI's
   format would make the comparison a test of the translator. These can serve as a language-model-only reference
   point, or wait for REI's own grounding (REI II's BABEL line, `docs/STATE-OF-REI.md`).

## 4. Protocol (draft; based on EXT-1)

The source project drafted a preregistration for list functions (EXT-1;
`docs/imported/exnihilo/from-other-branches/PAPER1_DRAFT.md`, section 4.2). This proposal keeps its core:
- **Split before any use:** 50 development tasks and 200 evaluation tasks by a fixed seed; the development tasks split
  again into calibration (budgets, headroom; never selection) and configuration selection. The 200 evaluation tasks
  get **one run after the freeze**, and their outcomes are never fitness feedback.
- **Visible and hidden examples:** 8 visible examples; a task is solved when the returned answer reproduces all 24
  hidden examples (EXT-1's numbers; confirm against the task files at the freeze).
- **Descriptions removed:** each BIG-bench task file contains a natural-language description of the target function.
  The materializer strips it before any system, runner or log can see it.
- **Systems:** REI's frozen configuration at SCALE-1's allowances; plain enumeration at matched work; small local
  language models at several sizes; and, with the owner's approval of the spending, frontier API models. Each language
  model runs in two declared modes: direct output prediction, and program writing with a Python tool loop (EXT-1). Same
  attempt limits for everyone.
- **Compute on both axes:** REI in reference seconds and wall time; language models in output or thinking tokens,
  attempts, wall time and hardware. Lifecycle costs (REI's learning; a model's training) are reported separately and
  never folded into per-task cost.
- **Primary measure:** hidden-valid solve rate on the 200 evaluation tasks, with Wilson intervals; curves, not points.

## 5. Keeping public benchmarks sealed from tuning

Public items cannot be sealed in the sense of the sealed families: anyone, including the implementer and the language
models, may have seen them. What can be controlled:

1. **Custody.** The owner (or a script the owner runs) downloads the benchmark at a pinned commit, materializes the
   split outside the repository (under the custodian area used for held-out material, `docs/DATA.md`), and records
   SHA-256 hashes in the plan. The implementer reads only development tasks and aggregate results.
2. **No tuning on evaluation items.** Configuration choices use development tasks only; the evaluation split is run
   once after the freeze (`docs/methodology.md`, rules 1-5).
3. **Contamination disclosure.**
   - **Language models:** BIG-bench files carry a canary string asking that benchmark data never appear in training
     corpora (checked in `list_functions/c001/task.json` and the task README, 2026-12-20). A canary does not prove
     absence. The paper reports this risk, and, where possible, a contamination probe (for example asking the model to
     complete a task file) declared in advance.
   - **The implementer:** while checking the format on 2026-12-20, the implementer (Claude) read the `list_functions`
     README's worked examples and the description of sub-task `c001`. **Decision (2026-12-20): `c001` and every
     sub-task whose function appears among the README's worked examples are excluded from the evaluation split; they
     may be used only as development tasks.** This disclosure goes into the plan. The implementer may also have seen these public items in its
     own training; that cannot be ruled out and is stated.
4. **A fresh complement.** Alongside public items, a fresh sealed set in the same format, written by authors of a
   different vendor from every language model under test (and from the implementer), avoids training contamination.
   It carries its own author bias, reported as such. The 18 sealed families authored on 2026-12-20 (G0-G11, H0-H5;
   `experiments/CTX-2/MATERIAL.md`) do not qualify: their authors were Sonnet subagents, the implementer's vendor, and
   they are allocated to CTX-2 and C2-SEALED.

## 6. Risks and limits

- REI's operator set was developed on list tasks similar to these, so "external" means "independently authored", not
  "out of domain".
- Language models' scores depend heavily on prompting and decoding; all prompts, decoding settings and attempt limits
  are frozen in advance and published.
- Comparing compute across systems is approximate: reference seconds, tokens and GPU time are different units. The
  comparison is of curves and of the hardware each needs, not of a single exchange rate.
- Downloads of model weights, API spending and any cloud compute need the owner's explicit approval (`AGENTS.md`,
  rule 7).

## 7. Open questions for the owner and the advisor

1. Approve list functions as the first external benchmark?
2. Which language models: local sizes (for example 1B, 4B, 8B) and which API models, if any?
3. Who authors the fresh complement, and from which vendor?
4. Is PSB2's string half worth a string extension now, or later?
