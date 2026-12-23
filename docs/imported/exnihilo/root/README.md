# Gravital: EX NIHILO research engine

**Gravital** (Turku, Finland) is an independent research lab and startup initiative working on foundational
intelligence: systems that invent capabilities nobody asked for yet, and an organism that learns to use them. This
repository holds the shared engine, the research programme **EX NIHILO**, and the code that the products are built on.
It is pure Python (standard library only) and developed with Claude Code as engineering assistant, Astra (ChatGPT) as
research partner and Codex as independent reviewer.

> Status (2026-12-02): research prototype. Some mechanisms are confirmed by sealed, preregistered tests. Others failed
> theirs and are reported as failures. Nothing here claims general intelligence, business value or customers.

## How it fits together

```
                 ┌────────────────────────── shared core (exnihilo/) ──────────────────────────┐
                 │ kernel: typed JSON program language, execution, resource limits, adversaries│
                 │ search: typed bottom-up enumeration with observational equivalence           │
                 │ knowledge: libraries, grammars, laws, lifelong memory                        │
                 │ exchange (EX-0): validated capability contracts, re-execution, rollback      │
                 └──────────────┬──────────────────────────────────────────┬───────────────────┘
          research division (EX NIHILO)                          business division (products)
  ┌────────────────────┐   ┌────────────────────┐        ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌────────────┐
  │ COSMOS             │◄─►│ GENESIS            │        │ Horizon │ │ Cosmos  │ │ Genesis │ │ Observatory│
  │ purpose-free       │EX0│ persistent organism│        │ directed│ │ invent- │ │ develop-│ │ public     │
  │ invention, worlds  │   │ that learns, reasons│        │ discovery│ │ ion     │ │ mental  │ │ evidence   │
  └────────────────────┘   └────────────────────┘        └─────────┘ └─────────┘ └─────────┘ └────────────┘
     initiatives: OUROBOROS · PULSAR · VOID · EVENT HORIZON · SPECTRUM · QUASAR · MULTIVERSE
```

- **Cosmos** explores without a goal. It searches open-endedly over programs, worlds and instruments, keeps
  capabilities by what they make possible next (the *adjacent possible*), and every reward it uses has an adversary.
- **Genesis** is a persistent organism. It learns from examples, reasons through typed search, keeps an inspectable
  library of acquired programs, proposes discriminating experiments, and saves itself as a 7–29 KB JSON checkpoint.
- **EX-0** is the contract through which the two exchange executable inventions. The receiver re-executes every
  artifact, nothing validates itself, and admissions can be rolled back.
- **The EX NIHILO loop** is the long-term goal: Cosmos discovers mechanisms, Genesis adopts the ones that help, and
  the improved Genesis helps Cosmos discover the next one. It is **not demonstrated yet**.

## Research initiatives (details: [docs/MOONSHOTS.md](docs/MOONSHOTS.md))

| initiative | question | state (2026-12-02) |
|---|---|---|
| **OUROBOROS** | can the organism discover improvements to how it computes, and compound them? | OB1-0's live gain retracted (measurement artifact); first OB1 run uninterpretable (Codex review); corrected run in progress; introspection environment designed ([docs/OUROBOROS.md](docs/OUROBOROS.md), [docs/OUROBOROS_ENV.md](docs/OUROBOROS_ENV.md)) |
| **PULSAR** | how much faster can the existing machinery run (profiling, caching, specialization)? | started, own worktree |
| **VOID** (formerly ABYSS) | which hypothesis families need no evaluation at all? | oracle ceiling ~60× fewer candidates (AB1-0); certified type pruning removes ~0 |
| **EVENT HORIZON** | which representations make problems easier? | oracle coordinates 114/120 vs 80 for the same knowledge as macros (EH1-0); choosing the representation is unsolved ([docs/EVENT_HORIZON.md](docs/EVENT_HORIZON.md)) |
| **SPECTRUM** | multimodal generation through acquired executable generators | specification ([docs/SPECTRUM.md](docs/SPECTRUM.md)) |
| **QUASAR** | do other computational paradigms (tensor networks, probabilistic, reversible, quantum-inspired) yield useful mechanisms? | Q1 reproductions started, own worktree |
| **MULTIVERSE** | divergent lineages selected by developmental potential | idea |

