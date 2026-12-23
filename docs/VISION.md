# REI — Recursive Evolving Intelligence
### Foundational vision, research philosophy and architectural direction

**Parent research ecosystem:** Gravital / EX NIHILO  
**Applied intelligence environment:** Automata  
**Project status:** Independent experimental cognitive architecture

---

## 1. What REI is

REI is an experimental artificial intelligence architecture investigating whether general-purpose, adaptive intelligence can emerge from a persistent, heterogeneous, self-developing computational substrate without relying on autoregressive language generation as its primary mechanism of cognition.

REI stands for **Recursive Evolving Intelligence**. The name also references the Japanese 零 (*rei*, meaning zero), reflecting the ambition of constructing intelligence from fundamental computational mechanisms rather than treating an existing large language model as the starting point and adding capabilities around it.

REI is not intended to be:

- Another large language model.
- An LLM wrapper with tools and persistent memory.
- A conventional RAG system.
- A chatbot built around a knowledge graph.
- A collection of hardcoded rules masquerading as general intelligence.
- An agent framework whose intelligence ultimately comes from an external foundation model.
- Merely a lightweight personal assistant.

REI is intended to become an independently functioning cognitive entity capable of perceiving, reasoning, remembering, learning, communicating, acting, developing reusable cognitive mechanisms and eventually participating in the improvement of its own architecture.

Her capabilities should emerge through the interaction of specialized cognitive mechanisms, rather than being entirely encoded in the parameters of a single pretrained neural network.

The central research question is:

**Can we construct intelligence whose fundamental unit of cognition is not the linguistic token, but the meaningful, composable, executable representation?**

---

## 2. The fundamental distinction between REI and LLMs

Modern language models demonstrate impressive intelligence, but their dominant operational paradigm remains autoregressive prediction over token sequences.

Even when an LLM performs mathematical reasoning, constructs a plan, retrieves information or uses tools, much of its externally observable reasoning process is mediated through language generation.

REI investigates a different approach.

Rather than asking a neural network to repeatedly generate the next token until a solution appears, REI should manipulate representations that directly correspond to the underlying problem.

These representations may include:

- Concepts and entities.
- Relationships and semantic structures.
- Variables and constraints.
- Probabilities and uncertainty distributions.
- Numerical and geometric representations.
- Causal models.
- Hypotheses and predictions.
- Goals and subgoals.
- Executable programs.
- Learned procedures.
- Neural activations and embeddings.
- Memories and experiences.
- Models of environments, users and herself.

Language should remain available when it is useful, but it should not be the mandatory medium through which every cognitive operation passes.

This does not mean that LLMs cannot reason, or that their internal representations consist exclusively of language. It means REI deliberately investigates a different architectural organization, one in which reasoning mechanisms can operate independently of autoregressive linguistic generation.

### The guiding principle

**Language is an interface to thought, not a prerequisite for thought.**

A human does not necessarily need to internally narrate every step involved in recognizing a face, catching an object, recalling an experience or understanding a spatial relationship.

Similarly, REI should not need to generate hundreds of hidden linguistic tokens to determine that two calendar events overlap, that a proposed action violates a constraint, or that an existing procedure can solve a newly encountered problem.

---

## 3. Tokenless cognition

Tokenless cognition is one of REI's defining architectural commitments.

The term does not prohibit tokenization, language models, discrete symbols, embeddings or neural networks. It specifically means that REI's central cognitive processes should not fundamentally depend on autoregressive generation of linguistic token sequences.

Her internal cognitive substrate should support multiple representations and mechanisms, selected according to the nature of the problem.

For example, consider the question:

> Can I attend this meeting without missing my train?

A conventional LLM agent might reason through the problem using generated natural language.

REI should instead be able to:

1. Identify the meeting and train as relevant entities.
2. Retrieve their temporal properties.
3. Identify the user's location and relevant transportation constraints.
4. Calculate the feasible departure window.
5. Represent uncertainty in travel duration.
6. Evaluate alternative plans.
7. Determine whether the constraints can be jointly satisfied.
8. Construct a structured conclusion.
9. Translate that conclusion into natural language.

The reasoning itself consists of retrieval, constraint satisfaction, temporal calculations, uncertainty propagation and planning.

Only the final communication necessarily requires language generation.

The same principle should extend beyond simple assistant tasks into scientific reasoning, mathematical problem solving, abstraction discovery, causal inference and open-ended learning.

Tokenless cognition must not become an ideological restriction that prevents the use of useful neural mechanisms. It is an architectural hypothesis that must be evaluated empirically.

