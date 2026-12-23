# REI beyond enumeration: an architecture study for a compact, CPU-only, multimodal organism

2026-12-06. Branch `explore/architecture-study` (from `main` at 8d13f63). Assessment, a blueprint and two small
prototypes. **Nothing here touches `lineage/rei`, `explore/invention-engine`, EXT-1, the factorial F1 or REI-A/REI-B.**
All prototype material is generated development material; no Rule et al. task (development or evaluation) was read.
Every citation was checked on its arXiv, publisher or university page on 2026-12-06 (section 13).

The task: assess how REI could approach or exceed small language models (about 0.5–3B parameters) on selected
reasoning, learning, language-comprehension and tool-use tasks **without being a language model**, on CPU, in a
provisional 512 MB runtime. SLMs are competitors, not the blueprint.

---

## 0. Summary

1. **The enumerator is a strong baseline at small depth and the bottleneck beyond it.**
   - In prototype P1 (section 9), REI's own typed bottom-up enumerator with observational equivalence (OE) beat a
     beam search driven by a policy learned from REI's dreams: 54 against 33 of 72 in-distribution tasks at 100k
     executions.
   - No search arm found a solution of more than 5 operators within 100k executions: the enumerator 4, the
     reweighted enumerator 5.
   - Learned guidance placed *inside* the enumerator (P1b) kept every solve and cut executions by a paired geometric
     mean of 1.7×. That is a constant factor; it does not change the exponential wall.
   - The beam's longer finds (up to 16 operators) were long equivalents of targets that the enumerator solved in 3–4
     operators, with one exception.
   - Human-authored tasks and SLM-level competence need programs of tens of operators, with state, data structures
     and loops. Neither of the two kinds of guidance tested gets there.
2. **What must change is the centre of cognition, not the evidence machinery.**
   - REI today is "enumerate over a fixed operator list, then test". The proposal is to make it **"conjecture, then
     verify"**.
     - It works on a richer typed value language (tuples, records, sets, graphs, grids, events, finite
       distributions; closures; bounded recursion).
     - It runs over a workspace of goals and partial programs with holes.
     - Many sparse, specialised proposers compete: library retrieval, deduction and witnesses, analogy and
       anti-unification, a learned policy, language hints, a predictive world model.
     - Their budget is allocated by a meta-controller learned from REI's own outcomes.
     - The complete OE enumerator stays as a fallback, under bias-optimal time sharing, so nothing the old system
       could find is lost.
   - The trusted evaluator, typed bounded JSON programs, provenance, lineage, PULSAR, the capability registry and the
     evidence rules all survive.
3. **The language faculty translates; it never reasons.**
   - Comprehension maps English to concept programs (specifications or hints); the reasoning engine solves; the
     evaluator verifies; production verbalises.
   - P2 (section 9) shows the mechanism on a toy fragment. REI learns words for its own operators from (instruction,
     examples) pairs, finding each meaning with its own search, and then understands unseen *combinations* of words
     with no examples at all.
   - From 200 pairs it decodes 62 % of instructions that combine operations never seen together, against 72 % when
     told the programs and 4 % by memorisation (three judging seeds).
   - It is a mechanism test only: 48 word types written by us. Broad English is where SLMs are strongest. The
     realistic target is controlled, domain-grounded English first (section 4.7).
4. **Where REI can plausibly beat named SLMs, and where it cannot soon.**
   - **Plausible:** exact induction tasks (list functions, grid puzzles, structured arithmetic with tools,
     instruction-to-program on its own domains), verified answers, sample efficiency on new rules, footprint
     (hundreds of MB rather than GB), auditability and improvement with experience.
   - **Not soon:** open-domain question answering, broad English, world knowledge.
   - Milestones in section 8 name the competitor and threshold for each (Qwen2.5-0.5B/1.5B, Llama 3.2 1B, SmolLM2
     360M/1.7B, Gemma 3 1B, BitNet b1.58 2B4T; TRM as the compact non-LLM reference on ARC), each with a kill
     criterion.
5. **A defect found in passing** (Appendix A): REI's forward enumerator never builds an operator call whose **last
   argument is the bare input**. This holds in `search.py`, which is pinned, and in `guidance.py`'s
   `ContextualEnumerator`, so the typed and `contextual-v1` peers inherit it.
   - `concat(sort x, x)` is unreachable without `flatten` and `pair`; with them it is found only as a size-5 detour
     after 28× the candidates.
   - It bears on F1 and EXT-1 baselines and needs a decision by the people running them. Nothing pinned was changed.

---

## 1. Starting point (facts from the repository)
- **Medium.** Bounded JSON programs over a typed substrate.
  - The base `cosmos.OPS` has 28 operators.
  - Substrate levels A1–A3 add `d_` structure, number and logic operators; HO adds `h_map` and `h_filter`; folds
    (`e_fold0`, `e_scan0`, `e_reduce`) come on the invention-engine branch, as do first-class programs (`pg_`).
  - Execution is fuelled (256 nodes per evaluation), size- and depth-bounded, with a trusted evaluator.
- **Reasoning.** All peers share one evaluator:
  - typed bottom-up enumeration with OE (`search.py`, pinned);
  - typed, fold and backward peers with witnesses;
  - anti-unification;
  - acquisition procedures as programs;
  - a contextual-grammar prior (G2, peer `contextual-v1`), plus Stitch and OOPS in construction (section 59 of
    `docs/INVENTION_ENGINE.md`).
- **Measured competence:**
  - Rule et al.'s 50 development list functions: 15–17 hidden-valid at 10 s (INVENTION_ENGINE 37.1, 39, 45).
  - Within-generator guidance: G0 76 → G2 106 of 160 (52.2).
  - Transfer to Rule et al.: G0 16, G2 14 of 50, neutral to harmful (52.4).
  - Popper with our encoding: 3 of 50 (38.1).
- **Size.** REI's checkpoint 11 is 422.6 KB as saved and 20.5 KB xz-compressed (main 8d13f63). Footprint is not
  the constraint; capability is.
- **Expressiveness limits** (INVENTION_ENGINE 57):
  - scalar fold accumulators;
  - no tuples, sets or graphs as values;
  - no general bounded recursion and no closures;
  - monomorphic conditionals;
  - arity at most 3.
- **No world.** No world, observation store, planner or perception (EDEN_READINESS); SPECTRUM is a design only.
- **Lessons that constrain any redesign** (CLAUDE.md):
  - compare against strong baselines;
  - knowledge has a branching cost;
  - never let a wall-clock budget define a search space;
  - measure headroom before a value-added test;
  - test deployment layers against known-good knowledge.

## 2. Diagnosis: five bottlenecks, with evidence
| # | bottleneck | evidence | consequence |
|---|---|---|---|
| B1 | **Expressiveness** of the value and program language | INVENTION_ENGINE 57: Kadane, longest increasing subsequence, graph traversal and induction cannot be written | Some targets are unreachable at any budget. A substrate change, not a lesson |
| B2 | **Search depth** | P1: no arm finds more than 5 operators within 100k executions; PULSAR's ×4.62 enumeration speed "completes no extra level"; REACH-0's budget cut comes from *moves* (abstractions), not speed | Speed and local guidance give constant factors; depth needs larger steps: abstractions, decomposition, deduction, sketches |
| B3 | **Relevance and transfer** of learned guidance | 52.4: G2's prior is the generator's; G3 chose harmful priors with confidence; IE-2: 25 of 27 misses lost at recognition | Learned components must be conditioned on *when they apply*, must abstain, and must be trained on varied experience |
| B4 | **No perception, world or language interface** | EDEN audit; SPECTRUM unbuilt; LOGOS unscheduled | No route to multimodal or linguistic competence in the current loop |
| B5 | **Branching cost of knowledge** | H28 (every seed worse than empty), HD1 | Growth must come with access policies (sparse activation), or more knowledge makes REI slower |

