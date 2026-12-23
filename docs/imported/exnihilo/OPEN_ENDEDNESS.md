# EX NIHILO — Open-endedness audit: where is the box still fixed? (2026-12-01)

Prompted by Astra: *"we have made the contents of the box dynamic; we haven't made the structure of the box dynamic."*
Framework from the artificial-life literature (as relayed by Astra; check the source before citing): **variation**
(new possibilities within a model), **innovation** (changes to what the model can practically reach), **transformation**
(new *kinds* of entities, relations, operators or models, i.e. the metamodel changes).
Rule: theoretical expressivity is not practical discoverability (E6/E7 showed argmax was expressible but rarely
proposed, and halving never found).

## 1. Audit of the current code

| Element | Where it is fixed | Level reached today | Evidence |
|---|---|---|---|
| Programs | `cosmos.wrap`, `_step` | Variation | E1, E2 |
| Reusable abstractions | `cosmos.sleep` (one-hole, unary only) | Innovation (limited) | E1; abstractions are always `kind → kind'` functions with one input hole |
| Operators (base vocabulary) | `cosmos.OPS`, domain ops `d_*` installed by humans | **Fixed** | E5: gains came when *we* added positional primitives |
| Arity / composition rules | `wrap` (first slot, or any slot with `self_relate`), `infer` | **Fixed** (one switch added by us) | E6 → E7 |
| Types (kinds) | `cosmos.kind`: list, text, record, number, bool | **Fixed** | No mechanism creates a type |
| Constants | none (no literals; only `length(pair(x,x))`) | **Fixed by design** | E6 |
| Execution model | `execute`: strict tree evaluation, fuel 256, depth 24 | **Fixed** (kernel; intentionally) | — |
| Worlds | derived worlds = recipes of programs; laws = kind-preserving programs | Innovation (limited) | world creation must be earned (grounded mode) |
| Measurements | partitions (native), conditions from training + own programs; `instruments.py` factor bases; `realdata` binned dimensions | Innovation (limited) | instruments pilots; E5 |
| Objectives / reward | novelty of partitions per root, bandit per work unit | **Fixed** (adversaries are ours) | ≥ 8 exploits found → adversaries added by humans |
| Evaluators of discoveries | adjacent possible (sleep), counterfactual credit (memory) | Fixed, and **counterfactual credit is unmeasurable per entry** (CF-R) | RESULTS CF-R |
| Memory | `memory.py` | Innovation across runs, unconfirmed (L-P, S-P) | knowledge > matched structure +0.75 [0.36, 1.16] (dev) |
| Search strategy | arms, bandit, strategy DSL (`dsl.mutate` of world selectors) | Variation of parameters | learned arm failed (E3) |

**Verdict:** EX NIHILO does variation well and innovation in a limited way (abstractions, derived worlds, cross-run
memory). It **does not do transformation**. Operators, arity, composition rules, types, constants, objectives and
evaluators are all designer-defined. The two biggest measured jumps (E5 representation, E7 reachability) both came from a
human changing the metamodel. That is precisely the step the engine cannot yet take itself.

## 2. Kernel vs everything else (the boundary to keep)

Keep immutable: bounded execution (fuel, depth, size, value bounds), isolation (programs are inert JSON; no I/O),
resource accounting (work units, seconds), deterministic seeding, and the *external* evaluation and adversary layer
(the final judge stays outside the system: "no measure grades itself"). Everything above that is a candidate for
becoming endogenous, *one piece at a time*, each with a sealed test.

Candidate minimal substrate (Astra; a conceptual basis, not a proven minimal instruction set): distinguish, relate, bind,
transform, compose, apply, persist, branch (+ constrain, observe, intervene). Prior art to read *before* choosing a
kernel: combinatory logic / lambda calculus, graph rewriting, artificial chemistries (AlChemy, Fontana & Buss), Avida,
Tierra, reflective towers / computational reflection, higher-order program synthesis (λ², Myth), AERA/Replicode, OOPS,
PowerPlay, category-theoretic accounts of compositionality, causal abstraction (Beckers & Halpern; Geiger et al.).

## 3. Hypotheses H18–H24 (what each would make accessible, how to measure it, how to falsify it)

