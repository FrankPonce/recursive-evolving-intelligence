# PROJECT EDEN: a persistent developmental universe (registered 2026-12-02; design only)

Proposed by Frank and Astra. It is registered now, but no large experiment runs until the critical path below is
further along.

**Idea.** One persistent Genesis organism develops over weeks inside an expandable environment. The interesting part
is not a personality or a simulated daily life. It is watching **competencies actually develop**, with independently
verifiable evidence of what the organism learned and when. Observatory becomes the window into that history.
Eventually the question changes from "what feature should we implement?" to "what experience should it have next?".

## How it differs from LLM-agent worlds

Persistent LLM agents in simulated towns (e.g. Pino) start from a pretrained language model and adapt their behaviour.

| | LLM-agent worlds | EDEN |
|---|---|---|
| starting point | pretrained language model | a minimal substrate |
| language | already present | to be grounded through experience |
| what develops | behaviour | executable concepts and cognitive mechanisms |
| imagination | generated text | executable simulations |

EDEN must not become a visually impressive simulation that hides limited intelligence underneath. Scripted
behaviour, image classification, continuous execution or the reuse of a shared operator never counts as development.

## First experiment: EDEN-1, learning through visual experience (links CT1, SPECTRUM, EVENT HORIZON, OUROBOROS)

**Question.** Can elementary visual experience produce executable, transferable concepts that improve *nonvisual*
reasoning? The concepts in view are symmetry, invariance, equivalence, composition, reversibility, recurrence and
containment.

**Most ambitious form:** concepts acquired perceptually improve the organism's own reasoning machinery. One example:
learning that some transformations undo themselves (T(T(x)) = x), then applying that relation to simplify
`reverse(reverse(x))` in its own search, which is a law of the OB2 kind.

**Design sketch** (cheap; tiny 8×8 or 16×16 grids, no pretrained vision, no human words at first):
- **Training:** an elementary visual task family where shapes vary in colour, size and position. Relations include
  rotation, reflection, repetition, containment and occlusion.
- **Test:** independently authored nonvisual families, for example numerical sequences with symmetry or recurrence
  structure, and computational-law discovery on Genesis's substrate.
- **Arms at equal total compute:**
  - no visual experience
  - random images
  - meaningful visual relations
  - direct numerical training
  - extra compute without education
- **Guards:**
  - the evaluator never supplies the analogy, and the visual adapter does not pre-encode the abstract relation
  - transfer through an identical shared list operator is reported separately (SPECTRUM v1 caveat)
  - learning the mechanism visually is compared against learning it directly
- **Words later.** Words come only after concepts are acquired: arbitrary symbols are first associated with
  acquired concepts. *Meaning should refer to acquired knowledge, not substitute for it.* After that comes
  compositional instruction following, e.g. "move the small red circle inside the large square" without having
  seen that sentence.

## Prior work to reproduce or borrow (verify each against its primary source first)

| work | relevance (Astra's subjective rating) |
|---|---|
| Doumas et al. 2022, *A theory of relation learning and cross-domain generalization* (DORA/LISA) | 10/10: relational abstraction from visual stimuli, cross-domain transfer |
| *Symbolic metaprogram search improves learning efficiency and explains rule learning in humans*, Nature Communications 2024 | 10/10: programs that transform programs; anti-unification |
| Yildirim and Jacobs 2015, *Learning multisensory representations for auditory-visual transfer of sequence category knowledge* | 9/10: programs as modality-independent concepts |
| DreamCoder (Ellis et al. 2021/2023) | 9/10: cumulative executable abstractions; the authors point to a cross-domain language of thought |
| NEUMANN 2024, differentiable logic programs for abstract visual reasoning | 8/10 |
| Spatial training and mathematics in children (Nature Human Behaviour 2021, n ≈ 17,000; meta-analysis g ≈ 0.28, 2022; Developmental Science 2020) | 7/10: transfer is real but specific and modest; distant transfer is often absent |
| Oudeyer et al., curiosity and learning-progress-driven development | design of the autonomous loop |

Our candidate contribution, not yet found in prior work: perceptually acquired concepts improving an organism's
*own synthesis machinery*, and doing so cumulatively, in reciprocal development with an invention engine.

## Sequence (Astra)

1. PULSAR + VOID (faster, less unnecessary computation)
2. OUROBOROS (discovering and adopting cognitive improvements)
3. EDEN v0: persistent organism, structured experiences, an autonomous loop driven by learning progress
4. SPECTRUM: elementary vision, geometry and sound
5. Grounded semantics
6. EDEN v1: self-chosen investigations, real data, creative generation

Neural perception is not excluded on principle. The goal is developmental intelligence, not opposition to any method.
