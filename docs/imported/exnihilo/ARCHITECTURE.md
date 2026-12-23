# EX NIHILO — Architecture

This document explains how the engine works, from the program language up to the idea machine. It describes the code as it
is (runtime 0.5.x + Gen 24–30 additions), not the aspirations; aspirations are in [ROADMAP.md](ROADMAP.md) and
[`VISION_V5.md`](../VISION_V5.md). Evidence for every claim of "works" or "does not work" is in [RESULTS.md](RESULTS.md).

Everything in `exnihilo/` is pure Python 3.10+ standard library. No third-party packages, no network access, no LLM calls.
LLMs appear only *outside* the engine, as proposers in the idea-machine workflow (an LLM may propose; it never judges).

---

## 1. Layers at a glance

```
 ┌───────────────────────────────────────────────────────────────────────────────────────────┐
 │ Idea machine (examples/ + exnihilo/imagination.py, situations.py)                         │
 │   imagine (adjacent possible over typed capabilities) → LLM renders → certifier filters    │
 ├───────────────────────────────────────────────────────────────────────────────────────────┤
 │ Real-data adapters: domains.py (Gen 17 "unpriced dimensions"), realdata.py (CSV, adversaries)│
 ├───────────────────────────────────────────────────────────────────────────────────────────┤
 │ Organism (organism.py): cosmos + laboratory + arena + objectives + architecture redesign   │
 │   laboratory.py (worlds with side effects → codebooks), instruments.py (hidden physics),   │
 │   market_exchange.py (two-engine trade), arena.py (single-use challenges)                  │
 ├───────────────────────────────────────────────────────────────────────────────────────────┤
 │ Cosmos core (cosmos.py): program DSL, worlds, step(), modes, portfolio bandit, sleep        │
 │   compression, partitions (adjacent possible), adversaries, causal credit, persistence      │
 └───────────────────────────────────────────────────────────────────────────────────────────┘
```

Older V1–V4 modules (`engine.py`, `frontier.py`, `ecology.py`, `market.py`, `product.py`, `commerce.py`, `campaign.py`,
`meta_campaign.py`, `native.py`, `wasm.py`, `worlds.py`, `library.py`, `runtime.py`) are kept for history and their tests
still run. They are described in [`docs/history/README_V4.md`](history/README_V4.md) and the V2/V3 audits.

---

## 2. The program language (`cosmos.py`)

* A **program** is bounded JSON: `["op", arg1, arg2, ...]` with the leaf `["input"]` (called `IDENT`). There are **no
  literals**: every number a program uses must be built from structure (e.g. `length(...)`). This is deliberate (nothing
  is handed to the engine) and it matters (see the lower-substrate result).
* **Kinds**: `list`, `text`, `record`, `number`, `bool`, `*` (any). `infer(p, kind, lib)` type-checks; `execute(p, x, lib)`
  runs with a fuel budget (256 nodes) and depth limit, and `size()` rejects oversized trees (MAX_NODES, MAX_DEPTH, arity ≤ 3).
* **Base operators (`OPS`)**: reverse, unique, sort, histogram, adjacent, graph, columns, flatten, length, sum, delta, keys,
  values, rows, items, words, lines, chars, lower, render, abs, add, subtract, concat, intersect, pair, zip, equal.
* **Domain operators** (`d_*`) can be installed temporarily with `domains.installed({...})` — e.g. series max/min/mean
  (`realdata.SERIES_OPERATORS`), positional primitives (argmax, halves, rotate), or index/compare primitives.
* **Library entries** `p_<hash>` are named programs (promotions in older modes; *abstractions* from sleep in portfolio).

## 3. Worlds

A **world** is a source of inputs: a root (train/probe split of real or synthetic data, ≤ 64 examples each) or a derived
world whose inputs are the outputs of a recipe of programs applied to a root. Worlds can carry a **law** (a state-transition
program) — then a program `p` is evaluated as `law∘p`. In grounded/portfolio modes, world creation must be *earned*
(information-preserving outputs, capped at √trials) to stop "new world = free novelty" inflation.

