# Finding CA2 — a learner that improves from its own experience (confirmed, 2026-12-01)

**One sentence.** EX NIHILO's learner compresses its own solutions to easy problems into reusable executable
abstractions, and with them solves **15 percentage points more** of harder, independently written problems that share
hidden structure (preregistered, sealed, one-shot test: +9 of 60 tasks, 95 % interval [+4, +15], 9 wins / 0 losses).

## What was tested
* **Learner:** typed bottom-up program enumeration with observational equivalence (`exnihilo/search.py`), plus a library
  learned by compressing the learner's own solutions to 40 easy training problems (recurring subprograms, Stitch-like).
  No neural network, no LLM, standard-library Python.
* **Control:** the same enumerator without the library, same 10 s per problem, same machine, jobs shuffled in one pool.
* **Problems:** written by an independent author (OpenAI Codex) in an isolated folder that contained only the task
  specification and the language definition: 8 hidden concepts, 40 training programs, 150 evaluation programs in five
  categories. The family was sealed (sha256 committed before evaluation; never viewed by the developers).
* **Preregistration:** `PREREG_CA2.md`, frozen before the family existed; runner frozen before the family existed and
  enforces the committed hash and a single run.

## Result (`results/ca2-confirm-2026-12-01/result.json`)
| category (30 tasks each) | no library | learned library | protected portfolio |
|---|---|---|---|
| shared concepts | 10 | **16** | 15 |
| novel compositions | 4 | **7** | 5 |
| partial overlap | 0 | 0 | 0 |
| misleading similarity | 3 | 0 | 2 |
| unrelated | 2 | 2 | 2 |
Primary endpoint (shared + novel, 60): **+9 tasks = +15 pp, [+4, +15], 9 / 0** — success criterion (≥ +5 pp, interval
above zero) met. Library acquisition: 42 s (0.28 s per evaluation task amortised).
Development evidence before the confirmation: +11.2 per 40 related tasks across 6 independent generated families
(all positive; `results/ca2-2026-12-01/pooled.txt`), on a laptop and on GitHub-hosted runners.

## Honest limits
* The mechanism (library learning by compression) is established research (DreamCoder, Stitch); this is a reproduced
  principle working in this system, not a new algorithm.
* One independent family; its tasks share 8 concepts, so the task-level interval overstates precision.
* Knowledge can mislead: on problems that only *look* similar, the unprotected learner dropped from 3 to 0; protected
  access (plain search first) limits this.
* Problems needing a new sub-computation beside a known concept (partial overlap) were out of reach for every arm.

## Why it matters for EX NIHILO
Earlier the same project measured that accumulated knowledge made search *worse* (every H28 seed lost to the empty
library on BIG-bench list functions; HD1 archives slowed later discovery). Diagnosing that (a library costs a whole
search level) and controlling it led to this positive, independently confirmed result: the foundation for autonomous
education (M4) and for the invention–cognition loop (M6).

## Reproduce
* Development evidence (public, any machine with Python 3.12):
  `python examples/ca2_diag.py run OUT.json --seed 2 --seconds 10 --workers 6 --tasks 40` (one seed; repeat for 1–6),
  then `python examples/ca2_pool.py OUT1.json OUT2.json ...`.
* Sealed confirmation: the family file is private by design; a reviewer can receive it, verify its sha256
  (`cba2464cdcecccf72bc1baaf53a4af473574ff8c339e7f700acf636a2f32905e`, committed in `research/sealed_hashes.json`)
  and run `python examples/ca2_confirm.py research/sealed/ca2-sealed-v1.json OUT.json --workers 12 --seconds 10`.
  Exact counts depend on machine speed (wall-clock budgets); the paired comparison is the claim.