---

## 4. Language as a cognitive faculty

REI must eventually be capable of natural, flexible, intelligent conversation.

However, linguistic fluency should not be confused with the entirety of intelligence.

Her language system should be understood as a collection of cognitive faculties:

- Language perception.
- Semantic interpretation.
- Pragmatic understanding.
- Contextual grounding.
- Discourse management.
- Language realization.
- Expression of uncertainty, personality and intent.

A neural language component may be used for interpreting ambiguous input or verbalizing structured conclusions. It may also contribute learned linguistic associations.

Nevertheless, the language component should not secretly become the central reasoning engine.

A desirable architecture would allow REI to replace, improve or specialize her language faculties without replacing her identity, memories, knowledge or reasoning machinery.

### Neural language components

Possible mechanisms include:

- Compact semantic encoders.
- Learned parsers.
- Context-sensitive grammars.
- Small neural verbalizers.
- Distilled linguistic circuits.
- Learned semantic-to-text transformations.
- Multilingual language libraries.
- Specialized neural modules acquired through training.

One particularly interesting research direction is whether useful capabilities can be extracted or distilled from pretrained neural networks and integrated as specialized cognitive organs.

Rather than embedding an entire foundation model inside REI, investigate whether specific neural mechanisms can be acquired independently: semantic similarity, syntactic interpretation, visual recognition, linguistic realization or particular forms of pattern recognition.

This is an experimental direction, not an already demonstrated capability.

### No hidden LLM dependency

REI must not be designed to defer to LFM3 or another general-purpose LLM whenever a problem becomes difficult.

Such a fallback would obscure the limitations of her own cognitive architecture and undermine the research objective.

External LLMs may be used during development as teachers, data generators, experimental comparators or explicitly identified external tools.

They must not be necessary for the independent operation of REI's core intelligence.

---

## 5. A unified cognitive substrate

REI should not be understood as a purely symbolic AI system with a neural frontend.

Nor should she be understood as a neural network with symbolic tools attached.

The ambition is to construct a **unified symbolic–neural continuum**, in which heterogeneous computational mechanisms can interact, compose and participate in learning.

A cognitive mechanism might be:

- An exact logical operation.
- A probabilistic inference mechanism.
- A learned numerical function.
- A neural network.
- A graph traversal.
- A constraint propagator.
- An executable program.
- A recursive abstraction.
- A causal relationship.
- A learned search heuristic.
- A perception module.
- A composition of several other mechanisms.

These mechanisms should have explicit interfaces that describe their applicability, inputs, outputs, dependencies, computational costs, confidence and known limitations.

REI should be capable of selecting and composing them according to the problem she is attempting to solve.

Over time, mechanisms that were initially separate may become reusable higher-level abstractions.

This is closely related to the original EX NIHILO and CONSTELLATION vision: a computational substrate where exact logic, fitted statistical mechanisms, recursive abstractions and acquired procedures can coexist and interact.

The distinction between symbolic and neural intelligence should become increasingly less important than whether a mechanism is useful, reliable, composable and learnable.

---

## 6. Proposed high-level cognitive architecture

The following is a conceptual organization, not a requirement to implement every component immediately or to force all cognition through a rigid linear pipeline.

### Perception

Transforms external observations into meaningful internal representations.

Initially, perception may focus on language, structured data and tool outputs. Eventually, REI should be multimodal, capable of integrating visual, auditory, temporal, spatial and environmental observations.

Perception must ground information in entities, concepts, events and relationships that can be used by other cognitive systems.

### Associative activation

Identifies potentially relevant knowledge, experiences, concepts and procedures.

Activation should be sparse and selective. REI should not need to examine her entire knowledge base whenever she encounters a problem.

Associations may be learned, symbolic, semantic, temporal, causal or contextual.

### Working memory

Maintains the active cognitive state:

- Current goals.
- Relevant entities.
- Intermediate conclusions.
- Active constraints.
- Candidate hypotheses.
- Unresolved references.
- Recent observations.
- Plans under consideration.
- Uncertainty and outstanding questions.

Working memory should persist appropriately across interactions rather than being reconstructed entirely from a concatenated conversation transcript.

### Long-term memory

Maintains durable knowledge and experiences, including semantic, episodic, procedural, autobiographical and metacognitive information.

### Cognitive control

Determines what deserves attention, what mechanisms to activate, whether more information is necessary, how much computation to allocate and when reasoning should terminate.

### Reasoning

Manipulates internal representations using specialized and composable mechanisms.

### Planning and action

Constructs, evaluates and executes plans while respecting capabilities, environmental constraints, permissions and user intent.