## 4. One step of search (`step` / `_step`)

1. **Choose an arm** (portfolio mode): `blind`, `grounded`, `learned`, by a bandit on reward per work unit with a 20% floor.
2. **Choose a world** (weighted by reward rate / cost; blind and learned arms only use roots).
3. **Choose a move**: `fresh` (start from input), `wrap` (wrap a bank program in one operator), `reuse`, `compose`
   (1–3 wraps). `random6` wraps 1–6 times blindly. The **bank** is `IDENT` + library abstractions + recent programs.
   `wrap(r, p, kind, lib, bank)` picks an operator whose first slot accepts `p` and fills other slots from the bank.
   *Gen 30 option `self_relate`*: `p` may fill **any** slot, so a value can be related to a function of itself
   (`index_of(x, max(x))`); off by default so earlier frozen results replay unchanged.
4. **Execute** on the world's training inputs; compute a signature (digest of outputs).
5. **Reward**: novelty of behaviour. In grounded/portfolio modes novelty is **global per root** (a signature counts once
   per root, not once per world) and excludes identity/constant outputs and redundant programs.
6. Every 25 trials (portfolio): **sleep** (below). Sleep runs *outside* the work meter so it cannot bill an arm.
7. Bookkeeping: work units (deterministic interpreter proxy: nodes executed + bytes/256), arm/world statistics, causal
   credit, optional delayed credit and retirement.

Modes: `adaptive`, `economy`, `fixed`, `random`, `random6`, `grounded`, `portfolio`. **`portfolio` is the best-evidenced
mode** (beats blind search on deep tasks; see RESULTS.md). `random6` is the strong blind control (chains of 1–6 operators).

## 5. Sleep compression and the adjacent possible (Gen 27)

Every 25 trials, `sleep(s, n)`:
1. Takes the shortest program for each distinct behaviour seen so far.
2. Extracts candidate sub-programs (Stitch/babble-style compression: recurring subtrees).
3. Scores each candidate by the **adjacent possible**: how many *new input partitions* it opens one operator away, measured on
   the engine's self-made condition sets (`conditions()`: ≤ 32 per root, grow-only, persisted).
4. Adds the best, non-redundant candidates to the library as **abstractions** (they then enter the bank).

**Partitions** (`partition(outputs)`): which inputs a behaviour tells apart, as a canonical labelling. It is invariant to
any re-encoding of outputs, so serialization tricks (`render`, `lower(render(.))`) earn nothing. This is the engine's native
measure of "a new distinction".

Memo caches (partition_of, outputs_of) live outside the state; `tests/test_search.py` proves identical decisions with and
without them (results-over-speed rule).

## 6. Adversaries (why the engine is honest)

The engine gamed every self-defined measure introduced so far (≥ 8 times). Each exploit became a permanent adversary:

| Exploit | Adversary |
|---|---|
| `pair(q, q)`, `zip(q, q)`, `concat(q, q)` serialize as "new" behaviour | `redundant()`: `[op, q, q]` rejected (Gen 30: allowed directly under `length`, where it is a constant, when `self_relate` is on) |
| reading `render` text (length of JSON) | `redundant()`: any operator above `render` rejected |
| re-encodings split everything | partitions instead of raw outputs |
| novelty per world inflated by spawning worlds | global per-root signatures; world creation must be earned |
| noise in observer space faked error correction | noise moved to the raw trace + `trace_robust` |
| `1.0 != 1` as JSON text | `canon()` numeric canonicalization |
| real-data dimensions that read rounding noise | resolution adversary `nudge` (±1 unit; stability ≥ 0.9) |
| categorical measures winning by having more bins | ≤ k bins for every measure |
| idea features that are really tag counts | stratify by tag/capability/domain counts (Devpost tests) |

Rule learned in Gen 30: **every adversary also needs a test that a legitimate invention still passes it** (the self-pairing
rule had silently made constants, and therefore halving, impossible).

