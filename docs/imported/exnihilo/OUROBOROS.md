# OUROBOROS: Cosmos studies Genesis's cognition (design v2, 2026-12-01; status updated 2026-12-02)

> **Status (2026-12-02, late).** PROP-1A confirmed the Cosmos → Genesis direction; acquired witnesses are persistent
> Genesis capabilities (RESULTS PI-1). The v0 loop design is `docs/OUROBOROS_V0.md`.
>
> **Earlier status (2026-12-02).**
> - **OB1 is closed as negative.** Guidance learned from Genesis's search traces, applied to executed candidates,
>   gave no benefit on fresh families once controls were fair (docs/RESULTS.md "OB1 (corrected)"). The
>   deferred-frontier engine is kept as a component.
> - **OUROBOROS continues with OB2,** following Astra: let Cosmos discover *computational laws*, i.e. semantic
>   equivalences and rewrites. Genesis applies them before execution, so they change how computation works rather
>   than ranking candidates.
> - **Method:** a reproduction of Ruler-style rewrite inference (term enumeration, fingerprints on probe inputs,
>   validation).
> - **Soundness:** laws are certified over a stated bounded domain covering every list shape the enumerator
>   produces. Only certified laws may remove candidates. Empirical-only laws are reported separately.
> - **Joint work:** with PULSAR (which reported a preliminary 5.6× wake-phase speedup with identical fingerprints,
>   to be audited) and VOID.
> - **First diagnostic, OB2-0:** `examples/ob2_laws.py`.
> - **OB2-0 result:** sound laws, ~11 % of executions skipped, no solve gain at 10 s.
> - **Next, after PULSAR merges:** a factorial test (reference / PULSAR / laws / both) on deterministic pools and
>   frozen independent families. It measures valid solves, maximum completed depth, unique behaviours, generated vs
>   executed candidates, and law-evaluation and acquisition costs.
> - **Then:** binary and conditional laws, and CONSTELLATION's version-space headroom diagnostic (VSA-0).


Part of the EVENT HORIZON track (docs/EVENT_HORIZON.md), proposed by Astra. v2 incorporates Astra's review of v1. Nothing
here is implemented or a result yet.

**Idea.** Genesis's search is itself a system to study. Every run leaves a trace: candidates tried, their behaviours
and levels, which of them ended up inside a solution, and where the time went. Cosmos treats these traces like any
unfamiliar environment. It proposes mechanisms that change how hypotheses are eliminated or ordered, validates them,
and exports them through EX-0. Genesis re-validates each one independently, admits it, and uses it. The changed
cognition produces new traces for Cosmos to study.

**Why now.** AB1-0 measured an oracle ceiling of about 60× fewer candidates (median; larger at depth, and also on
unrelated tasks). OUROBOROS asks how much of that ceiling can be acquired without the oracle.

## Three kinds of acquired mechanism (Astra's correction)

Held-out traces can never prove soundness: a rule that preserved every observed solution may still remove the only
solution of a new task. So mechanisms are typed, and each type has its own validation and execution mode:

| kind | statement | validation | execution |
|---|---|---|---|
| **Certified law** | "no candidate in this family can be part of a solution, under assumptions A" | proof from operator semantics, or exhaustive verification over the stated bounded domain (all inputs of length ≤ n, values < v, programs ≤ size s) | hard pruning, only where assumptions A hold for the task |
| **Predictive heuristic** | "candidates in this family rarely end up in solutions" | empirical generalization on held-out traces | **deprioritization with protected fallback**: never discards; deferred candidates are revisited when the preferred frontier is exhausted or a fixed budget share (e.g. 20 %) is reached |
| **Prioritization rule** | "explore these first" | end-to-end performance on fresh tasks | reordering only |

EX-0 kinds: `law` for certified laws, with the assumptions and the verification certificate in `validation_evidence`;
`predicate` for heuristics and orderings. A receiver applies hard pruning only to `law`s whose certificate it has
re-checked itself.

Candidate certified laws in the current DSL can be checked by exhaustive small-domain verification. Examples:

- Length or type invariants of operators with known output-shape bounds. A subtree whose length bound can never reach
  the target length under any parent chain within the remaining budget can be pruned. This must account for the
  operators that can grow length (concat, pair) up to the remaining level budget (Astra's AB1 point).
- Algebraic identities that make one subtree observationally equivalent to another, already covered by OE, which
  serves as a sanity check.

**Bounded certificates (Astra).** A certificate states its applicability conditions: substrate version, operator set,
input bounds (list lengths, value ranges), and the search space (maximum program levels). Genesis enforces them at
deployment and never applies the law outside them. For hard pruning, the certificate must show that removing the
candidate cannot prevent constructing a valid solution inside the declared space. That a candidate does not itself
match the task is not enough.

Distinct from all of these is the **AB1 oracle**, which uses knowledge of the solution and is never deployable.

## OB1 arms (equal total compute; trace collection, mining, validation and deployment all charged)

| arm | pruning/ordering source | mode | purpose |
|---|---|---|---|
| A | none (plain enumerator) | none | control |
| B | hand-written conventional shape and type rules | certified | strong conventional baseline |
| B2 | **abstract-interpretation pruning** (interval/length/type abstract domains propagated through operators, with remaining-budget reachability) | certified | stronger deductive synthesis baseline (Astra) |
| C | random rules at the same pruning or deprioritization rate as E | same as E | is any pruning at this rate enough? |
| S | **statistical classifier** (logistic or tree) on the same trace features | guidance with fallback | does executable law synthesis add value over ordinary prediction? (Astra) |
| D | Genesis mines laws from its own traces | both modes | is a second system needed? |
| D+ | Genesis self-mining with the SAME predicate-construction machinery and budget as Cosmos, same observations | both modes | attribution (Astra): separates 'more expressive miner' from 'separate exploratory system + exchange' |
| E | Cosmos mines laws from Genesis traces; Genesis re-validates through EX-0 | certified laws hard; heuristics as guidance with fallback | the OUROBOROS arm |
| G | E's heuristics forced into guidance-with-fallback only | guidance | gain without ever discarding (Astra) |
| F | AB1-0 oracle (keep-one) | — | ceiling, not deployable |

**Endpoints.** Valid held-out solves and time to solve at equal wall-clock, plus solutions lost to pruning. Lost
solutions must be 0 for certified arms; any loss there is reported as a soundness failure.

**Data.** Training traces come from CA2 development families (seeds 1–3). Deployment uses fresh generator seeds, then
a sealed, independently authored family for confirmation.

**Second cycle.** Re-collect traces under the admitted mechanisms, mine again, and test whether the second-cycle
mechanisms add value the first-cycle ones did not.

## Cosmos must bring something Genesis does not

If D and E use the same mining algorithm, E vs D only tests packaging. So in OB1 Cosmos contributes what Genesis
lacks: **exploratory construction of law candidates as executable programs**. It enumerates bounded predicate
programs over trace features and abstract operator signatures, using Cosmos's own open-ended search and novelty
machinery, and runs experiments across environments (other task families, other substrates). Genesis's own miner (D)
is restricted to its native mechanism: frequency statistics over its own traces. If E does not beat D, the
conclusion is that a separate exploratory system adds nothing here, and that would be reported.

## OB2 (later, do not mix into OB1): experimental computational metacognition

Cosmos actively experiments on isolated, resource-bounded **forks** of Genesis. It intervenes on:

- which knowledge is available
- how candidates are represented
- which operators are allowed
- search depth and resource allocation
- hypothesis order
- which laws govern pruning

It then infers causal relationships about Genesis's cognition from the consequences. This turns trace mining into
interventional science on an intelligence. RS2 showed that direct counterfactual valuation is expensive while
predictors learned from it are cheap (RS2-B). OB2 will need the same economics.

## What counts as success (Astra's four levels, evidence kept separate)
1. **Acquired search guidance:** Genesis searches faster with mechanisms mined from earlier traces.
2. **Acquired certified deduction:** discovered, bounded-certified laws remove candidate families without losing
   valid solutions.
3. **Cumulative improvement:** newly acquired mechanisms make finding further useful mechanisms possible or cheaper.
4. **Bidirectional development:** improved Genesis mechanisms measurably accelerate Cosmos's invention, which in turn
   improves Genesis. Exchanging artifacts alone does not count.

OB1-0 (`examples/ob1_diag.py`) is the cheap first diagnostic on AB1-style traces. It measures generalization to unseen
concept families, headroom captured, evaluation overhead, ranking quality and certifiability, before the full live
OB1.

## Prior work to verify before any novelty claim

- Neo (Feng et al. 2018): conflict-driven learning of pruning lemmas. This is the closest prior work.
- Abstract interpretation for synthesis pruning (e.g. Blaze; Wang et al.).
- FlashMeta/PROSE witness functions.
- DeepCoder-style learned guidance (Balog et al. 2017).
- Equality saturation (egg).

What would be ours: mechanisms mined by a separate exploratory system, typed by soundness, exchanged and re-validated
as executable artifacts, and tested for compounding across cycles.

**Codex.** One adversarial review of the OB1 implementation is reserved before its results are interpreted.