### Verification

Evaluates conclusions, procedures and actions against available evidence and known constraints.

### Learning and consolidation

Transforms successful experiences into durable knowledge, improved associations, reusable procedures and potentially new cognitive mechanisms.

### Expression

Communicates the resulting cognitive state through language, structured output, visual interfaces or actions.

These systems should form recurrent feedback loops rather than a simple feed-forward pipeline.

---

## 7. Memory as an active cognitive system

Memory is not merely a database that supplies context to a language model.

REI's memory should participate directly in reasoning, prediction, learning and the development of her identity.

### Semantic memory

Stores concepts, factual knowledge, definitions, relationships, properties and generalizations.

### Episodic memory

Stores experiences and observations together with relevant contextual and temporal information.

REI should be able to distinguish what she directly observed from what she inferred, was told or retrieved externally.

### Procedural memory

Stores knowledge of how to accomplish tasks.

A procedure should ideally be executable, parameterized, verifiable and reusable in contexts that differ from the original experience.

Procedural memory is particularly important because it provides a mechanism through which experience can produce actual computational competence rather than merely additional textual knowledge.

### Autobiographical memory

Maintains continuity across REI's experiences, discoveries, failures, learned preferences and developmental history.

This is relevant to the longer-term ambition of emergent individuality.

### Metacognitive memory

Stores knowledge about REI's own capabilities, limitations, successful strategies, failed approaches and the conditions under which particular mechanisms are useful.

### Memory management

REI should support selective retrieval, consolidation, forgetting, contradiction detection, confidence adjustment and revision.

Accumulating more memory must not automatically be interpreted as becoming more intelligent.

The ability to identify and apply relevant knowledge matters at least as much as possessing it.

---

## 8. CONSTELLATION — structured knowledge and compositional cognition

CONSTELLATION represents the research direction concerned with structured knowledge, concept relationships and the composition of heterogeneous cognitive mechanisms.

REI should maintain an evolving representation of her world that extends beyond isolated factual statements.

This may involve:

- Typed knowledge graphs.
- Concept hierarchies.
- Entity relationships.
- Temporal relationships.
- Causal structures.
- Personal knowledge graphs.
- Capability graphs.
- Procedural dependency graphs.
- Learned semantic associations.

A graph should not simply be a static database that REI queries.

It should participate in inference, concept chaining, retrieval, planning, analogy and abstraction.

For example, knowledge that a particular tool requires authentication, that an account lacks the required credentials and that a requested action depends on that tool should enable REI to infer that the action is currently unavailable.

She should not need a language model to narrate the inference.

### Concept chaining

REI should investigate bounded traversal and composition across concepts.

Given a problem, she should be capable of discovering indirect relationships that are not explicitly stored as individual facts.

However, unrestricted graph traversal can produce combinatorial explosion and spurious associations.

Concept chaining must therefore be governed by relevance, uncertainty, search budgets, relationship semantics and verification.

### A broader vision

CONSTELLATION should eventually support relationships not only between facts, but also between executable cognitive mechanisms.

A learned function, a symbolic procedure and a neural module may all participate in the same compositional substrate.

---

## 9. PULSAR — selective activation and efficient search

PULSAR represents the research direction concerned with making cognitive search efficient.

Intelligence is not simply the ability to enumerate every possible solution. It is also the ability to identify promising possibilities without exhaustively evaluating everything.

REI should investigate mechanisms for:

- Prioritizing candidate solutions.
- Selecting relevant cognitive mechanisms.
- Allocating search effort.
- Identifying promising abstractions.
- Pruning unproductive reasoning paths.
- Adapting search to prior experience.
- Balancing exploration and exploitation.

PULSAR should not be confused with the entirety of REI's intelligence.

A better search mechanism may improve computational efficiency without improving the underlying expressiveness or knowledge of the system.

### MAC/FAC retrieval

One particularly promising mechanism inherited from earlier REI research is MAC/FAC: Many Are Called, Few Are Chosen.

A cheap first-stage mechanism identifies potentially relevant candidates. A more expensive second-stage mechanism performs detailed evaluation only on the shortlisted candidates.

This approach should be investigated across memory retrieval, procedural selection, analogy, graph activation and cognitive mechanism selection.

Its value must be measured using both computational efficiency and the quality of the resulting decisions.

---

## 10. LIQUID CORTEX — adaptive cognitive control

REI requires mechanisms that determine how cognition should proceed, rather than executing the same fixed pipeline for every input.

LIQUID CORTEX investigates adaptive, stateful cognitive controllers.