## 7. Laboratory, instruments, organism

* `laboratory.py`: worlds with controllable side effects (schedules, permutations, tables); the engine invents *codebooks*
  (actions → observable traces); optional `transform` laws; `TRACE_NOISE`, `trace_robust`, `decode_radius`.
* `instruments.py` (Gen 24/25): hidden-physics families (gain/memory/delay); a label-free orthogonal factor basis found by
  exact search; calibration used only at evaluation ("calibration is validation").
* `organism.py`: integrates cosmos + laboratory + objectives + architecture redesign; features `physics_import`
  (cosmos discoveries become lab laws) and `world_retirement`.
* `market_exchange.py` (Gen 26): two engines trade capabilities valued by the importer's new distinctions.
* `arena.py`, `arena_worker.py`, `capability_io.py`, `connectors.py`, `affordances.py`: single-use challenges, packaging,
  transfer, availability studies.

## 8. Real-data adapters

* `domains.py` — Gen 17 on real data: `explore()` runs the engine on training situations; `programs()` yields distinct
  redundancy-filtered end-to-end programs; `lumped_pairs()` finds pairs of situations that every incumbent metric lumps
  together; `discover()` returns compact measurements that split them.
* `realdata.py` — CSV adapter: `load_series`/`load_text`, quantile `Binner` (edges from training only, ≤ k bins for
  every measure), two-half replication, the resolution adversary `nudge`, and `alignment()` with an outcome that is
  **reporting-only** (a shuffle test proves the outcome never steers search or ranking). CLI:
  `python -m exnihilo.realdata series data.csv --entity ... --value ... --order ...`.

## 9. Idea machine

### 9.1 Certifier (`examples/idea_certify.py`)
Measures, never ranks. For a target event (`EVENTS`: cutoff = event start), using only data before the cutoff:
* **menu**: adjacent technology pairs (rising + under-combined, ≤ 3 per technology), conventional pairs to avoid (most used
  by earlier winners), under-priced technologies (high shrunken winner rate, few users; mostly sponsor tools).
* **check ideas.json**: nearest earlier projects (TF-IDF over ~245k projects), novelty, conventional/adjacent pairs used,
  under-priced tags, atypicality, unknown tags.

### 9.2 Imagination engine (`exnihilo/imagination.py`, Gen 29)
* **Typed capabilities**: ~200 technologies in 20 functional roles (perceive vision, speech-to-text, text-to-speech,
  reason (LLM), learn model, understand text, retrieve memory, act (agent), sense physical, actuate physical, locate,
  external data, ledger/trust, move money, immersive 3D, reach people, realtime stream, visualize data, voice assistant,
  mobile device). Plumbing (languages, frameworks, databases) is not a capability.
* **Domains**: 16 problem domains from a project's own words (health, mental health, education, environment, finance,
  accessibility, food, mobility, safety, community, work, play, fitness, agriculture, security, travel).
* **Skeleton** = (domain, capability A, capability B) with different roles. `History(rows, cutoff)` counts only projects
  that ended before the cutoff.
* **Generators**: `exaptation` (pair proven elsewhere, never in this domain), `adjacent` (each established in the domain,
  never combined anywhere), `portfolio` (half each), controls `frequency` and `obvious`. Diversity cap 3 per technology.

### 9.3 Situation-level ideas (`exnihilo/situations.py`, Gen 30)
An idea must close a loop: a **sense** capability perceives a situation and an **act** capability changes it.
`role_new` loops connect a sense *role* to an act *role* that no project in that domain ever connected (novelty of the
*kind* of loop, not of brands). `loop_adjacent` and control `loop_frequency` as above.

### 9.4 Workflow
`examples/imagine.py --date D --event E` → skeletons → LLM renders concrete projects → `idea_certify.py check` → human picks
and builds. See [IDEA_MACHINE.md](IDEA_MACHINE.md).

