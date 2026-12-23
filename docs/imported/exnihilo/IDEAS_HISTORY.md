# EX NIHILO — History of the ideas and the conversations behind them

A narrative of how the project's ideas evolved, which ones survived contact with evidence, and why decisions were made.
It complements the verbatim/reconstructed transcript of the original ChatGPT conversation
([`project_export/CHAT_HISTORY.md`](../project_export/CHAT_HISTORY.md)), the vision ([`VISION_V5.md`](../VISION_V5.md)),
the lab notebook ([`EXPERIMENTS.md`](../EXPERIMENTS.md)) and the verdicts ([RESULTS.md](RESULTS.md)).
People: Frank (author); "Astra" (another AI assistant Frank consulted on vision and strategy); ChatGPT (original
conversation, V0–V4); Codex (an earlier coding session); Claude in Claude Code (engineering and experiments, V5+).

---

## Phase 0 — Computational creativity (ChatGPT, Turns 1–4, Generations 0–23)

**Question:** how can a machine *create* rather than retrieve? The first answer was a toolbox (evolutionary search over ideas,
novelty search, random knowledge injection, MAP-Elites, external evaluation, MCTS). Frank then asked the process to evolve itself,
which produced the "generations":

- **Gen 0–7:** establish what to avoid; forced collisions between unrelated knowledge; attack the premise; a "reality glitch
  engine"; structured relationships and *missing edges*; a hypothetical Turku Energia challenge (Frank later won a real Turku
  Energia challenge at a hackathon); modelling competitors.
- **Gen 8–15:** evolve how it evolves; information is the bottleneck; search questions, not answers; an epistemic adversary;
  a synthetic waste-heat experiment; **evolve instruments of perception**; don't optimise immediate usefulness; escape consensus.
- **Gen 16–23 (the core philosophy):** stop treating the world as a database (possibility is relational); **every solution may
  contain other inventions** (Gen 17: explore differences that existing usefulness definitions ignore); test unintended functions;
  **capabilities without purposes** (Gen 19); **inventions become environments** (Gen 20); **invent resources** (Gen 21);
  **remove the idea generator** (Gen 22); **usefulness evolves — and must never grade itself** (Gen 23).
  "The box is a temporary consequence of what has been discovered."

## Phase 1 — From philosophy to software (ChatGPT/Codex, V0–V4)

- **V0–V1:** a persistent orchestrator for coding agents, an executable DSL, commercial matching against real expenditures; the
  "self-expanding vocabulary" idea.
- **V2–V3:** audits, new primitives, boundedness; meta-evolution; compiling discoveries (native C, WebAssembly); evolving
  objectives; real data; product construction and *falsification*; autonomous external exploration; comparative benchmark.
  Honest audits found that **random search discovered more behaviours than the adaptive engine**, and that only 1 of 5
  automatically generated product prototypes passed its real gate.
- **V4 Cosmos:** causal valuation of primitives (what becomes possible because this exists), causal feedback, universe
  construction (worlds with laws), retrospective commercialisation, an "economy of possibility". Causal tests were confounded
  (removing a primitive also removed its descendants).

## Phase 2 — Vision V5 and the evidence discipline (Claude Code, 2026-11-30)

Frank asked how novel the engine was and **why random search still beat it**; then asked to use the engine's own principles to
improve it. The diagnosis: *the engine optimises whatever is cheapest to measure* — every boundary it hit was a measurement and
every exploit a gap in one. Improvements derived from the philosophy:

1. **Reward the adjacent possible, not novelty** — credit abstractions by the new distinctions (input partitions) they open one
   step away. Implemented as sleep-time compression (after Stitch/babble/DreamCoder) with adjacent-possible selection.
2. **Gen 17 turned inward** — equivalent programs share structure (compression) and differ in ignored dimensions (exaptation).
3. **Every reward gets an adversary** — self-pairing, reading serialized text, re-encodings, world spawning, observer noise,
   numeric text, rounding noise, bin counts: each exploit (found by the engine) became a permanent adversary.
4. **Use random search, don't fight it** — a portfolio of arms with a 20% floor; blind search is one arm.
5. **Lab physics from discoveries** — cosmos discoveries become laboratory laws.

New generations: **Gen 24 instruments, not inventions; Gen 25 calibration is validation; Gen 26 conventions between agents;
Gen 27 the adjacent possible as the intrinsic quantity.** A literature review placed the work next to DreamCoder, Stitch,
babble, LILO, urn models of the adjacent possible, empowerment, POET/OMNI-EPIC, Hayek machines, Barve & Wagner's exaptation.

**Key decisions and outcomes:**
- Frank: "results matter; if faster trades quality, not worth it" → every speedup must be proven decision-identical.
- Frank asked for a learned component ("weights"); the learned operator arm looked great in pilots and **failed** its
  preregistered test → the rule: pilots are hypotheses, only sealed tests confirm.