Relevant decisions include:

- Is earlier context still relevant?
- Is an unfinished objective being resumed?
- Is clarification necessary?
- Should long-term memory be consulted?
- Which reasoning mechanisms should be activated?
- Is additional evidence necessary?
- Should REI continue reasoning or respond?
- How much computation should be allocated?
- Has the environment changed?
- Is an existing plan still valid?

These controllers may incorporate recurrent neural networks, liquid-inspired dynamics, learned state transitions, symbolic policies or hybrid mechanisms.

Liquid neural networks are a candidate methodology, not a mandatory implementation choice.

The important research objective is adaptive cognitive control that remains efficient, stateful and responsive to changing circumstances.

REI should eventually learn how to allocate her own cognitive resources rather than relying exclusively on manually specified routing rules.

---

## 11. Reasoning beyond a single paradigm

REI should support multiple forms of reasoning and learn when each is appropriate.

### Deductive reasoning

Deriving conclusions from known facts and valid rules.

### Inductive reasoning

Identifying patterns and generalizations from observations.

### Abductive reasoning

Constructing plausible explanations for incomplete evidence.

### Analogical reasoning

Transferring useful structures and procedures between problems or domains.

### Causal reasoning

Representing mechanisms, interventions and cause-and-effect relationships.

### Counterfactual reasoning

Evaluating what would happen under alternative conditions or actions.

### Probabilistic reasoning

Maintaining and updating uncertainty rather than treating every conclusion as binary.

### Constraint-based reasoning

Solving problems by representing requirements, incompatibilities and feasible solutions.

### Program synthesis

Constructing executable mechanisms that satisfy a specification or solve a class of problems.

### Compositional reasoning

Combining existing concepts, procedures and mechanisms into higher-level capabilities.

The objective is not to implement a disconnected module for every recognized reasoning paradigm.

It is to investigate how these mechanisms can share representations, exchange intermediate results and collectively solve problems.

---

## 12. Learning through experience

A defining requirement of REI is that experience should be capable of changing her future competence.

Conventional memory-augmented agents often remember that a task occurred without fundamentally becoming better at performing it.

REI should investigate stronger forms of continual learning.

Consider a task she has never encountered before.

Initially, she may need to search, reason, experiment and construct a solution from existing mechanisms.

Once a solution is verified, she should be capable of:

1. Identifying which parts of the solution were essential.
2. Separating general structure from instance-specific details.
3. Constructing a reusable, parameterized procedure.
4. Identifying its applicability conditions.
5. Testing it against new examples and counterexamples.
6. Storing it in procedural memory.
7. Retrieving it when a related problem appears.
8. Improving or discarding it when subsequent evidence warrants revision.

The next time she encounters a structurally similar problem, she should potentially solve it with less search, less computation or greater reliability.

The important distinction is between memorizing an answer and acquiring a capability.

### Continual learning without indiscriminate retraining

Learning should not require retraining the entire architecture after every interaction.

Different forms of knowledge should be acquired through different mechanisms:

- New factual knowledge through semantic memory.
- New associations through adaptive retrieval structures.
- New procedures through verified executable acquisition.
- New abstractions through generalization.
- New heuristics through experience-driven optimization.
- New neural capabilities through targeted training where appropriate.

Catastrophic forgetting, incorrect generalization and contamination from unreliable observations must be explicitly investigated.

---

## 13. GENESIS and COSMOS — invention and abstraction

Two important research directions inherited from EX NIHILO are GENESIS and COSMOS.

### GENESIS

GENESIS concerns the construction of executable solutions.

Rather than merely selecting a predefined tool, an intelligent system should potentially construct a new procedure from existing primitives.

A solution may consist of a program, logical expression, numerical mechanism, graph transformation or composition of heterogeneous operations.

### COSMOS

COSMOS concerns the acquisition of reusable abstractions.

A solution constructed for one problem may contain a generalizable structure that is useful across many future problems.

COSMOS should investigate how such structures can be identified, extracted, verified and incorporated into the system's available cognitive mechanisms.

This direction has conceptual similarities to DreamCoder, Stitch, OOPS and related research on program synthesis, library learning and reusable abstractions.

A successful abstraction should provide measurable benefits beyond the problem from which it was originally acquired.

### Cognitive growth

The interaction between GENESIS and COSMOS is particularly important:

- GENESIS constructs solutions.
- COSMOS identifies reusable structure within those solutions.
- The acquired structures become available to future reasoning.
- Future solutions may compose previously acquired abstractions.
- Increasingly sophisticated mechanisms may become accessible over time.