## 10. Persistence and determinism
* Campaign state is SQLite (`--db`), single writer, resumable; seeds make runs deterministic (local runs equal Roihu runs).
* Preregistered experiments freeze sha256 hashes of scripts, data and engine files in `protocol.json` / `PREREG_*.md`
  and refuse to run if anything changed or if they already ran once.

## 11. Lifelong memory (`memory.py`, 2026-12-01, opt-in)

Memory is a set of reusable abstractions open to revision, competition and replacement, never a set of truths.
Accumulated abstractions create path dependence; the design lets experiments measure when that helps or harms.

* **Store**: one JSON file of entries, content-addressed like sleep (`p_` + digest of kind and program). Entries are
  self-contained base-operator programs (sleep stores expansions), so importing or removing one never breaks another.
  Each entry keeps provenance (generation, run, domain), birth and use domains, value statistics, re-derivation record,
  status, and `variant_of`.
* **Episode** (`episode()`): select → `warm_start` (entries enter `s['lib']` flagged `memory`) → run → isolated control
  run (research regime) → counterfactual replays → `consolidate` → `judge`. All work, including control and replays, is
  recorded as the cost of acquiring experience, in work units and wall-clock seconds.
* **Value dimensions**: exploratory (new partitions opened by programs applying the entry), enabling (leave-one-out
  replays from the warm-started state, same seeds: distinctions with minus without), instrumental (the same on
  distinctions per work unit), transfer (openings in non-birth domains), coalition (pair removed jointly; synergy =
  joint − single a − single b; a co-use-targeted pair and a random pair per episode at equal compute).
* **Native measure**: new non-trivial partitions of each root's *base conditions* (training inputs closed under base
  kind-preserving operators only: identical for memory and control runs, never probes or tasks).
* **Search priority vs retention**: nothing is deleted. Entries idle on every dimension for `dormant_after` imports become
  dormant (not imported) unless they have positive enabling, instrumental or coalition value. Dormant entries are revived
  through `revival_quota` in domains where they were never tried.
* **Selection** (`select`): selector `counterfactual` (default: valued entries, then complementary pairs entering together,
  then an untested quota, then a revival slot) or `random` / `popularity` / `adjacent` / `recency` / `compression` for
  competing-selector experiments. Caps: per operator family, per base operator share, store family cap, max active.
* **Isolation** (cosmos hooks, no-ops without memory): the blind and learned arms use `memory_free(s, lib)`, which drops
  imported entries and abstractions flagged `memory_tainted` (sleep abstractions that apply a remembered pattern, or that
  would not have reached the compression threshold from memory-free programs alone). The learned arm's operator model is
  fitted only on programs that apply no remembered pattern. The research control lineage is a separate fresh state that
  never imports (`run_fresh`); a test proves it is identical to a plain run.
* **Regimes**: `research` (isolated control lineage drives import-budget demotion and re-derivation) and `discovery` (no
  control run; the bandit allocates between memory-using and memory-free arms, its random floor being the explicit
  exploration budget; demotion from in-run evidence, which is a production signal, not experimental evidence).
* **Re-derivation**: an entry whose behaviour the control lineage rediscovers from scratch is re-earned. If it is never
  rediscovered after `question_after` attempts it is *questioned* and must show positive value to be imported. A smaller
  rediscovered form is added as a candidate variant.
* **Ablation policies**: `UNSAFE` (popularity ranking, no dormancy/caps/control/credit, blind arm sees memory) and `RAW`
  (recency, no consolidation machinery). `warm_start(..., sham_seed=)` gives sham memory (random programs of equal count,
  size and kind).
* CLI: `python -m exnihilo.memory STORE.json status|entries|episodes|coalitions`.

## 12. What the engine does *not* yet do
* It carries knowledge across runs only through the opt-in memory (§11), and **whether that helps on unseen tasks after
  its cost is not yet established** (dev pilot only; see RESULTS.md). Search strategies, condition sets and learned
  representations are not part of the memory yet.
* It has no learned model that measurably helps (the learned operator arm failed its preregistered test).
* Its idea vocabulary is hand-typed (20 roles) — representation limits imagination.