- The portfolio **beat blind search on fresh deep tasks** (+1.02) and kept discovering new distinctions (Heaps' law) — the first
  confirmed mechanism. Delayed credit failed; markets and physics import were pilots only.
- Overnight autonomous round: instruments, domain adapter, markets, physics, retirement — mostly negative or unconfirmed,
  documented as such.

## Phase 3 — Real data (2026-11-30/12-01)

- Gen 17 on real data: find measurements that incumbent metrics ignore. ItalyPowerDemand with base operators found only
  rounding noise → the **resolution adversary**. Giving the engine generic positional primitives (argmax, halves, rotate) let it
  compose "when" concepts → **confirmed on PowerCons** (5/5 seeds). Lesson: **representation drives discovery**.
- Frank shared a ChatGPT discussion about a "cognitive seed" / abstraction-native intelligence. Assessment: it is EX NIHILO
  pointed inward; complementary, not separate.

## Phase 4 — The idea machine (2026-11-30)

Frank: "a machine that hands you a winning idea — that's the whole point", plugged into Claude Code (LLM proposes, engine
certifies). Data gathered with permission: devpost-hacks (sealed TreeHacks 2026), 262k Devpost projects, YC directory.

- **Judge:** effort (description length) predicts prizes (AUC 0.64); idea content adds almost nothing once effort is controlled;
  "atypical" pairs were mostly tag counts until an adversary removed that.
- **Generator:** winners *avoid* combinations that won before — copying past winners is a losing strategy.
- **LLM + certifier:** on TreeHacks 2026, the certifier moved Claude's ideas toward winners (+0.08, replicated over 5
  generations); on two events after the model's cutoff (exported by Frank with a browser script after Devpost blocked automated
  access) the effect was smaller and not confirmed — the recurring dev-to-fresh shrinkage.
- **Tunnel vision measured:** 69–76% of Claude-only idea skeletons already existed; titles repeat across runs — consistent with
  published LLM-homogeneity studies.
- Frank: "right now it only predicts winners… how do we make it imagine?" → **Gen 29 imagination engine**: typed capabilities,
  the adjacent possible over what has been built. **Confirmed** on a sealed backtest: later winners build its adjacent-possible
  combinations 2.7× as often; its imagined combinations get built 2–3× as often as controls.
- **Gen 30**: situation-level loops (sense → act) and a fresh-year replication — not confirmed (closing any loop is what winners
  do; role-level novelty added nothing; the one-year window was too small).

## Phase 5 — The lower substrate and reachability (2026-11-30)

"Go lower: give it only indexing and comparison — does it invent halving and argmax?" v1: nothing. Diagnosis: the anti-gaming
self-pairing rule made constants impossible (so halving was unreachable), and two-input operators could only receive the
current program in their first slot. Lesson: **every adversary needs a legitimacy test**. v2 fixed both (opt-in
`self_relate`): argmax/argmin were invented — but blind search found them as often; halving still never appeared. Lesson
reinforced: **reachability decides more than search strategy**.

## Phase 6 — Strategy, startup and the cognitive core (Astra discussions, 2026-11-30)

Frank shared extensive strategy notes from Astra. Main threads and Claude's assessment:
- **The Evolving Abstraction Model**: a model whose native outputs are executable abstractions, inventing its own representations
  and learning mechanisms inside EX NIHILO and improving the engine in turn. Agreed as the long-term frame; EX NIHILO is a weak
  version already. Prior art to beat: DreamCoder, AutoML-Zero, POET, AERA/Replicode, Clune's AI-generating algorithms, Gödel
  machines / Darwin Gödel Machine, Hyperagents, AlphaEvolve.
- **The strongest differentiator** (Astra): *causal affordance valuation* — select discoveries for the further discoveries they
  enable. Falsifiable claim and the A–E selector experiment (random, performance, novelty, compression, affordance); Claude
  added F, true counterfactual credit, and noted the portfolio's adjacent-possible sleep is a partial version never isolated.
- **Learning-efficiency experiment** (Astra): instances with 0/10k/100k/1M experience on unseen tasks, with ablations.
- **Business**: research-first; algorithm/mechanism discovery with objectively measurable gains as the first wedge; invention
  certificates; "technological option value"; an "invention foundry"; European/Finnish sovereignty as positioning, not a moat;
  academic collaboration before any spin-off; protect background IP. Claude flagged that funding figures, programmes, dates
  and named contacts in those notes were not verified.
- **Pushback recorded**: "5–10× over random" targets do not match how our gains look (+1 deep task, better growth curves);
  "EX NIHILO as its own first customer" only counts with provenance of what the engine vs the LLM did.

## Phase 7 — "Zero to hero every time?" → lifelong memory without tunnel vision

Frank asked how the engine gets smarter across runs. Honest answer: it accumulates within a run but starts every run empty.
Frank then asked whether lifelong memory would diverge from the vision or create tunnel vision. Answer: it diverges only if memory
becomes an authority (accumulated abstractions create path dependence; Astra later corrected the earlier "a frozen memory is
an LLM" line as too strong: the measured 69–76% redundancy is about our setup, not proof that LLMs cannot invent). Memory must be an incumbent with adversaries: entries earn their place by the
new distinctions they open, value is counterfactual (what they enable), a memory-free lineage always runs, remembered
abstractions are periodically re-derived, diversity is capped, and the selection rules themselves compete on sealed tasks.
That design, and the experiment to test it (including a "memory without safeguards" arm to measure entrenchment directly), is
the agreed next build — see HANDOFF.md §5 and ROADMAP.md.

## Recurring lessons (the project's own "laws")

1. The engine optimises what is cheapest to measure → adversaries everywhere, each with a legitimacy test.
2. Dev effects shrink on fresh data → preregister, seal, run once, publish failures.
3. Representation and reachability decide what can be discovered → improve them before tuning search.
4. Accumulation + compression + the adjacent possible is the mechanism with the best evidence.
5. For ideas: effort wins prizes; the engine's value is pointing at unbuilt, buildable combinations and pulling an LLM out of the
   familiar — not predicting winners.