| | Hypothesis | Makes accessible (that is impractical now) | Measure | Falsified if |
|---|---|---|---|---|
| H18 | **Operator invention, then operator generators**: abstractions with *two or more holes* (new binary/ternary operators), later procedures that emit operator families | Binary concepts never found (halving, index_of(x, f(x)) patterns, ratios) | trials-to-first-witness for binary-concept tasks; productive mutation density (H13) | two-hole sleep gives no gain on binary-concept tasks vs one-hole sleep at equal work |
| H19 | **Type (ontology) invention from behavioural invariants**: new kinds = sets of values on which a family of operators is defined and behaves consistently (e.g. "edge list", "numeric list", "single-word text") | Fewer wasted trials on undefined applications; operators that only make sense on a sub-kind | share of trials ending in type/UNDEFINED errors; deep tasks per work | invented sub-kinds don't reduce error share or don't raise deep tasks per work |
| H20 | **Constraint invention**: invented restrictions (on worlds, programs or inputs) that make search tractable | Deep programs inside a constrained universe | deep tasks per work within vs without the invented constraint; transfer back to the unconstrained universe | constraints only shrink the space with no downstream gain |
| H21 | **Cross-universe translation**: a learned map that carries a capability between universes with different representations or laws | Transfer when kinds differ (today memory transfers only within a kind) | transfer of capabilities across kind boundaries on sealed tasks | translations never beat re-discovery from scratch at equal work |
| H22 | **Evaluation-instrument invention**: invented measures of discoveries that predict downstream usefulness, judged against a fixed external protocol | A cheaper, *reliable* proxy for credit (per-entry credit is noise today, CF-R) | predictive validity of the invented measure for later sealed-task gains | no invented measure beats the existing adjacent-possible score in predicting downstream gains |
| H23 | **Causal capability extraction**: find the minimal sub-mechanism of a program that carries a behaviour, and transplant it | Portable capabilities instead of whole programs; smaller libraries | library size at equal task performance; transplant success rate | extracted cores do no better than whole programs |
| H24 | **New forms of information**: encodings of relations, invariants, interventional responses and possible futures as first-class values | Reasoning over invariants/interventions (partly prototyped in `laboratory.py`, `instruments.py`) | tasks that need invariant/interventional reasoning | no gain over value-based encodings |

**Genesis (Astra):** a portable cognitive organism developed inside Cosmos, with a minimal kernel, a `.exn` checkpoint
separate from the developmental infrastructure, and continued learning after loading. Proposed first experiment: seeds
A (fixed substrate), B (+ abstraction memory), C (+ invented representations), D (+ editable learning mechanisms) on
sequential numerical, spatial and relational tasks at matched budgets, against external baselines (program synthesis,
small neural models). Neural-like structures are not forbidden; they must earn their place. Today A and B exist; C and D
are what H18/H19 would start. **Measured lesson that constrains Genesis:** per-component causal credit is not measurable
at feasible budgets (CF-R); value showed up only at library level (S-P). Genesis claims must therefore be made at the level
of whole cognitive states (ablate groups, randomised subsets), not single components.

## 4. The one small experiment to do first (recommended)

Astra asks for a single experiment showing model- or metamodel-level change beyond ordinary composition. The two
candidates closest to an *observed* bottleneck:

1. **H18-lite: two-hole abstractions in sleep (operator invention).** Sleep may abstract a recurring subtree with two
   holes, creating a new *binary operator* the engine can then apply to any pair of bank programs. This targets the
   longest-standing failure (halving, relational positional concepts; E6/E7) and Stitch shows that multi-argument
   abstractions matter. Test: lower-substrate PowerCons tasks plus a sealed binary-concept panel, one-hole vs two-hole sleep,
   equal work, ≥ 20 seeds.
2. **H19-lite: invented sub-kinds from domain-of-definition.** The engine already records where a function is undefined
   (`UNDEFINED` in `cosmos.outputs`). Cluster values by which operators are defined on them; promote stable clusters to
   new kinds that `wrap` respects. Test: error share and deep tasks per work, invented sub-kinds vs none.

Both change the model (the operator set or the type system), not just its contents. (1) is narrower and directly
falsifiable on existing failures; (2) is closer to "inventing the space of possibilities".

## 5. Commercial note (Astra's survey; not verified by Claude)
Invention-as-a-service and autonomous research are crowded: Iprova, Paradigma, Sakana, Edison, Lila, Ndea, AlphaEvolve
(names as reported). The candidate gap is **computational capability discovery**: connect to a customer's software,
data or simulator *without a task* and return experimentally supported, reusable capabilities, plus "inventions that
enable inventions" as licensable assets. That framing only becomes credible once the engine shows transformation-level
discovery (§4), or once the capability-discovery adapter (`realdata.py`) wins a customer pilot.