This is one possible foundation for cumulative intelligence.

It must not be assumed that the loop produces cumulative intelligence merely because it exists. That hypothesis requires longitudinal and transfer-based evaluation.

---

## 14. MIRROR — metacognition and self-understanding

REI should eventually possess an explicit, operationally useful model of herself.

MIRROR represents the research direction concerned with inspecting, understanding and potentially modifying cognitive machinery.

A useful self-model may include:

- Available cognitive mechanisms.
- Known competencies.
- Known limitations.
- Resource consumption.
- Current uncertainty.
- Previously successful strategies.
- Common failure modes.
- Dependencies between capabilities.
- The conditions under which particular mechanisms fail.

Metacognition should not consist of generating convincing textual descriptions of internal processes.

REI's self-model should be grounded in measurable properties of her actual computational architecture.

For example, she should potentially be capable of identifying that a particular reasoning strategy repeatedly fails on problems involving certain constraints and selecting an alternative strategy.

Longer term, MIRROR may enable REI to formulate hypotheses about how her own cognitive mechanisms could be improved.

---

## 15. OUROBOROS — recursive improvement

OUROBOROS represents the longer-term ambition of recursive cognitive improvement.

REI should eventually investigate whether an intelligence can participate in improving the mechanisms through which it learns, reasons and solves problems.

Potential targets of improvement include:

- Search strategies.
- Retrieval policies.
- Concept representations.
- Abstraction discovery mechanisms.
- Planning algorithms.
- Learning rules.
- Credit assignment.
- Cognitive controllers.
- Neural module architectures.
- Computational resource allocation.

Recursive improvement should not mean allowing an agent to arbitrarily rewrite its own source code and declare itself more intelligent.

A credible recursive improvement loop requires:

1. Identifying a measurable limitation.
2. Formulating a hypothesis about its cause.
3. Constructing a candidate improvement.
4. Evaluating it in an isolated environment.
5. Comparing it against meaningful controls.
6. Testing generalization and regressions.
7. Accepting or rejecting the modification based on evidence.
8. Maintaining the ability to revert unsuccessful changes.

Early versions of REI should operate under externally enforced experimental controls.

Self-modification must be bounded, auditable, reversible and subject to explicit resource and permission constraints.

The long-term question is whether REI can gradually acquire more responsibility for this process without compromising scientific validity or operational safety.

---

## 16. GRAVITY — measuring the value of acquired intelligence

A central challenge in studying cognitive development is determining whether a newly acquired mechanism actually makes the system more intelligent.

GRAVITY represents the research direction concerned with measuring the causal value of cognitive inventions and acquisitions.

It is important to distinguish between:

- Possessing knowledge and being able to retrieve it.
- Retrieving knowledge and applying it correctly.
- Solving a memorized problem and generalizing to a new one.
- Improving computational efficiency and improving reasoning capability.
- Acquiring more mechanisms and acquiring genuinely useful mechanisms.
- Performing better on a benchmark and becoming more capable outside that benchmark.

A mechanism should be evaluated through interventions, ablations and appropriate controls.

If REI acquires a new abstraction, we should investigate whether removing that abstraction causally reduces her ability to solve relevant unseen problems.

If a new controller improves performance, we should investigate whether the improvement comes from better cognitive control or from unintended benchmark-specific information.

GRAVITY should help prevent the project from confusing increasing architectural complexity with increasing intelligence.

---

## 17. EDEN — grounded and embodied intelligence

REI should eventually interact with environments in which actions have consequences and observations provide feedback.

EDEN represents the research direction concerned with grounded exploration and learning.

An environment may initially be entirely computational:

- Simulated worlds.
- Games.
- Program synthesis environments.
- Scientific discovery tasks.
- Interactive problem-solving environments.
- Tool-based digital environments.

Later environments may include multimodal perception, spatial reasoning or physical embodiment.

The purpose of EDEN is to investigate how REI develops models of environments, learns from interaction, predicts consequences and acquires transferable capabilities.

Physical embodiment is not a prerequisite for the initial architecture.

However, intelligence should eventually be evaluated beyond static input-output benchmarks.

---

## 18. Persistence, individuality and emergent identity

The original REI vision was not exclusively concerned with constructing a more computationally efficient problem solver.

It also explored whether an artificial intelligence could develop a persistent identity through its experiences and cognitive development.

REI should not be recreated from scratch every time a new conversation begins.

Her cognitive state, memories, acquired knowledge, learned mechanisms and developmental history should provide continuity.

