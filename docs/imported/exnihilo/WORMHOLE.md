# PROJECT WORMHOLE: lateral, analogical and combinatorial cognition (registered 2026-12-02; design only)

Proposed by Frank and Astra. It does not interrupt PROP-1, and nothing is implemented yet.

**Three directions of reasoning so far:**
- **Forward:** what can I construct from what I know? This is bottom-up enumeration, accelerated by PULSAR.
- **Backward:** what would need to exist for this outcome to be possible? Witness functions, PROP-0/1.
- **Sideways (WORMHOLE):** where else does a similar relationship exist, and what happens if I bring it here?
  Structural analogy, cross-domain transfer and conceptual blending.

Neither forward nor backward reasoning should become Genesis's only architecture. Backward reasoning is goal-directed;
if it dominated, Genesis would become a strong goal solver with fewer surprising discoveries. Cosmos's purpose-free
exploration must keep its breadth as deduction gets faster.

## A working taxonomy of reasoning modes (Astra's scaffolding, not a fixed or exhaustive architecture)

| direction | mechanism | where it lives now |
|---|---|---|
| forward | construct possibilities from knowledge | enumeration, PULSAR |
| backward | infer prerequisites from outcomes | PROP-0/1 witnesses, VOID |
| sideways | transfer structure between unrelated domains | WORMHOLE (new) |
| inward | investigate and modify one's own reasoning | OUROBOROS |
| outward | explore without goals | Cosmos |
| upward | abstract experiences into principles | library learning (CA2), EDEN |
| downward | instantiate principles in situations | macro use, witnesses |
| transformative | change the representation or assumptions | EVENT HORIZON |
| counterfactual | what would happen under other conditions | RS2 forked rollouts, OB2 (planned) |

The eventual goal is for Cosmos to discover modes that fit none of these categories.

## Levels

| level | mechanism | links |
|---|---|---|
| W1 | retrieve a structurally analogous experience | library retrieval (CA1/CA2) |
| W2 | discover mappings between representations | EVENT HORIZON |
| W3 | transfer executable mechanisms through those mappings | EX-0 |
| W4 | blend partially compatible concepts into a new mechanism | Cosmos invention |
| W5 | analogies between computational paradigms | QUASAR, CONSTELLATION |
| W6 | invent new mechanisms for analogical reasoning itself | OUROBOROS |

## First experiment (cheap, oracle first): WH-0, computational serendipity

- **Setup.** Several computational environments share hidden structural correspondences, e.g. the same algebraic
  structure over lists, over numbers, and over world states. The organism acquires capabilities in each
  independently.
- **Question.** Does it discover transferable relationships without being given the correspondence? Do those
  transfers enable computations it could not reach otherwise?
- **Oracle diagnostic first.** Supply the true correspondence and measure the value of transfer. If even the oracle
  transfer gives little, change the environments.
- **Controls:** conventional retrieval, surface similarity, random transplantation, ordinary macro reuse, and an
  established structure-mapping algorithm (SME).
- **What would be most interesting:** useful relationships the designer did not encode as intended correspondences,
  independently validated.
- **Later:** a stuck problem is set aside, exploration elsewhere yields a capability, and the organism realizes it
  solves the stuck problem.

## Prior work (verify each against its primary source before citing in results)

- **Gentner 1983,** *Structure-mapping: a theoretical framework for analogy* (Cognitive Science). Analogy maps
  relational structure, not surface features.
- **Falkenhainer, Forbus & Gentner 1989,** *The Structure-Mapping Engine* (Artificial Intelligence). A computational
  implementation and a strong baseline.
- **Computational conceptual blending** (the COINVENT project; *A computational framework for conceptual blending*,
  Artificial Intelligence 2018). New concepts from combining structures, in mathematics and music.
- **DORA/LISA** (Doumas et al. 2022). Relational learning and cross-domain generalization.
- **Symbolic metaprogram search** (Nature Communications 2024).

None of the underlying ideas is ours. A contribution would have to come from integrating them into a cumulatively
developing organism and validating the effect, with no novelty claim before then.

**Principle.** Creativity without verification produces arbitrary combinations; verification without creativity
produces narrow optimization. Both modes stay.

## WH-0 small diagnostic (design, 2026-12-03; not started; no large parallel computation)
**Question:** can knowledge acquired in one representation help in another through a structural correspondence?

**Design:**
- **Environments:** two environments sharing a hidden structure. Example: list rotations and modular arithmetic on
  offsets (both cyclic groups); EH2's coordinate and permutation environments are other candidates.
- **Knowledge:** acquired in environment 1 (witnesses or macros).
- **Oracle first:** supply the true correspondence (a mapping between representations, with executable translations
  in both directions) and measure the value of transferred knowledge in environment 2.
- **Controls:**
  - no transfer
  - surface-similarity transfer
  - random correspondence
  - knowledge acquired directly in environment 2 at matched compute
  - a structure-mapping baseline (SME-style), if one can be reproduced cheaply
- **Guardrails:** a successful mapping on bounded examples is not universal equivalence; every transferred mechanism
  is re-validated by execution in environment 2.
- **Gate:** proceed to autonomous correspondence discovery only if oracle transfer gives clear headroom over the
  controls.
