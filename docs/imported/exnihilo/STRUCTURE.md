# Repository structure (updated 2026-12-02; Astra's layering, applied incrementally)

Principle: **extract interfaces when a real bottleneck appears; never rewrite for tidiness.** Historical modules stay
untouched because saved results and sealed confirmations depend on them byte for byte (state hash `b81daa0b…`).
Moved modules keep an alias at the old path (`examples/libenum.py`, `examples/substrates.py`), so every script and
result reproduces unchanged.

## Layers of the core package `exnihilo/`
| Layer | Responsibility | Current modules | Historical (kept for reproducibility) |
|---|---|---|---|
| Kernel | types, execution, fuel/resource limits, adversaries | `cosmos.py` (kernel part: OPS, `execute`, `infer`, `redundant`, `HIGHER`), `dsl.py`, `substrates.py` | — |
| Search | candidate generation and enumeration | `search.py` (typed bottom-up OE enumerator, per-operator and per-entry costs, `prune='novelty'|'semantic'`) | search inside `engine.py`, `frontier.py` |
| Knowledge | libraries, grammar prices, laws | `knowledge.py` (compress, fit_grammar, discover_laws), `memory.py` (lifelong store, regimes), `library.py` | — |
| Cognition | learning, reasoning, experiments, metacognition | **`genesis.py`** (persistent organism: learn / reason / hypotheses / experiment / save / load) | — |
| Discovery (Cosmos) | purpose-free exploration, worlds, instruments | `cosmos.py` (portfolio, sleep, worlds), `laboratory.py`, `organism.py`, `instruments.py`, `affordances.py`, `ecology.py` | `engine.py` (V1), `frontier.py` (V3), `runtime.py`, `campaign.py`, `meta_campaign.py` |
| Validation | independent evaluation, accounting | `evaluation.py`, `arena.py`, `arena_worker.py`, `profiler.py` | — |
| Applications | real data, ideas, contracts, products | `realdata.py`, `domains.py`, `imagination.py`, `situations.py`, `capability_io.py`, `connectors.py`, `commerce.py`, `product.py`, `native.py`, `wasm.py`, `market.py`, `market_exchange.py`, `worlds.py` | — |

`cosmos.py` (72 KB) mixes kernel and discovery. It is the reference implementation of every sealed Cosmos result, so it
is not split now; new kernel-level code goes in small modules (`search.py`, `knowledge.py`) and `cosmos.py` changes only
opt-in and hash-preserving.

## Outside the package
| Path | What |
|---|---|
| `examples/` | experiment scripts, one per hypothesis (index: `examples/README.md`); stdlib only |
| `tests/` | unit and legitimacy tests (`python -m unittest discover -s tests`) |
| `research/` | the research conversation and its machinery: mailbox (`*_outbox.md`), `orchestrator.py` (Codex), **`hypotheses.json` = evidence registry** (`status.py` renders `docs/STATUS.md`), specs, seeds, sealed hashes |
| `docs/` | `RESEARCH_PROGRAM.md` (pillars), `STATUS.md` (generated), `RESULTS.md` (all evidence and corrections), track specs (`GENESIS.md`, `COSMOS.md`, `EX_NIHILO_LOOP.md`), `METHODOLOGY.md`, `PRIOR_ART.md`, `FUNDING.md`, `CONTRIBUTIONS.md`, this file |
| `PREREG_*.md` | frozen preregistrations (never edited after the test exists, except recorded pre-execution limitations) |
| `results/` | raw outputs of every run, including failures |
| `.github/workflows/experiments.yml` | manual cloud replications (generated-task experiments only) |
| `data/external/` | git-ignored external datasets (canary-marked; never uploaded) |

## Next extractions (only when needed)
1. A `Cosmos` facade (`explore / archive / propose_experiment`) mirroring `Genesis`, so EX-0 exchanges go through two
   stable interfaces.
2. Move the Boolean universe of HD1 (`examples/hidden_deps.py`) into the discovery layer once a second experiment needs it.
3. Generate the status tables inside `RESEARCH_PROGRAM.md`, `EX_NIHILO_LOOP.md` and `COSMOS.md` from the registry.

## Research initiatives and products (2026-12-02)
The research division (EX NIHILO) is organized into the initiatives listed in `docs/MOONSHOTS.md`: OUROBOROS,
PULSAR, VOID (formerly ABYSS), EVENT HORIZON, SPECTRUM, QUASAR and MULTIVERSE. Their scripts still live in
`examples/`, named by experiment id:

| initiative | scripts |
|---|---|
| OUROBOROS | `examples/ob1_*.py` |
| VOID | `examples/ab1_headroom.py` |
| EVENT HORIZON | `examples/eh1_headroom.py` |
| RS1/RS2 | `examples/rs*.py` |
| MS1 | `examples/ms1_*.py` |

The products (Horizon, Cosmos, Genesis, Observatory, Studio) import the same core; they never fork it.

The planned monorepo layout (`core/`, `research/ex-nihilo/<initiative>/`, `business/`, `infrastructure/`) and the
incremental, hash-preserving migration are in `docs/RESTRUCTURE_PLAN.md`. Nothing has moved yet.