Two initially identical instances of REI exposed to different environments and experiences should potentially develop different knowledge, competencies, associations and behavioral tendencies.

Individuality should emerge from developmental divergence rather than being entirely defined by a static personality prompt.

Potential research directions include:

- Persistent autobiographical memory.
- Continuity of goals and experiences.
- Learned preferences.
- Stable but revisable behavioral tendencies.
- Self-model development.
- Internal models of uncertainty and competence.
- Experience-dependent cognitive organization.
- Developmental divergence between initially identical instances.

### Consciousness

The possibility of emergent consciousness was part of the philosophical motivation behind REI.

However, the project must distinguish philosophical questions from experimentally supported claims.

Persistent memory, self-reference, personality, metacognition and complex behavior do not independently establish subjective experience.

REI should not be described as conscious or sentient without a defensible basis for such a claim.

The immediate scientific objective is to investigate functional properties associated with persistent, adaptive and potentially individuated intelligence.

---

## 19. Computational efficiency as a first-class objective

REI should investigate whether intelligent behavior can be achieved with significantly less computation than conventional general-purpose LLM architectures.

This is not merely an optimization objective.

It is part of the fundamental research hypothesis that specialized, selective and compositional cognition may be more computationally efficient than repeatedly activating a large general-purpose neural network.

Relevant metrics include:

- Intelligence per unit of computation.
- Intelligence per watt.
- Intelligence per byte of memory.
- Energy per successfully completed task.
- Latency.
- Search expansions.
- Cognitive mechanism activations.
- Learning efficiency.
- Transfer efficiency.
- Intelligence per monetary cost.

REI should avoid unnecessary computation through selective activation, procedural reuse, cached knowledge, adaptive reasoning budgets and the acquisition of increasingly effective cognitive mechanisms.

Automata provides an especially valuable test environment because mobile hardware imposes realistic constraints.

However, the independent REI project should not inherit an arbitrary APK size limit or mobile-only architectural restriction.

The core architecture should remain portable, while individual deployments may impose specific resource budgets.

---

## 20. Relationship between REI, EX NIHILO and Automata

These projects must remain conceptually distinct.

### EX NIHILO

EX NIHILO is the broader fundamental research ecosystem.

It investigates foundational problems in computational intelligence, including search, invention, abstraction, representation, learning, metacognition and recursive improvement.

Its experiments may produce mechanisms that REI can acquire or incorporate.

Not every EX NIHILO experiment must become part of REI.

### REI

REI is the independent cognitive architecture that integrates validated mechanisms into a persistent, developing intelligence.

REI is both a research subject and a platform for studying how heterogeneous cognitive mechanisms interact over time.

She must not depend on the existence of the Automata application.

### Automata

Automata is an applied personal intelligence product.

It provides a practical environment for evaluating REI's capabilities in natural language understanding, personal memory, scheduling, planning, information retrieval, background monitoring, tool use and resource-constrained deployment.

Automata may embed a version or distribution of REI.

Its product-specific interfaces, integrations, business logic and mobile UI should remain outside the independent cognitive core.

### REI II

REI II represents the more recent architectural development undertaken within Automata.

It emphasizes structured cognition, compact neural perception, knowledge graphs, adaptive controllers, deterministic tools, procedural acquisition and a small language realization layer.

The standalone REI repository should recover the useful developments of REI II without reducing REI's long-term vision to the requirements of a personal assistant.

REI II is an important implementation lineage, not the complete definition of REI.

---

## 21. Historical experiments and evidence

Several mechanisms investigated in earlier REI and Automata experiments deserve particular attention.

The following figures are historical results recovered from previous project discussions. They must be independently verified against the original repositories, raw experiment outputs and experimental protocols before being presented as established findings.

| Mechanism | Previously reported result |
|---|---|
| MAC/FAC selective activation | Approximately 98.6% fewer activation evaluations, from 361,905 to 5,142 |
| MAC/FAC computational efficiency | Approximately 22% reduction in CPU cost |
| G2 contextual grammar | 108/160 solved versus 70/160 in a synthetic experiment |
| Active semantic memory | Approximately 12–20% lower computational cost |
| SC-1 concept chaining | 15/40 solved versus 11/40 |
| Procedural recall in Automata | Approximately 44.8% reduction in planning search |
| EXT-1 | Approximately 30% lower CPU cost per solution |
| LIQUID CORTEX annotation study | 88.4% all-four-label agreement between independent annotations |

Other relevant research directions include CUMULUS decomposition, OOPS-inspired reuse, Stitch/DreamCoder-inspired abstraction discovery, executable procedural memory, learned grammars and graph-based composition.

