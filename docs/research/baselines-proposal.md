# Baselines for REI: design proposal (DRAFT, 2026-12-20)

**Status: design only; nothing implemented or run.** Requested by the coordinating session after the skeptical-review
pass (`docs/paper/REVIEW-NOTES.md`, section 2), which found that REI has never been compared with a baseline from
outside its own ablations. The main session implements and runs these later; each run needs its own frozen plan
(`AGENTS.md`, "Doing an experiment"), and any cloud compute needs the owner's approval.

Every baseline below is judged by the same primary outcome: **hidden-valid solves**, on identical tasks, at matched
computation.

## 0. What exists today, and why it is not enough

| existing comparison | what it is | why it is not a baseline |
|---|---|---|
| AB-2 `ref:none`, `full:none` | REI's own search without a library | internal ablation; same code, same authors |
| DEV-3 `rei:none` | REI without a library but with semantic memory | internal ablation |
| AB-2 one-step library | a library learned once | REI's own consolidation rule, run once |
| imported EXT-2 | canonical REI against qwen3:4b on 120 language-model-authored tasks: 31.7 % vs 44.2 % (plain search 11.7 %) | compute unmatched by design; older REI; not re-run here (`docs/results-ledger.md`, imported row EXT-2) |

## (a) Plain enumeration at matched work

**Question.** How much of REI's solve rate comes from its learning, memory and REI-best machinery rather than from
enumeration at the same work?

**Design.**
- Same native backend and accounting version as the REI arm it is compared with (v7 once validated), same work
  allowance per task in reference seconds, same tasks and session protocol.
- Two variants, both pre-registered:
  - **P0, forward enumeration only.** The native forward enumerator over REI's operator language, with no library
    macros, no backward witnesses, no deduction, no memory and no REI-best. This needs a small runner mode: the
    existing flags do not switch off backward witnesses inside the bidir stage. **Implementation needed.**
  - **P1, REI's search without learning.** `Rei(memory=False, library=False, components=('deduce', 'bidir'))`
    (flags exist in `rei/solver.py`), learning and consolidation off. This isolates what learning adds on top of REI's
    hand-written search.
- Under work budgets the comparison is exact (Gate 0 showed determinism under v6 for all five contextual-memory arms;
  a P0/P1 arm must pass the same gate).
- **Matched work, not matched candidates:** enumeration spends its whole allowance on candidates, while REI spends part
  of it on deduction and recall. Reporting both solve rate and work per solve shows whether REI's machinery is
  worth its share of the allowance.

**What would embarrass REI.** P0 or P1 solving as many hidden-valid tasks as the full REI arm at the same work,
especially at levels 2-3; or P0 beating REI at low allowances (REI's fixed stage overheads could dominate there).
The imported record already holds a warning: plain enumeration won at equal wall clock in one earlier engine
comparison (E1's BC1 note).

**What would support REI.** Full REI above P1 (learning helps beyond the hand-written search) and above P0 (the search
machinery helps beyond enumeration), by a margin larger than the family-level spread, and growing with level.

**Cost.** Cheap: one extra arm in the next confirmatory run (CTX-2, C2-SEALED or SCALE-1), plus P0's runner mode.

## (b) A published library learner on the same families

**Question.** Is REI's consolidation (subtrees scored by count × (size − 1), K named entries per round;
`rei/solver.py`) any better or worse than a published library learner given the same solved programs?

**Option B1: Stitch as the consolidation step (recommended first).**
- Stitch (Bowers et al., POPL 2023; `docs/paper/refs.bib`) is MIT-licensed (`mlb2251/stitch`, checked 2026-12-20 via
  the GitHub API) and has a Python package, `stitch_core` (0.1.29 on PyPI, checked 2026-12-20).
- **The engine already contains an adapter:** `engine/exnihilo/construction.py` defines `fit_stitch(corpus)`, which
  calls `stitch_core.compress` (optional dependency) and returns abstractions as REI JSON bodies, with calls to earlier
  abstractions expanded. The engine is pinned, so a REI-side wrapper would call it, not edit it.
- **Design:** identical REI arms except the consolidation rule: REI's rule against Stitch's multi-argument
  abstractions, over the same corpus of REI's own solutions, with the same number of new entries per round and the same
  named-operator installation. Everything else (search, memory, budgets) is held fixed.
- **Things to settle before freezing:** Stitch abstractions can have several holes, while REI's named entries take one
  argument; either install multi-hole entries (a language change: it widens search, as with any new operator), or
  restrict Stitch to arity 1 (`max_arity=1`) and say so. `stitch_core` must also be added as a dependency with a
  pinned version, and the native backend must handle the resulting entries with exact parity (Gate 0 again).

**Option B2: DreamCoder-style wake-sleep (larger).**
- DreamCoder (Ellis et al., PLDI 2021) is MIT-licensed (`ellisk42/ec`, checked 2026-12-20); its code base is OCaml plus
  Python with a neural recognition model, last updated 2023.
- Running it on REI's families means porting REI's operator language into DreamCoder's typed lambda calculus, and
  training its recognition model: weeks of work and substantial compute. Its list domain is related but not identical.
- Recommended only as a later, separate comparison, or as a reference point on a shared external benchmark (c)
  instead of on REI's families.

**Not proposed:** LILO (language-model-guided; its repository `gabegrand/lilo` shows no license in the GitHub API,
checked 2026-12-20) and babble (no public repository found at the guessed path). Both would need checking before any use.

**What would embarrass REI.** Stitch consolidation solving more level 2-3 tasks than REI's rule on the same corpus
at the same work, in most families: REI's library learning would then be a weaker version of known methods.

**What would support REI.** REI's rule matching or beating Stitch at levels 2-3 with a smaller or cheaper library,
or Stitch's richer abstractions widening search enough to lose on controls and new contexts.

## (c) External benchmarks

Detailed in `docs/research/external-benchmark-proposal.md`; summarized here:
- **List functions** (Rule et al.; BIG-bench `list_functions`, Apache-2.0): direct format fit, existing EXT-1 draft
  protocol (8 visible, 24 hidden examples, 50/200 development/evaluation split fixed in advance). Sub-task `c001` and
  the README's worked examples are excluded from evaluation because the implementer has read them.
- **PSB2** (MIT; 25 problems): the integer and list problems first.
- **ARC-AGI / ARC-AGI-2** (Apache-2.0): only after a grid extension.
- **Language models** on identical items, as compute curves next to REI's (`docs/research/scaling-curve-prereg.md`,
  section 9).

**What would embarrass REI.** Small local language models, or plain enumeration (a), solving clearly more list
functions than REI at comparable compute, as EXT-2 already suggested for an older REI and unmatched compute.

**What would support REI.** REI matching or beating a language model of comparable cost on the evaluation split,
without task descriptions, with lower compute or memory, and with better results after learning on the development
split than before (acquired capability, not only search).

## Order and integration

1. **(a) P1** as an extra arm in the next confirmatory experiment: no new code beyond the runner.
2. **(a) P0** once its runner mode exists and passes Gate 0.
3. **(b) B1 Stitch consolidation** as a development screen on development families, then a pre-registered comparison
   on fresh sealed families (not the CTX-2 or C2-SEALED pools, which are allocated).
4. **(c) list functions** under the external-benchmark proposal, with (a) and, if B1 is adopted, B1 as additional
   systems.

## Reporting rule

Each baseline result goes into the ledger and the experiments index whatever it shows, with the same prominence as
REI's own results. A baseline that beats REI is a finding about REI, not a reason to change the baseline.