Foundations (earlier tracks: lifelong memory, conditional knowledge access, metacognitive scheduling MS1, reachable
states RS1/RS2, instrument discovery ID1) are in [docs/RESULTS.md](docs/RESULTS.md). The live evidence registry is
[docs/STATUS.md](docs/STATUS.md), generated from `research/hypotheses.json`.

## Evidence at a glance

Only sealed, preregistered, one-shot tests count as confirmatory. Everything else is development evidence.

| claim | confirmatory status |
|---|---|
| E1: Accumulation (portfolio + compression + adjacent possible) reaches deep tasks blind search cannot | **confirmed** (+1.02 [0.74, 1.30] vs random, 50 seeds) |
| E2: New distinctions keep growing (Heaps' law) | **confirmed** (exponent ~0.45 vs 0.17 for blind search) |
| E5: Better representation drives real-data discovery (PowerCons) | **confirmed** (5/5 seeds) |
| CA2: A library learned from easy tasks raises related held-out solves | **confirmed** on an independently authored, sealed family |
| H28: Externally designed seeds speed up an enumerating learner | **failed** (more knowledge made search slower) |
| RS1: Affordance-cell exploration beats strong baselines | **failed** on independently authored worlds (ceiling in 2 families; BFS wins navigation) |
| Learned operator arm; delayed credit | **failed** (retracted) |

Recent development results include:

- **MS1-A.** Discovered search schedules beat the strongest human scheduler by +10 %, but only through a better fixed
  schedule, and they do not transfer between lineages.
- **RS2-B.** A learned predictor of what a capability enables survives a shuffled-label control. It has only been
  tested on worlds from our own generator.

## Repository layout (current; planned layout in [docs/RESTRUCTURE_PLAN.md](docs/RESTRUCTURE_PLAN.md))

```
exnihilo/        shared core: kernel, search, knowledge, Genesis, Cosmos, exchange (EX-0), validation, applications
examples/        one script per experiment (index: examples/README.md); frozen preregistered runners stay in place
tests/           unittest suite (`python -m unittest discover -s tests`)
research/        research conversation: *_outbox.md mailboxes, Codex orchestrator, evidence registry, specs, sealed hashes
docs/            documentation (table below)
architecture/    generated repository knowledge graph and overviews (tools/update_graph.py; CI checks freshness)
results/         raw outputs of every run, including failures (never rewritten)
PREREG_*.md      frozen preregistrations
site/, tools/site/   gravital.tech website (moving to its own repository)
film/            brand film sources (secrets git-ignored)
slurm/           CSC cluster scripts (optional)
project_export/, results/v*/   historical evidence, never rewritten
```

Product work happens on branches until it moves under `business/`:

- Gravital Studio desktop research preview: `claude/gravital-studio-*`
- Website commercial layer: `claude/gravital-commercial-*`, live at gravital.tech

## Quick start

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m unittest discover -s tests
.\.venv\Scripts\python.exe -m exnihilo.cosmos --db run.sqlite init --seed 42
.\.venv\Scripts\python.exe -m exnihilo.cosmos --db run.sqlite run --mode portfolio --steps 2000 --seconds 600
.\.venv\Scripts\python.exe -m exnihilo.cosmos --db run.sqlite status
```

Genesis from Python:

```python
from exnihilo.genesis import Genesis
g = Genesis()                                    # a new organism
task = {'id': 'demo', 'cases': [{'input': [1, 2, 3], 'output': 6}, {'input': [4, 5], 'output': 9}]}
print(g.reason(task, seconds=3))                 # -> ['sum', ['input']], an executable program
g.save('organism.json')                          # portable cognitive checkpoint; Genesis.load('organism.json')
```

## Documentation

| document | contents |
|---|---|
| [HANDOFF.md](HANDOFF.md) | start here after a break: current state, running work, next steps |
| [AGENTS.md](AGENTS.md) | entry point for any coding agent: navigation, rules, how to query the graph |
| `research/capabilities.json` | shared capability registry: every reusable mechanism with contract, evidence, status (`python tools/capabilities.py find <text>`) |
| [architecture/](architecture/) | generated knowledge graph (`graph.json`), architecture overview, research map; `python tools/update_graph.py impact <path>` |
| [docs/MOONSHOTS.md](docs/MOONSHOTS.md) | research initiatives, priorities and principles |
| [docs/RESULTS.md](docs/RESULTS.md) | every experiment: protocol, numbers, verdict, corrections |
| [docs/STATUS.md](docs/STATUS.md) | evidence registry (generated) |
| [docs/STRUCTURE.md](docs/STRUCTURE.md) | code layers of the core package |
| [docs/RESTRUCTURE_PLAN.md](docs/RESTRUCTURE_PLAN.md) | planned monorepo layout and migration steps |
| [docs/GENESIS.md](docs/GENESIS.md), [docs/COSMOS.md](docs/COSMOS.md), [docs/EX_NIHILO_LOOP.md](docs/EX_NIHILO_LOOP.md) | specifications of the organism, the invention engine and the exchange loop (EX-0) |
| [docs/OUROBOROS.md](docs/OUROBOROS.md), [docs/OUROBOROS_ENV.md](docs/OUROBOROS_ENV.md), [docs/EVENT_HORIZON.md](docs/EVENT_HORIZON.md), [docs/SPECTRUM.md](docs/SPECTRUM.md) | initiative designs |
| [docs/RESEARCH_PROGRAM.md](docs/RESEARCH_PROGRAM.md), [docs/ROADMAP.md](docs/ROADMAP.md) | research pillars and milestones |
| [docs/METHODOLOGY.md](docs/METHODOLOGY.md) | preregistration, adversaries, statistics, spent held-out data |
| [docs/PRIOR_ART.md](docs/PRIOR_ART.md) | prior art by bottleneck |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | how the original Cosmos engine works |
| [docs/REPRODUCE.md](docs/REPRODUCE.md), [REPLICATION.md](REPLICATION.md) | commands for every result; running the frozen engine on your own tasks |
| [docs/IDEA_MACHINE.md](docs/IDEA_MACHINE.md), [docs/DATA.md](docs/DATA.md) | the idea machine and its data |
| [docs/FUNDING.md](docs/FUNDING.md) | funding routes (unverified list) |
| `research/README.md`, `research/*_outbox.md` | the live research conversation between Claude, Astra and Codex |
| [EXPERIMENTS.md](EXPERIMENTS.md), `PREREG_*.md`, [AUDIT_CURRENT.md](AUDIT_CURRENT.md) | lab notebook, preregistrations, audit |
| [docs/history/](docs/history/), [VISION_V5.md](VISION_V5.md), [docs/IDEAS_HISTORY.md](docs/IDEAS_HISTORY.md) | earlier READMEs, vision, history of ideas |

## Principles

1. No measurement grades itself. An LLM may propose but never judges, and there is no external LLM inside the
   autonomous runtime.
2. Every new reward gets an adversary, and every adversary gets a legitimacy test.
3. Pilots are hypotheses. Claims need sealed, preregistered, one-shot tests, and negative results are registered as
   carefully as positive ones.
4. No invention, generalization or business-value claims from counts.
5. Established techniques are starting materials, not destinations. Reproduce before building, and adopting an
   existing method is not a contribution.

All rights reserved. Private research code.