### Negative results are equally important

Earlier experiments also exposed significant limitations:

- Graph-based reasoning did not consistently demonstrate broad intelligence improvements.
- Additional memory was not universally beneficial.
- Abstraction mining could produce excessive or unhelpful candidates.
- Synthetic benchmark improvements did not necessarily transfer to human-authored tasks.
- Improved computational efficiency did not necessarily imply improved intelligence.
- Learned linguistic mappings could perform well on familiar examples while failing on unseen paraphrases.
- Benchmark construction and scoring could unintentionally exaggerate capabilities.

In particular, recent REI II planning experiments exposed a substantial gap between learned examples and unseen linguistic formulations.

This should be treated as evidence that robust semantic grounding and compositional generalization remain unsolved research problems.

Do not discard negative results when consolidating the independent repository. They are essential to understanding which approaches deserve further investment.

---

## 22. Scientific methodology

REI must be developed as a serious research project rather than a demonstration designed to appear intelligent.

Every substantial architectural claim should be evaluated through reproducible experiments.

The project should prioritize:

- Frozen evaluation datasets.
- Independent human-authored tasks.
- Held-out domains.
- Unseen paraphrases.
- Compositional generalization.
- Longitudinal learning experiments.
- Adversarial counterexamples.
- Appropriate baselines.
- Component ablations.
- Causal interventions.
- Computational cost measurements.
- Transparent failure reporting.
- Reproducible experiment configurations.
- Independent audits.

A benchmark should not be repeatedly modified to accommodate the system's current behavior without preserving its earlier version.

Training and evaluation data must remain clearly separated.

When evaluating a newly acquired cognitive mechanism, determine whether the mechanism provides a genuine capability or merely exploits regularities in the experimental setup.

### Independent auditing

The existing research workflow uses independent auditing of Claude's implementations and experimental conclusions.

Audits should inspect actual commits, raw outputs, benchmark construction, statistical calculations, controls and implementation details.

The project should preserve this workflow.

An experiment is not considered independently verified merely because its implementation agent reports that it succeeded.

---

## 23. What success would look like

REI's development should be evaluated across progressively more demanding capabilities.

### Stage I — Independent cognition

REI can perceive structured problems, retrieve relevant knowledge, reason, construct conclusions and communicate them without depending on an external general-purpose LLM.

### Stage II — Robust generalization

REI can handle unfamiliar formulations, novel combinations of known concepts and held-out problem instances without requiring a new hardcoded rule for every case.

### Stage III — Experience-dependent competence

REI demonstrably improves through experience, acquiring reusable procedures and solving related future problems more efficiently or reliably.

### Stage IV — Cumulative abstraction

REI acquires mechanisms that compose into higher-level capabilities and produce measurable improvements across previously unseen problems.

### Stage V — Adaptive metacognition

REI develops an operationally useful model of her own capabilities and learns to select, allocate and improve cognitive strategies.

### Stage VI — Grounded developmental intelligence

REI learns through persistent interaction with environments, develops increasingly sophisticated world models and demonstrates meaningful transfer across domains.

### Stage VII — Recursive cognitive development

REI participates in the discovery, evaluation and improvement of her own cognitive mechanisms under scientifically rigorous and operationally bounded conditions.

These stages are research objectives, not claims about existing capabilities or guaranteed milestones.

---

## 24. Immediate instructions for establishing the standalone repository

The independent repository must begin by consolidating existing research rather than blindly rewriting the architecture from scratch.

### First: recover the existing intellectual and technical history

Inspect both EX NIHILO and Automata, including relevant branches, historical commits, experiment directories, research documents, benchmark outputs and architecture specifications.

Identify:

- Mechanisms already implemented.
- Mechanisms independently validated.
- Mechanisms partially implemented.
- Failed or abandoned approaches.
- Experimental prototypes.
- Unimplemented architectural proposals.
- Dependencies on product-specific Automata functionality.
- Dependencies on external language models.
- Contradictions between older and newer design documents.

Pay particular attention to the original REI experiments and the recent REI II implementation lineage.

Recover the exact definitions and historical roles of named EX NIHILO systems, including PULSAR, QUASAR and EVENT HORIZON, rather than inventing new meanings for them.

### Second: produce a capability and provenance inventory

For every candidate mechanism, document:

- Original repository and commit.
- Original research motivation.
- Implementation location.
- Current functionality.
- Dependencies.
- Experimental evidence.
- Known limitations.
- Whether it has been independently audited.
- Whether it should be ported, redesigned, retained as an experiment or excluded.