**Verdict on the substrate.** In the brief's sense, the current enumerative substrate *is* the bottleneck, in two
parts: the value and program language (B1) and the enumerate-then-test control structure (B2, B5). The trusted
evaluator, typed bounded programs, OE and the evidence infrastructure are not bottlenecks and should be kept. The
proposal below replaces enumeration *as the centre*; it does not delete it.

## 3. Design constraints (fixed before the blueprint)
1. **No foundation model reasons for REI.** Learned components are allowed when grown from REI's own experience, or
   when they are transferred and labelled `transferred` with Frank's explicit OK.
2. **Not a generic LLM or SLM.** No next-token predictor over open text at REI's core. Neural parts are small,
   specialised and replaceable live, and each must beat a non-neural control at matched cost (52's rule).
3. **Verification first.** Every answer REI claims is checked by the trusted evaluator against what it can access.
   Unverifiable outputs (free English, for instance) are labelled as such.
4. **CPU only.** A provisional 512 MB runtime target: the whole organism including working memory. It is not met at
   the cost of usefulness (section 7).
5. **Sparse activation.** Per task only a few proposers and a small slice of knowledge are active (B5).
6. **Budgets separate from semantics.** Search spaces are sized by counts, never by wall clock (54, PULSAR §1).
7. **Everything replaceable, with provenance** (taught, transferred, acquired), and default-off changes
   reproducing old state hashes.

## 4. Blueprint
```
                 ┌───────────────────────── LOGOS (language faculty) ─────────────────────────┐
 English ──────► │ parser: grounded lexicon + construction grammar → concept program / spec   │──► goals, hints
 English ◄────── │ generator: concept program → words (inverse grammar)                       │◄── results, proofs
                 └────────────────────────────────────────────────────────────────────────────┘
 sensors ──► PERCEPTION (object-centric scenes; tiny JEPA encoders) ──► concept store ◄──► WORLD MODEL
                                                                        (typed graph +     (latent predictor +
                                                                         HD vectors)        causal programs)
                 ┌──────────────────────── REASONING WORKSPACE (blackboard) ──────────────────┐
                 │ goals: specs, examples, constraints, partial programs with holes            │
                 │ proposers (sparse): retrieve | deduce/witness | analogise | policy | language│
                 │                     | world-model rollout | rewrite (e-graph) | ENUMERATE   │
                 │ meta-controller: contextual bandit + OOPS time share (learned from outcomes)│
                 └────────────── every candidate ──► TRUSTED EVALUATOR (typed, fuelled) ───────┘
 SLEEP: abstraction (Stitch, anti-unification) · dream training of proposers · concept refinement by counterexamples
        · consolidation and forgetting with access policies · curiosity from prediction error and compression progress
```

### 4.1 Representation core: a typed concept language (B1, item 6)
- **Values.**
  - Existing: numbers, text, lists, records.
  - New:
    - **tuples**;
    - **sets** and **multisets**;
    - **graphs** (nodes, edges, labels);
    - **grids** (2-D arrays with colours or numbers);
    - **events** (time, actor, action, arguments, outcome);
    - **finite distributions** (support with weights), for uncertainty.
  - All bounded as today: sizes, depth, numeric range.
- **Programs.** A typed λ-calculus over those values. Programs remain JSON. It has:
  - `let`;
  - closures (higher-order bodies that capture variables);
  - folds with **structured accumulators** (a tuple state makes Kadane and LIS writable);
  - **bounded general recursion** (fuel-metered, like today's evaluation);
  - polymorphic conditionals;
  - first-class programs (`pg_`, kept).
- **Concepts.** A concept is a record:
  - an id;
  - a type signature;
  - one or more defining programs;
  - positive examples and counterexamples;
  - an applicability test (a program over task features);
  - a hyperdimensional vector (section 4.2);
  - provenance;
  - usage statistics: calls, successes, cost saved.

  Relations are binary predicates, events are typed records, and causal claims are intervention programs
  (section 4.3).
- **Uncertainty.** Hypotheses are kept as weighted sets of programs: a version space under an MDL prior, as Bayesian
  program learning does. Confidence is calibrated against held-out checks that REI can access, never against
  evaluation material.
- **Established:** typed λ-calculi with bounded evaluation, folds and version spaces (FlashMeta, DreamCoder).
  **Speculative:** that one concept record unifies perception, language and mathematics usefully at REI's scale.

### 4.2 Multimodal conceptual representations (item 1)
- **Shared identity, not a shared embedding space.**
  - A concept such as "largest" has a program (`d_max`), words ("largest", "maximum"), a visual operator on grids
    (the biggest object), and examples in each modality.
  - The concept id links them; nothing forces a single continuous space.
- **Hyperdimensional (HD) vectors as the associative index.**
  - Each concept, value type and role has a random 4,096-bit vector.
  - Structured items are **bound** (XOR) and **bundled** (majority), as in Kanerva's hyperdimensional computing,
    Plate's holographic reduced representations and the VSA surveys of Kleyko et al.
  - A task's features (types, sizes, input-output relations, words) bundle into a query vector.
  - Analogical retrieval of concepts and past episodes is a Hamming nearest-neighbour search: 512 bytes per item,
    about 10⁸ bit operations for 100k items.
  - This is the gate for sparse activation (4.5), and it replaces "load every library entry into the enumerator",
    which H28 showed is harmful.
- **Mathematical knowledge** is programs plus certified laws (Cosmos's mined laws as rewrite rules), kept in an
  e-graph for equality reasoning (egg). That extends anti-unification and OB2's laws from filters to a reasoning
  substrate.
- **Sensorimotor knowledge** is event records and action programs from EDEN, once it exists.
- **Established:** HD binding and bundling, e-graphs. **Speculative:** that HD retrieval ranks *useful* concepts
  better than G2 or G3 did. It must pass the same transfer test (52.4) before adoption.

### 4.3 Learned world models and predictive latent representations (item 2)
LeCun's position paper proposes a configurable agent:
- a world model trained by joint-embedding prediction (JEPA), which predicts representations rather than pixels;
- planning by optimising actions against a cost in that latent space.

I-JEPA learns image representations by predicting the representations of masked target blocks. V-JEPA does the same
for video, trained on 2 million videos. V-JEPA 2 is pretrained on over a million hours of video; its action-
conditioned variant, V-JEPA 2-AC, is post-trained on less than 62 hours of robot video and is used to plan robot
actions towards image goals.

**What transfers to REI and what does not:**
- **Does not transfer:** the scale. V-JEPA 2's encoders run from 300 million to over 1 billion parameters.
- **Transfers:** the *objective* (predict in representation space, not in raw observations) and the *use*
  (prediction error as a learning signal; latent rollouts for planning).
- **Proposal, two levels:**
  1. **JEPA-lite perception** for EDEN's grid and sensor worlds.
     - A context encoder and a target encoder (an exponential moving average) of about 1–5M parameters each, int8 at
       inference.
     - A predictor maps (context representation, action, mask position) to the target representation.
     - It is trained on REI's own sensory stream, with variance and covariance regularisation against collapse.
     - **Outputs:** an object-centric slot set (Slot Attention is the established route) and a surprise signal.
  2. **Causal programs.** From object-level events, REI synthesises symbolic transition rules as programs:
     "when object A touches B, B's colour becomes A's", with intervention semantics (do-operations in the
     simulator). AutumnSynth (POPL 2023) synthesises such causal reactive programs without any neural model; EMPA
     (Tsividis et al.) learns theory-based models of Atari-style games with human-like learning efficiency.
  - **The latent model proposes and the program model explains.** Where they disagree, the region becomes a
    curiosity target: compression progress, Cosmos's drive.
- **Planning:** short horizons by rolling out causal programs (exact, verifiable). The latent model is a heuristic
  only, used where no program explains the dynamics yet.
- **Established:** JEPA objectives; object-centric slots; program synthesis of world models (AutumnSynth, EMPA).
  **Speculative:** that a few-MB JEPA trained on REI's own stream yields slots good enough for synthesis. This is
  untested at this scale here and is milestone M3.
- **Explicitly not adopted:** WorldCoder-style world models written by an LLM (constraint 1).

### 4.4 Hybrid neural-symbolic reasoning without a foundation model (items 3 and 5)
**The workspace.** The reasoning workspace is a blackboard of goals. A goal is:
- a specification: input-output examples, a type, constraints, optionally a natural-language hint already parsed;
- a partial program with typed holes;
- a budget.

It is Soar's architecture recast for program synthesis:
- an impasse (no proposer succeeds) creates a **subgoal**;
- a solved subgoal is **chunked** into a library entry and into training data for the proposers.

**Proposers.** Each is a separate module with a contract (input goal, output candidate fills or decompositions,
cost):

| proposer | mechanism | status in REI |
|---|---|---|
| retrieve | HD nearest neighbours over concepts and past episodes, then specialise | new (4.2) |
| deduce | inverse semantics and witness functions (FlashMeta), backward search with witnesses | exists (`backward.py`, PROP) |
| decompose | intermediate-value subgoals (execution-guided synthesis, as in Ellis et al.'s REPL work) | new |
| analogise | anti-unification of the goal with solved goals; fill the differences | exists (44) |
| policy | small learned network proposing the next operator given goal and partial program (CrossBeam, LambdaBeam), trained on dreams | prototype P1 (negative as a replacement, section 9) |
| rewrite | e-graph saturation with certified laws | partly exists (OB2 laws, transformations) |
| language | parsed instruction to sketch or priors | prototype P2 |
| world-model | rollouts of causal programs and latent predictions | new (4.3) |
| enumerate | typed bottom-up OE, complete, with value reweighting (P1b) | exists; demoted to fallback |

**Meta-controller.**
- A contextual bandit chooses which proposers run on a goal, using task features and the HD query vector, with
  rewards from REI's own outcomes (solved, cost).
- Under it, an **OOPS time share** (Schmidhuber 2004) guarantees each proposer, enumeration included, a fixed
  fraction of every budget doubling. So the system is never worse than a constant factor times its best single
  proposer.
- This is the mechanism P1's data support: the beam policy solves its tasks with a median of 46 executions against
  the enumerator's 2,753, but misses many. A time share keeps both strengths (PORT in section 9).
- **Established:** blackboards, Soar's impasse and chunking cycle, OOPS, bandits, CrossBeam-style policies.
  **Speculative:** that a learned meta-controller beats a fixed time share on unfamiliar material. That is REI-B's
  question, and it belongs to scoreboard 2.

### 4.5 Sparse, selective activation (item 4)
- **Routing, not loading.**
  - For each goal, the HD query selects at most k proposers and at most m concepts (for example 3 and 32) to place
    into the enumerator's and policy's vocabularies.
  - The rest of memory stays inactive. This answers B5 directly, and it is a *symbolic* mixture of experts: the
    gating idea of sparsely gated MoE and Switch Transformers, without their dense experts.
- **Access policies are learned and audited.** They are programs (like the acquisition procedures in 48–53),
  selected on REI's own validation splits, with an exploration floor (52.1's rule: nothing becomes unreachable).
- **Neural parts are small and quantised.** Ternary or int8 weights; BitNet b1.58 shows ternary weights work at 2B
  scale with 0.4 GB non-embedding memory and 29 ms per token on CPU. REI's networks are about 1000× smaller.

### 4.6 How REI acquires and extends representations through experience (item 7)
1. **Wake:** solve goals; record the attempt traces (partial fits, which proposer contributed, cost).
2. **Sleep: abstraction.** Stitch over solved programs; anti-unification over laws and rewrites; chunked subgoals.
   This is the DreamCoder cycle with Stitch's compressor, which is "3-4 orders of magnitude faster and uses 2 orders
   of magnitude less memory" than DreamCoder's.
3. **Sleep: dreams.** Sample programs from the current library, run them on generated inputs, and train the
   proposers on the hindsight-relabelled pairs. P1's 4,000 dreams took 88 CPU s; the logistic fit took 10 s.
4. **Concept refinement.** Over-general concepts (anti-unification's `V0(V0(V1 X)) → V1 X`, section 57) are split by
   counterexamples into categories such as involutions and idempotents, with an applicability test.
5. **Representation extension (B1 from inside).** When failures cluster (partial fits that fail for the same
   structural reason), REI proposes a new value type or operator *as a program* in the extended language: a tuple
   accumulator, a graph view.
   - It is validated on held-out goals, as REACH-0 did for codings.
   - This is "demand-driven invention" from the HANDOFF plan, made concrete.
6. **Perceptual learning:** the JEPA-lite objective on the sensory stream, continual, with replay from episodic
   memory.
7. **Forgetting and consolidation:** usage statistics plus GRAVITY-style value estimates decide what stays
   addressable. Archived entries keep their provenance.

### 4.7 LOGOS: a language faculty that translates, never reasons (item 8)
- **Contract.**
  - Comprehension maps an utterance to a *concept program or specification* with a confidence, or to a parse
    failure.
  - Production maps a concept program to words.
  - The parser never solves: if an instruction underdetermines the program, the parse is a *sketch* plus priors,
    and the reasoning workspace completes it.
- **Mechanism, in stages (established techniques):**
  1. **Grounded lexicon by cross-situational learning** (Siskind 1996). Each meaning comes from REI's own search
     over the paired examples; P2 is this stage.
  2. **Lexical induction for a categorial grammar**, mapping sentences to logical forms (Zettlemoyer & Collins
     2005; Kwiatkowski et al. 2010). Its developmental version (Abend et al. 2017) learns from utterances paired
     with *sets* of candidate meanings, which is exactly what REI's search supplies.
  3. **Interactive learning** from a teacher who uses the system: SHRDLURN; "naturalizing a programming language",
     where users define new phrases in terms of old ones (Wang et al. 2016, 2017). This is WORMHOLE's lesson
     interface (57).
  4. **Construction-grammar comprehension inside a cognitive architecture,** as Lucia does in Soar (Lindes 2022).
     Rosie learns games and puzzles from situated instruction: 11 tasks in Kirk & Laird 2014.
- **Honest limit.** Broad English competence needs broad exposure. The field's "developmentally plausible" language
  model budgets are 10M and 100M words (BabyLM Strict-Small and Strict).
  - A count-based grammar and lexicon induced by REI from such a corpus would be a new research result, not
    engineering.
  - The realistic path: controlled, domain-grounded English (instructions and questions about REI's domains), then
    broadening through teaching and grounded interaction.
  - A transferred lexical resource (a dictionary or a treebank grammar) may be imported, labelled `transferred`,
    with Frank's OK.
  - An external LLM is never consulted at runtime.
- **What "not reasoning" buys:**
  - errors are localisable (a parse versus a solve);
  - answers are verified;
  - REI's competence in language-posed problems is bounded by its reasoning, not by fluency.
  - The price is coverage.

### 4.8 Tool use
- Tools are typed operators with contracts in the capability registry (EX-0). External tools such as a calculator,
  SQL, files or the web run outside evolutionary control (AGENTS rule).
- REI chooses a tool as it chooses any proposer. A tool's outputs are values the evaluator checks for type and
  bounds; their truth is labelled as the tool's.

## 5. What survives and what is redesigned (item 9)
| mechanism | verdict | role in the blueprint |
|---|---|---|
| trusted evaluator, fuel, bounds (`cosmos.execute`) | **survives**, extended to new value types | the verifier for everything |
| bounded JSON programs | **survive** as the intermediate representation | concept definitions, sketches |
| observational equivalence | **survives**, generalised to e-graph classes | dedupe in every proposer |
| `search.Enumerator` (pinned) | **survives frozen**; a new module adds the missing last-slot input (Appendix A) and value reweighting (P1b) | the complete fallback inside the OOPS share |
| typed, folds, backward with witnesses | **survive** as proposers | deduce and decompose |
| anti-unification (44) | **survives** | analogise; concept refinement |
| Stitch in construction (59) | **survives** | sleep abstraction |
| contextual grammar G2 | **survives** as a gated prior inside proposers | applied only where the applicability test passes (52.4) |
| G3 selector | **stays optional and off** (Astra's correction, 55) | input to the meta-controller's features, not a default |
| acquisition procedures (48–54) | **survive** as the language of access and sleep policies | meta-level programs REI-B can modify |
| `pg_` first-class programs | **survive** | transformations, concepts over programs |
| lineage, checkpoints, migrations, provenance | **survive unchanged** | identity of the organism |
| PULSAR profiles, capability registry, graph | **survive** | provenance and reuse |
| Cosmos (purpose-free exploration, laws) | **survives** as the dream and curiosity source | sleep |
| Genesis loop "enumerate then learn macros" | **redesigned** into wake/sleep around the workspace | — |
| value language (no tuples, sets, graphs, closures, recursion) | **redesigned** (4.1) | B1 |
| unconditional library loading | **redesigned** into routed access (4.5) | B5 |

## 6. Concrete algorithms
**A1. Conjecture-and-verify with an OOPS time share** (per goal g, total budget B in executions):
```
phase t = 0, 1, 2, ...: budget b_t = b_0 * 2^t until B
  shares s_i = max(floor, bandit_i(features(g)))      # floor > 0 for ENUMERATE and every proposer
  for each proposer i in order of s_i: run i on g for s_i * b_t executions (resumable state)
    each candidate -> evaluator on visible examples; fits -> validate on REI-accessible held-out cases
    a decomposition -> push subgoals with their own A1 (budget charged to g)
  on success: chunk (program, subgoal tree) -> library candidates; (goal, proposer, cost) -> bandit and policy data
```
Guarantee: with a floor share f for enumeration, REI-v2 solves anything REI-v1 solves within a cost at most 1/f
times larger, plus overhead. P1's PORT is the two-proposer case.

**A2. Value reweighting inside OE enumeration** (P1b, BUSTLE's idea in REI's enumerator):
- When a candidate produces a *new* behaviour v, compute its property signature against the target.
- The classifier p(v ∈ solution) places v at level ℓ + δ, with δ = 0 if p ≥ 0.3, 1 if p ≥ 0.05, else 2.
- Nothing is pruned, so completeness holds.
- Classifier cost is paid once per new behaviour, not per candidate. P1b: 193 against 181 CPU s.

**A3. HD concept memory:**
```
vec(role:filler pairs) = majority( role_i XOR filler_i )
query(goal) = majority( vec(type sig), vec(io relations), vec(words) )
retrieve: top-m concepts by Hamming distance; specialise each by anti-unification against g's examples
```

**A4. JEPA-lite** for grid worlds (per frame pair (s, a, s′)):
```
z_ctx = E_θ(mask(s)); z_tgt = sg(E_ξ(s′)) on target blocks; ẑ = P_φ(z_ctx, a, pos)
loss = |ẑ − z_tgt|² + λ·VICReg(z_ctx); ξ ← τξ + (1−τ)θ
slots = SlotAttention(E_θ(s)); events = diff(slots_t, slots_{t+1}) → causal-program synthesis (A6)
```

**A5. Grounded lexicon** (P2, Siskind's cross-situational learning with IBM-Model-1 EM):
```
for (utterance u, examples X): M(u) = {programs ≤ L steps fitting X, ≤ shortest + slack}   # REI's search
EM: posterior over m ∈ M(u) ∝ P(m-primitives | words) · P(words | m-primitives ∪ NULL) · prior(|m|)
    update t(primitive | word), s(word | primitive) from posterior-weighted alignments
order: per word, count when "swap at this word" explains the aligned order and monotone order does not
decode(u'): argmax over programs of the same score, constrained by the learned order; produce: inverse
```
Stage 2 replaces the monotone-or-swap order space with CCG lexical items (Kwiatkowski et al.), learned the same way
from candidate-meaning sets.

**A6. Concept refinement by counterexamples:**
- Given an over-general schema S (from anti-unification), collect its instances that fail validation.
- Synthesise an applicability predicate π over the instantiated holes (for example "V0 is an involution": V0∘V0 =
  id on probes) with the same synthesis machinery.
- Adopt S ∧ π only if it holds on held-out instances.

**A7. Sleep:**
- Stitch over the episode programs; HD vectors for new abstractions;
- dream generation with the new library; refit the proposer and value classifiers;
- re-estimate access-policy statistics; archive entries whose estimated value is below their branching cost.

## 7. Resource estimates (item 10)
Estimates unless marked measured. KB = 1000 bytes.

| component | size (estimate) | basis |
|---|---|---|
| kernel, evaluator, proposers (code) | 10–20 MB | Python today; a native kernel later |
| concept store: 100k concepts × (program ~200 B + HD vector 512 B + metadata ~300 B) | ~100 MB | 4.1, 4.2 |
| library of abstractions: 10k × ~500 B | ~5 MB | Stitch output sizes |
| episodic memory: 1M episodes × ~100 B, compressed | ~100 MB | REI's episode records are ~100 B scale |
| lexicon and grammar: 50k lexical entries × ~200 B | ~10 MB | 4.7 |
| learned proposers: policy plus value classifier, 1–5M parameters int8 | 1–5 MB | P1's logistic model had 3,915 weights (measured) |
| JEPA-lite encoders and predictor, 2–10M parameters int8 | 2–10 MB | 4.3 |
| search working memory: OE tables, e-graph, workspace (capped) | 100–250 MB | dominant term; cap set by count, not time |
| **total** | **~330–500 MB** | fits 512 MB only with capped search memory |

**CPU:**
- **Execution, measured.** 11,760 candidates per CPU s in Python on this machine (INVENTION_ENGINE 53.1). P1's
  enumerator ran at 0.047 CPU s per 1,000 executions, about 21,000 per s, with PULSAR fast paths on simpler
  operators.
  - A native evaluator is the obvious multiplier (`exnihilo/native.py`, `wasm.py` exist as starting points). A
    50–200× speed-up for a compiled interpreter over CPython is an estimate, not measured here.
- **Learned scoring must be amortised.** P1's beam scored every action before execution and cost 0.35 CPU s per
  1,000 executions, 7× the enumerator. P1b's value classifier scored only new behaviours and cost +7 % CPU.
  - **Design rule:** call learned models per *goal* or per *new behaviour*, never per candidate.
- **SLM reference costs (verified):** in the BitNet b1.58 2B4T report's CPU table,
  - BitNet 2B: 0.4 GB non-embedding memory, 29 ms per token;
  - Llama 3.2 1B: 2 GB, 48 ms; Gemma-3 1B: 1.4 GB, 41 ms; Qwen2.5 1.5B: 2.6 GB, 65 ms;
    SmolLM2 1.7B: 3.2 GB, 67 ms.

  A 300-token chain-of-thought answer therefore costs about 9–20 CPU s, before any tool calls. **Matched-compute
  comparisons give REI the same CPU seconds per task:** about 10⁵ Python executions today, about 10⁷ native.
- **Training on CPU (estimate):**
  - Dreams and logistic proposers: minutes (P1: 98 CPU s measured).
  - A 5M-parameter JEPA-lite on 10⁶ small frames: about 3·10¹⁴ FLOPs, roughly a day on this 20-thread CPU at a few
    tens of GFLOP/s effective (an estimate). Feasible locally; no GPU needed for this scale.

## 8. Falsifiable milestones, with named SLM comparisons
Rules for every milestone:
- material independently authored and unseen by the system;
- matched CPU per task;
- SLMs run locally with the same tool loop and attempt limits (downloads need Frank's OK);
- a result below the kill line stops that line of work rather than extending it (Astra's commercial gate, 58).
SLM numbers quoted are those reported by the model authors (section 13), not our runs.

| # | milestone | material | competitor(s) | pass | kill |
|---|---|---|---|---|---|
| M0 | Substrate v2 expressiveness | the 57 list (Kadane, LIS, BFS, induction as bounded checks) plus 30 fresh programs written by someone outside the project | REI-v1 | all writable and executable by the evaluator; default-off state hash unchanged | any requires unbounded evaluation |
| M1 | Conjecture-and-verify core | fresh independently authored list and grid PBE tasks (not Rule et al.'s evaluation tasks) | REI-v1's best F1 configuration; Qwen2.5-0.5B and 1.5B with a Python tool loop | ≥ REI-v1 + 15 points hidden-valid and ≥ Qwen2.5-0.5B at matched CPU | no gain over REI-v1 at matched CPU |
| M2 | EXT-1 (as preregistered) | Rule et al. 200 evaluation functions, one run after the freeze | as in the draft: SLMs of about 1B, 3–4B and 7–8B, Claude with Python | the draft's readings | the draft's commercial gate |
| M3 | Perception and world model | EDEN grid worlds, held-out dynamics rules | pixel-predictive baseline; no-world-model REI | causal programs recovered for ≥ 50 % of held-out rules; JEPA-lite slots beat raw-grid input for synthesis | JEPA-lite gives nothing over connected components |
| M4 | Language to program (controlled English) | instructions for list and grid tasks written by people outside the project, behaviourally scored | SmolLM2-360M-Instruct, Qwen2.5-0.5B-Instruct, Llama 3.2 1B Instruct, prompted to output Python | ≥ SmolLM2-360M; stretch ≥ Qwen2.5-0.5B | below SmolLM2-360M after two iterations |
| M5 | Systematic reasoning from language | CLUTRR longer-chain splits, bAbI-style tasks parsed by LOGOS, ProofWriter depth splits | Qwen2.5-0.5B and 1.5B, Gemma 3 1B | ≥ Qwen2.5-1.5B on the *longest-chain* splits (systematicity) | parser coverage below 60 % of test sentences |
| M6 | Compact induction (ARC) | ARC-AGI-1 public evaluation set | TRM (7M parameters, 45 % ARC-AGI-1 and 8 % ARC-AGI-2 as reported); SLMs as reported | ≥ 15 % within 512 MB on CPU (stretch: TRM's level) | below 5 % after M1 and M3 |
| M7 | Math word problems (stretch) | GSM8K test | SmolLM2-360M-Instruct 7.43, Llama 3.2 1B Instruct 44.4, SmolLM2-1.7B-Instruct 48.8, Gemma 3 1B IT 62.8, Qwen2.5-1.5B-Instruct 73.2 (as reported) | ≥ SmolLM2-360M first; ≥ Llama 3.2 1B Instruct as the long target | LOGOS covers fewer than 30 % of questions after M4 |
| M8 | Improvement with experience (scoreboard 2) | REI-A against REI-B, as fixed in 47 and 55 | REI-A | unchanged | unchanged |

**Notes:**
- **GSM8K** is where SLMs are strongest and where REI is least likely to compete soon. It is listed so that the
  claim "approaches SLMs" cannot be made from easier milestones alone.
- **ARC.** TRM is a 7M-parameter *recursive network trained on ARC-like data*, so it is the right compact non-LLM
  reference. The Hierarchical Reasoning Model, 27M parameters trained on 1,000 samples, is the other.

## 9. Prototypes
### P1: a policy learned from dreams against REI's enumerator
`examples/arch_study/p1_policy_vs_enum.py`; `results/arch-p1-2026-12-06` (source commit 8d13f63, profile
`accelerated`, seeds 9101–9104; 5 workers).

**Question.** Does a policy learned only from REI's own dreams reduce the executions needed to find a program,
compared with REI's exhaustive typed bottom-up enumeration?

**Setup:**
- **Operators.** 36 for every arm: REI's list and number base operators plus substrate A2.
- **Tasks:**
  - Generated tree programs of 2–7 operators.
  - Each has 8 visible and 8 hidden inputs.
  - Constants are applied only to the input, which avoids bloat.
  - No bare input in the last slot of an n-ary operator, so that tasks stay inside what the baseline can express
    (Appendix A).
  - 72 **IN** tasks on fresh seeds. 72 **OOD** tasks, each containing at least one of 8 parent-child operator links
    withheld from every dream.
- **Arms:**
  - **ENUM:** REI's `search.Enumerator`, unchanged, `prune='semantic'`.
  - **BEAM-UNI:** a straight-line beam scored by operator frequencies in the dreams.
  - **BEAM-POL:** the same beam scored by a logistic policy. Its features are generic property signatures (BUSTLE
    style): equality, length relations, containment, prefixes and suffixes, order, membership, each aggregated as
    all, some or none over examples, crossed with operator and slot.
  - The policy was trained on 337,213 rows from 4,000 dreams: 88 CPU s for the dreams, 10 s for the fit, 3,915
    weights.
  - **ENUM-RW (P1b):** an arm added *after* P1's result and labelled as such: ENUM with A2's value reweighting,
    from a value classifier trained on the same dreams.
  - **PORT:** derived, no new run. BEAM-POL and ENUM each get half of every budget.
- **Unit.** Budget in executions (one operator applied to all visible inputs). Solutions are judged by REI's
  evaluator on hidden inputs.

**Results** (hidden-valid solves of 72):

| budget | set | ENUM | ENUM-RW | BEAM-UNI | BEAM-POL | PORT | PORT-RW |
|---|---|---|---|---|---|---|---|
| 1k | IN | 18 | 23 | 11 | 21 | 22 | 23 |
| 1k | OOD | 28 | 30 | 19 | 26 | 30 | 32 |
| 10k | IN | 44 | 47 | 24 | 28 | 44 | 45 |
| 10k | OOD | 43 | 46 | 30 | 37 | 46 | 47 |
| 100k | IN | 54 | 54 | 27 | 33 | 52 | 54 |
| 100k | OOD | 51 | 52 | 32 | 43 | 52 | 53 |

Paired on tasks both arms solve (geometric mean of the execution ratio):
- ENUM / ENUM-RW 1.68 (n = 105; ENUM-RW cheaper on 71);
- ENUM / BEAM-POL 3.93 (n = 75);
- BEAM-UNI / BEAM-POL 13.5 (n = 55).

Largest solution found (operators): ENUM 4, ENUM-RW 5, BEAM-UNI 4, BEAM-POL 16.
- BEAM-POL's 10 solutions of 5 or more operators include 9 on tasks the enumerator solved in 3–4 operators. These
  are long equivalents.
- One task (ood-5-11) was solved only by BEAM-POL, with 13 operators.
- Union of all arms at 100k: 108 of 144.

CPU over all 144 tasks:

| arm | CPU s | CPU s per 1,000 executions |
|---|---|---|
| ENUM | 181 | 0.047 |
| ENUM-RW | 193 | — |
| BEAM-UNI | 1,031 | 0.226 |
| BEAM-POL | 1,218 | 0.346 |

Visible-only fits: 10, 10, 6 and 9 respectively.

**Readings** (development, one run, no thresholds were fixed beforehand, so these are observations):
1. **The learned beam is not a replacement for OE enumeration.** It loses by 21 (IN) and 8 (OOD) at 100k
   executions and costs 7× the CPU per execution. When right, it is very cheap: a median of 46 executions to a
   solve, against the enumerator's 2,753. When wrong, it never recovers. This is the case for proposers under a
   time share (A1), not for a replacement.
2. **Task conditioning matters.** BEAM-POL beats BEAM-UNI by 6 (IN) and 11 (OOD), at a 13.5× paired execution
   saving. The policy's features are generic, and it still helped on tasks with withheld links.
3. **Guidance inside the enumerator is safe and modest.** ENUM-RW never solved fewer than ENUM at any budget. It
   was +5 (IN) at 1k, and its paired cost is 1.68× lower. Its CPU overhead is 7 %.
4. **The wall stands.** Apart from one task (ood-5-11), no arm found a hidden-valid solution of more than 5
   operators within 100k executions other than long equivalents of short targets. The deep tasks were "solved" only
   where they had short equivalents. Local guidance buys
   constant factors (B2).
5. **The OOD set was not harder** for ENUM (51 against 54). Withheld links do not make a task hard for a
   behaviour-level enumerator, so this split tests the policy's generalisation only weakly.

**Limits:**
- one generator, one seed set, development only;
- the policy is logistic, not a network;
- the beam has no OE across states;
- the PORT figures are derived from per-arm counts, not run.

### P2: grounded word learning and compositional comprehension
`examples/arch_study/p2_grounded_lexicon.py`; `results/arch-p2-2026-12-06`.

**Question.** Can REI learn what English instructions mean from (instruction, 8 input-output examples) pairs
alone, finding each meaning with its own search, and then understand *new combinations* of words with no examples?

**Setup:**
- **The teacher.** A fragment of 48 word types written for this test, never shown to the learner.
  - Thirteen operations with 2–3 paraphrases each.
  - Numbers "one" to "four".
  - Chains of 1–3 steps, joined by "then", "and then" or ", after that".
  - In 30 % of multi-step utterances the last step is said first: "… , but first …".
- **Meanings.** Every chain of at most 3 steps (3,477 chains) that reproduces the examples under REI's evaluator,
  limited to the shortest plus one step (the learner's Occam bias). Mean candidate set: 11–12 meanings per
  utterance, so the reference is genuinely uncertain: `d_tail` = drop 1, sort-then-take-1 ≈ min, and so on.
- **Learner.**
  - EM over the candidate sets, IBM-Model-1 alignment in both directions over unigrams and bigrams, with a NULL
    word.
  - Order: per word, how often a swap at that word explains the aligned order where monotone order does not. The
    space "monotone or one swap word" is supplied.
  - Comprehension: an argmax over chains under the learned model. Production: the inverse.
- **Judging.**
  - **Novel:** 150 utterances whose programs pair operations that *never co-occur* in training (5 withheld pairs).
  - **Jump:** 40 compositions containing "flip it", a synonym seen in training only as a whole one-step
    instruction.
  - Correctness is behavioural, on 32 fresh inputs.
- **Controls:**
  - SUPERVISED: the same learner given the true programs, the ceiling of this decoder;
  - MEMO: the meaning of the most similar training utterance.
- **Seeds.** Shaped on seed 1 (length prior, Occam slack, order evidence). Judged on seeds 2–4, untouched while
  shaping.

**Results** (seeds 2–4 summed; behaviourally correct decodes):

| training pairs | GROUNDED novel (of 450) | SUPERVISED novel | MEMO novel | GROUNDED jump (of 120) | SUPERVISED jump | GROUNDED round trip (of 150) |
|---|---|---|---|---|---|---|
| 25 | 28 (6 %) | 123 (27 %) | 10 (2 %) | 26 (22 %) | 78 (65 %) | 70 |
| 50 | 77 (17 %) | 165 (37 %) | 12 (3 %) | 42 (35 %) | 56 (47 %) | 64 |
| 100 | 143 (32 %) | 281 (62 %) | 12 (3 %) | 69 (58 %) | 93 (78 %) | 55 |
| 200 | **277 (62 %)** | 325 (72 %) | 16 (4 %) | **102 (85 %)** | 104 (87 %) | 79 |

Per seed at 200 pairs (GROUNDED / SUPERVISED novel): 82 / 85, 96 / 115, 99 / 125.

- **The swap word "but"** was learned in all three seeds at 200 pairs, from aligned order alone. Seed 2 also
  flagged two wrong words ("them", "up").
- **Cost:** 200 utterances took about 20 CPU s of meaning search and 3–4 s of EM, in pure Python. The lexicon holds
  about 300 entries above 0.01.
- **Variant without uncertainty** (seed 2, labelled): Occam slack 0 leaves 1.5 candidate meanings per utterance.
  It gave 57 and 65 of 150 at 100 and 200 pairs, against 47 and 82 with slack 1.

**Readings** (development; observations, no thresholds were fixed beforehand):
1. **Grounding through REI's own search works for this fragment.** At 200 pairs REI understands 62 % of
   instructions that combine operations never seen together, and 85 % of compositions with a word heard only alone.
   It was never told a program. Memorising whole utterances gives 4 %.
2. **The gap to supervision closes with data:** from 27 against 6 % at 25 pairs to 72 against 62 % at 200. The
   price of not being told the meaning is about 2× the data in this range.
3. **Referential uncertainty helped at 200 pairs** (82 against 65 on seed 2). Keeping several meanings per
   utterance and letting cross-situational statistics decide beat committing to the shortest one. This is one seed,
   reported as an observation.
4. **Production is the weak side.** Round trips (say a program, then understand the saying) succeed for 79 of 150.
   Generated phrases are telegraphic ("skip one then end then count"). A real generator needs the stage-2 grammar.
5. **This is not English competence.** The teacher's fragment is regular, small and written by us. The mechanism is
   established (Siskind 1996; Abend et al. 2017); what is new is only that REI's evaluator and search supply the
   candidate meanings.

### What the prototypes say about the blueprint
- **P1** supports demoting enumeration to a complete fallback under a time share, with learned components as
  proposers and as in-enumerator reweighting. It does not support replacing it, and it shows that neither speed nor
  local guidance moves the depth wall. That points to abstractions, decomposition and deduction (B2).
- **P2** supports the LOGOS contract: meanings come from REI's search and evaluator, and the language module only
  aligns words with them. It says nothing about broad English.

## 10. Established and speculative, side by side
| claim | status | basis |
|---|---|---|
| OE bottom-up enumeration is a strong baseline at small depth | **established** (here and in the literature) | P1; CLAUDE.md lesson 1 |
| Learned guidance inside bottom-up search helps by constant factors | **established**, reproduced at small scale | BUSTLE; P1b (1.68×) |
| Learned policies replace enumeration | **not supported** here | P1 |
| OOPS time sharing bounds the loss of adding proposers | **established** (theorem) | Schmidhuber 2004 |
| Library learning extends reachable depth | **established** in DreamCoder and Stitch; in REI within worlds built for reuse (REACH-0) | REACH-1A negative on unplanned worlds |
| A richer value language makes the 57 concepts writable | **established** (it is a language design question) | M0 checks it |
| HD retrieval selects useful knowledge across distributions | **speculative** | must pass 52.4's transfer test |
| A few-MB JEPA trained on REI's own stream gives usable object slots | **speculative** | M3 |
| Causal programs can be synthesised from slot events without an LLM | **established** in small worlds (AutumnSynth, EMPA) | M3 |
| Grounded cross-situational word learning yields compositional comprehension | **established** for small fragments (Siskind; Kwiatkowski et al.; Abend et al.); reproduced in P2 | P2 |
| Count-based or grammar-based LOGOS reaches SLM-level broad English | **speculative and unlikely soon** | BabyLM's budgets are the reference |
| REI beats named SLMs on exact induction at matched CPU and lower memory | **open**; EXT-1 decides the first case | M1, M2, M6 |
| A learned meta-controller beats a fixed time share on unfamiliar material | **speculative**; REI-B's question | M8 |

## 11. Risks and how each is caught
- **Building a second, slower system.** Every component enters as a peer under A1 with an enumeration floor, and
  is kept only if its share earns its cost (bandit statistics, factorial contrasts as in F1).
- **Learned parts smuggle the generator's bias** (52.4). Judging material is structurally separated by
  construction, and human-authored material is used before any adoption.
- **Language becomes the reasoner.** The LOGOS contract (4.7) is tested: a parse is scored only by what the
  verified solve does. Parses are never accepted on fluency.
- **Memory growth slows search** (B5). Routing with an exploration floor; branching cost is measured per access
  policy.
- **Scope creep before EXT-1.** Nothing here should start before EXT-1's freeze. The blueprint is the candidate
  architecture for the *next* freeze, and M1 is its entry test.

## 12. Recommended order (nothing here started)
1. **Decide on Appendix A** for F1 and EXT-1 baselines. This needs Frank and Astra, because `search.py` is pinned.
2. **After EXT-1's freeze:** a new module `exnihilo/workspace.py` with A1 (time share over existing peers: forward,
   typed, folds, backward, construction), plus ENUM-RW as a peer. Test it against REI-v1 at matched executions on
   fresh material. This is cheap and decides whether the workspace is worth building further.
3. **Substrate v2 (M0)** in a new module with its own operator versions (strict-v2), default off.
4. **HD concept memory** as a retrieval proposer, judged by 52.4's transfer test.
5. **LOGOS stage 1–2** on controlled English for REI's domains (M4), with WORMHOLE's lesson interface.
6. **EDEN, then JEPA-lite and causal programs** (M3).
7. **Throughout:** M8 (REI-A against REI-B) stays scoreboard 2 and is not merged with any milestone here.

## 13. References (checked 2026-12-06 on the primary page)
World models and JEPA:
- Y. LeCun, "A Path Towards Autonomous Machine Intelligence", version 0.9.2, 27 June 2022, OpenReview position
  paper, openreview.net/forum?id=BZ5a1r-kVsf.
- M. Assran et al., "Self-Supervised Learning from Images with a Joint-Embedding Predictive Architecture", CVPR 2023,
  arXiv:2301.08243 (ViT-Huge/14 on ImageNet "using 16 A100 GPUs in under 72 hours").
- A. Bardes et al., "Revisiting Feature Prediction for Learning Visual Representations from Video", arXiv:2404.08471
  (2 million videos).
- M. Assran et al., "V-JEPA 2: Self-Supervised Video Models Enable Understanding, Prediction and Planning",
  arXiv:2506.09985 (over 1 million hours of video; V-JEPA 2-AC on less than 62 hours of robot video; encoders 300M to
  over 1B parameters).
- H. Huang, Y. LeCun, R. Balestriero, "LLM-JEPA: Large Language Models Meet Joint Embedding Predictive
  Architectures", arXiv:2509.14252.
- D. Hafner et al., "Mastering Diverse Domains through World Models", arXiv:2301.04104; published as "Mastering
  diverse control tasks through world models", Nature 640:647–653 (2025).
- D. Ha, J. Schmidhuber, "World Models", arXiv:1803.10122.
- R. Das, J. B. Tenenbaum, A. Solar-Lezama, Z. Tavares, "Combining Functional and Automata Synthesis to Discover
  Causal Reactive Programs", POPL 2023, DOI 10.1145/3571249.
- P. A. Tsividis et al., "Human-Level Reinforcement Learning through Theory-Based Modeling, Exploration, and
  Planning", arXiv:2107.12544.
- H. Tang, D. Key, K. Ellis, "WorldCoder, a Model-Based LLM Agent", NeurIPS 2024, arXiv:2402.12275 (an LLM writes
  the model; cited as the route not taken).
- F. Locatello et al., "Object-Centric Learning with Slot Attention", NeurIPS 2020, arXiv:2006.15055.
- B. Schölkopf et al., "Toward Causal Representation Learning", Proc. IEEE 109(5):612–634 (2021), arXiv:2102.11107.

Cognitive architectures:
- J. E. Laird, A. Newell, P. S. Rosenbloom, "SOAR: An architecture for general intelligence", Artificial
  Intelligence 33(1):1–64 (1987), DOI 10.1016/0004-3702(87)90050-6.
- J. E. Laird, "Introduction to Soar", arXiv:2205.03854 (2022).
- S. Mohan, A. Mininger, J. Kirk, J. E. Laird, "Acquiring Grounded Representations of Words with Situated
  Interactive Instruction", Advances in Cognitive Systems 2 (2012).
- J. R. Kirk, J. E. Laird, "Interactive Task Learning for Simple Games", Advances in Cognitive Systems 3:13–30
  (2014) (11 tasks taught).
- J. E. Laird et al., "Interactive Task Learning", IEEE Intelligent Systems 32(4):6–21 (2017),
  DOI 10.1109/MIS.2017.3121552.
- P. Lindes, J. E. Laird, "Toward integrating cognitive linguistics and cognitive language processing", ICCM 2016,
  pp. 86–92.
- P. Lindes, "Constructing Meaning, Piece by Piece: A Computational Cognitive Model of Human Sentence
  Comprehension", PhD thesis, University of Michigan (2022).
- J. P. Bona, "MGLAIR: A Multimodal Cognitive Agent Architecture", PhD dissertation, SUNY at Buffalo (2013).
- S. C. Shapiro, J. P. Bona, "The GLAIR Cognitive Architecture", Int. J. Machine Consciousness 2(2):307–332 (2010),
  DOI 10.1142/S1793843010000515.

Program synthesis and neuro-symbolic methods:
- K. Ellis et al., "DreamCoder: bootstrapping inductive program synthesis with wake-sleep library learning", PLDI
  2021, DOI 10.1145/3453483.3454080, arXiv:2006.08381.
- M. Bowers et al., "Top-Down Synthesis for Library Learning", POPL 2023, DOI 10.1145/3571234, arXiv:2211.16605.
- A. Odena et al., "BUSTLE: Bottom-Up Program Synthesis Through Learning-Guided Exploration", ICLR 2021,
  arXiv:2007.14381.
- K. Shi et al., "CrossBeam: Learning to Search in Bottom-Up Program Synthesis", ICLR 2022, arXiv:2203.10452.
- K. Shi et al., "LambdaBeam: Neural Program Search with Higher-Order Functions and Lambdas", NeurIPS 2023,
  arXiv:2306.02049.
- M. Balog et al., "DeepCoder: Learning to Write Programs", arXiv:1611.01989.
- S. Barke, H. Peleg, N. Polikarpova, "Just-in-Time Learning for Bottom-Up Enumerative Synthesis", OOPSLA 2020,
  DOI 10.1145/3428295.
- S. Ameen, L. H. S. Lelis, "Program Synthesis with Best-First Bottom-Up Search", JAIR (2023), arXiv:2310.04327.
- M. Willsey et al., "egg: Fast and Extensible Equality Saturation", POPL 2021, DOI 10.1145/3434304.
- O. Polozov, S. Gulwani, "FlashMeta: A Framework for Inductive Program Synthesis", OOPSLA 2015,
  DOI 10.1145/2814270.2814310.
- K. Ellis et al., "Write, Execute, Assess: Program Synthesis with a REPL", NeurIPS 2019, arXiv:1906.04604.
- J. Mao et al., "The Neuro-Symbolic Concept Learner", ICLR 2019, arXiv:1904.12584.
- J. Schmidhuber, "Optimal Ordered Problem Solver", Machine Learning 54:211–254 (2004), arXiv:cs/0207097.
- A. Jolicoeur-Martineau, "Less is More: Recursive Reasoning with Tiny Networks", arXiv:2510.04871 (7M parameters;
  45 % ARC-AGI-1, 8 % ARC-AGI-2).
- G. Wang et al., "Hierarchical Reasoning Model", arXiv:2506.21734 (27M parameters; 1,000 training samples).
- F. Chollet, "On the Measure of Intelligence", arXiv:1911.01547.

Grounded language and compositional semantics:
- J. M. Siskind, "A computational study of cross-situational techniques for learning word-to-meaning mappings",
  Cognition 61(1–2):39–91 (1996), DOI 10.1016/S0010-0277(96)00728-7.
- L. S. Zettlemoyer, M. Collins, "Learning to Map Sentences to Logical Form: Structured Classification with
  Probabilistic Categorial Grammars", UAI 2005, arXiv:1207.1420.
- T. Kwiatkowski, L. Zettlemoyer, S. Goldwater, M. Steedman, "Inducing Probabilistic CCG Grammars from Logical Form
  with Higher-Order Unification", EMNLP 2010, ACL Anthology D10-1119.
- O. Abend, T. Kwiatkowski, N. J. Smith, S. Goldwater, M. Steedman, "Bootstrapping language acquisition", Cognition
  164:116–143 (2017), DOI 10.1016/j.cognition.2017.02.009.
- S. I. Wang, P. Liang, C. D. Manning, "Learning Language Games through Interaction", ACL 2016, arXiv:1606.02447.
- S. I. Wang et al., "Naturalizing a Programming Language via Interactive Learning", ACL 2017, arXiv:1704.06956.
- B. M. Lake, M. Baroni, "Generalization without systematicity: On the compositional skills of
  sequence-to-sequence recurrent networks", ICML 2018, arXiv:1711.00350 (SCAN).
- B. M. Lake, M. Baroni, "Human-like systematic generalization through a meta-learning neural network", Nature
  623:115–121 (2023), DOI 10.1038/s41586-023-06668-3.
- N. Kim, T. Linzen, "COGS: A Compositional Generalization Challenge Based on Semantic Interpretation", EMNLP 2020,
  arXiv:2010.05465.
- A. Warstadt et al., "BLiMP: The Benchmark of Linguistic Minimal Pairs for English", TACL 2020, arXiv:1912.00582.
- A. Warstadt et al., "Findings of the BabyLM Challenge: Sample-Efficient Pretraining on Developmentally Plausible
  Corpora", BabyLM Challenge at CoNLL 2023, pp. 1–34, ACL Anthology 2023.conll-babylm.1 (Strict 100M words,
  Strict-Small 10M, section 3).
- R. Eldan, Y. Li, "TinyStories: How Small Can Language Models Be and Still Speak Coherent English?",
  arXiv:2305.07759.
- J. Weston et al., "Towards AI-Complete Question Answering: A Set of Prerequisite Toy Tasks", arXiv:1502.05698.
- K. Sinha et al., "CLUTRR: A Diagnostic Benchmark for Inductive Reasoning from Text", EMNLP 2019, arXiv:1908.06177.
- O. Tafjord, B. Dalvi Mishra, P. Clark, "ProofWriter", Findings of ACL 2021, arXiv:2012.13048.

Sparse and compact computation:
- N. Shazeer et al., "Outrageously Large Neural Networks: The Sparsely-Gated Mixture-of-Experts Layer",
  arXiv:1701.06538.
- W. Fedus, B. Zoph, N. Shazeer, "Switch Transformers", arXiv:2101.03961.
- S. Ma et al., "The Era of 1-bit LLMs: All Large Language Models are in 1.58 Bits", arXiv:2402.17764.
- S. Ma et al., "BitNet b1.58 2B4T Technical Report", arXiv:2504.12285 (Table 1: memory and CPU latency figures
  quoted in section 7).
- P. Kanerva, "Hyperdimensional Computing", Cognitive Computation 1(2):139–159 (2009),
  DOI 10.1007/s12559-009-9009-8.
- T. A. Plate, "Holographic reduced representations", IEEE Trans. Neural Networks 6(3):623–641 (1995),
  DOI 10.1109/72.377968.
- D. Kleyko et al., "A Survey on Hyperdimensional Computing aka Vector Symbolic Architectures", Parts I and II, ACM
  Computing Surveys 55(6) and 55(9), arXiv:2111.06077 and 2112.15424.
- J. Frankle, M. Carbin, "The Lottery Ticket Hypothesis", ICLR 2019, arXiv:1803.03635.
- O.-C. Granmo, "The Tsetlin Machine", arXiv:1804.01508.

Small language models (scores as reported by their authors):
- Qwen Team, "Qwen2.5 Technical Report", arXiv:2412.15115.
  - GSM8K (base, 4-shot): 0.5B 41.6, 1.5B 68.5, 3B 79.1.
  - GSM8K (Instruct): 49.6, 73.2, 86.7.
- Meta, Llama 3.2 1B and 3B model cards (1.23B and 3.21B parameters; Instruct GSM8K 8-shot CoT 44.4 and 77.7).
  Context: A. Grattafiori et al., "The Llama 3 Herd of Models", arXiv:2407.21783.
- L. Ben Allal et al., "SmolLM2: When Smol Goes Big", arXiv:2502.02737.
  - 1.7B base GSM8K 31.1 (5-shot); Instruct 48.8.
  - The 360M and 135M scores (Instruct GSM8K 7.43 and 1.4) are from the model cards.
- Gemma Team, "Gemma 3 Technical Report", arXiv:2503.19786 (1B instruction-tuned: GSM8K 62.8, 0-shot CoT; no
  pretrained GSM8K reported).
- M. Abdin et al., "Phi-3 Technical Report: A Highly Capable Language Model Locally on Your Phone",
  arXiv:2404.14219 (phi-3-mini 3.8B; GSM8K 82.5; about 1.8 GB at 4 bits).
- List functions: J. S. Rule, "The child as hacker: Building more human-like models of learning", PhD thesis, MIT
  (2020), hdl 1721.1/129232. BIG-bench `list_functions` (Srivastava et al., arXiv:2206.04615) carries the 250
  functions.

## Appendix A. REI's forward enumerator cannot place the bare input in the last argument
- **Where.** `exnihilo/search.py`, `Enumerator._gen`, which is the same on `main` and `explore/invention-engine`.
  - For a binary operator with `rest = lvl − cost`, it loops `for a in range(rest)` with the second argument at
    level `rest − a ≥ 1`.
  - For a ternary operator the third argument is likewise at level ≥ 1.
  - Level 0 holds only the input, so `[op, p, input]` and `[op, input, input]` are never generated.
  - `guidance.ContextualEnumerator._gen` repeats the loop, so the typed and `contextual-v1` peers inherit it.
  - `construction.py`'s Stitch abstractions use `range(rest + 1)` and are complete.
- **Demonstration.** Inputs `[[3,1,2],[5,4],[9,7,8,1],[2,2,0]]`, `prune='semantic'`, profiles `legacy` and
  `accelerated` alike:
  - target `concat(input, sort input)`: found after 100 candidates;
  - target `concat(sort input, input)`: found only as `flatten(reverse(pair(input, sort input)))`, size 5 instead
    of 3, after 2,794 candidates;
  - without `flatten` and `pair` (P1's operator set) it is unreachable.
- **Consequence.**
  - Every forward-enumeration result undercounts programs whose last list argument is the input itself:
    - `concat(f x, x)`, `zip(f x, x)`, `pair(f x, x)`, `intersect(f x, x)`, where element order matters;
    - the conditional `d_ifl(c, f x, x)`, "if c then f x, else leave x", which may matter most.
  - Whether this affected Rule et al. development solves is unmeasured.
- **Not changed.** `search.py` is pinned by preregistrations. A fix belongs in a new module or a new peer version,
  with the old state hash reproduced when off. Whether F1 and EXT-1's baselines should include it is a decision for
  Frank and Astra before the freeze.