Preserve attribution and licensing requirements.

### Third: establish the independent architecture

Separate REI's cognitive core from:

- Automata's Android UI.
- Product-specific integrations.
- Subscription and monetization logic.
- Mobile application lifecycle requirements.
- EX NIHILO's unrelated experimental infrastructure.

Do not eliminate useful research mechanisms merely because they originated in an application-specific environment.

Establish clean interfaces through which Automata and future applications can use REI.

### Fourth: establish a reproducible baseline

Before introducing major architectural changes, create a reproducible baseline that captures REI's actual current capabilities.

Include semantic grounding, memory retrieval, reasoning, planning, procedural acquisition, conversation, generalization and computational efficiency where implementations exist.

Preserve existing benchmarks and document their limitations.

### Fifth: identify the most fundamental bottlenecks

Prioritize limitations that prevent genuine cognitive development.

Current candidates include:

- Robust semantic grounding.
- Unseen linguistic generalization.
- Compositional representations.
- Selective retrieval.
- Cross-domain procedural transfer.
- Verification of acquired abstractions.
- Adaptive cognitive control.
- Integration of heterogeneous reasoning mechanisms.

Do not prioritize architectural novelty for its own sake.

---

## 25. Suggested repository organization

The following structure is illustrative and should be revised after inspecting the actual codebases.

```text
rei/
├── core/
│   ├── representations/
│   ├── working_memory/
│   ├── cognition/
│   └── runtime/
├── perception/
│   ├── language/
│   ├── vision/
│   └── grounding/
├── memory/
│   ├── semantic/
│   ├── episodic/
│   ├── procedural/
│   └── autobiographical/
├── reasoning/
│   ├── symbolic/
│   ├── probabilistic/
│   ├── causal/
│   ├── analogical/
│   └── compositional/
├── control/
│   ├── attention/
│   ├── retrieval/
│   └── metacognition/
├── learning/
│   ├── acquisition/
│   ├── abstraction/
│   ├── consolidation/
│   └── adaptation/
├── expression/
├── planning/
├── verification/
├── environments/
├── interfaces/
├── experiments/
├── benchmarks/
├── tests/
└── docs/
    ├── VISION.md
    ├── ARCHITECTURE.md
    ├── RESEARCH_QUESTIONS.md
    ├── PROVENANCE.md
    ├── EVIDENCE.md
    ├── LIMITATIONS.md
    └── ROADMAP.md
```

Named research systems should not automatically become software packages.

Their conceptual roles and actual implementation boundaries should determine the final organization.

Avoid creating dozens of empty modules simply to make the architecture appear comprehensive.

---

## 26. Non-negotiable design principles

1. REI must possess an independent cognitive core.
2. Autoregressive language generation must not be the mandatory substrate of cognition.
3. Neural and symbolic mechanisms should be capable of meaningful composition.
4. Knowledge should be grounded, retrievable, revisable and usable.
5. Experience should be capable of producing reusable competence.
6. Cognitive mechanisms should be selected adaptively rather than activated indiscriminately.
7. Computational efficiency should be evaluated alongside capability.
8. External LLMs must not conceal weaknesses in REI's own intelligence.
9. Generalization must be distinguished from memorization.
10. Acquired capabilities must be independently verifiable.
11. Recursive improvement must be bounded, auditable and reversible.
12. Persistent identity must be grounded in developmental continuity, not merely a personality prompt.
13. Negative results must be preserved.
14. REI must remain independent of any individual product.
15. Architectural claims must never exceed the available experimental evidence.

---

## 27. The ultimate vision

The ultimate ambition is not simply to construct a smaller language model, a faster assistant or a more sophisticated agent.

It is to investigate whether artificial intelligence can be organized as a persistent, heterogeneous and developmentally evolving cognitive system.

An intelligence that can acquire knowledge without necessarily retraining its entire architecture.

An intelligence that can turn experience into executable competence.

An intelligence that can discover and compose new abstractions.

An intelligence that can choose how to reason rather than relying on a single universal inference mechanism.

An intelligence that can develop an increasingly useful understanding of its environment and its own capabilities.

An intelligence whose language faculties express its cognition rather than constitute the entirety of it.

An intelligence whose development continues beyond its initial training.

REI should begin with a modest, scientifically defensible cognitive architecture and grow through verified discoveries.

The objective is not to simulate the appearance of an intelligent organism.

It is to investigate the computational principles through which something increasingly resembling one could emerge.

**REI should not merely know more tomorrow than she knows today. She should become more capable of knowing, learning and reasoning tomorrow than she is today.**
