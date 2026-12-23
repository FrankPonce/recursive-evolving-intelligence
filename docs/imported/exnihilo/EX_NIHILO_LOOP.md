# The EX NIHILO loop — research track (2026-12-01; proposal and gates, nothing demonstrated)

**Hypothesis (pillar IV).** Inventions can improve cognition, and acquired cognitive mechanisms can improve later invention.
Genesis and Cosmos exchange **executable capabilities**, not information or text. No claim of a working loop until all six
gates below are supported by evidence. H28, SI1, CT1 and HD1 stay independent programmes; integration does not replace them.

## 1. Integration gates (Astra's proposal; status from this repository)
| Gate | Criterion | Status (evidence) |
|---|---|---|
| G1 | Persistent, reloadable, independently executable cognitive state | **partial → first implementation**: `exnihilo/genesis.py` (learn / reason / hypotheses / experiment, save/load, state hash); memory stores content-addressed |
| G2 | Learning advantage on unfamiliar tasks at equal total compute | **development-positive**: CA2 learned library +11.2/40 on related generated tasks (6/6 seeds); confirmation on an independent sealed family: see STATUS.md; acquisition not yet charged end to end |
| C1 | Independently validated functional discovery without a predefined application | **partial**: E5 (PowerCons), organism capabilities with frozen arena gates; HD1 (hidden targets): enumeration wins |
| C2 | Earlier inventions measurably enable later ones beyond strong baselines | **not met**: HD1 pilots: no purpose-free archive created option value; access control removes harm only (CA1) |
| I1 | A Cosmos-discovered artifact improves Genesis | **not met** (H28 "discovered" seed = empty seed); nearest: experiment C, Cosmos-chosen experiments +6/24 identifications over random (classic active learning) |
| I2 | A Genesis-acquired mechanism improves Cosmos | **not met** |

Proposed thresholds before claims (Astra; to be fixed per experiment before it runs): ≥ 10 % net improvement whose
uncertainty interval excludes 0 (minimum prototype), ≥ 2 independent test families, ≥ 1 transfer in each direction,
≥ 1 complete cycle, ≥ 10 independent lineages (set by measured variance), **0 external LLM calls inside autonomous cycles**.

## 2. EX-0: capability exchange protocol (can start now)
Audit of what exists: `capability_io.py` (portable contracts of kinds `codebook`, `cosmos` program, `byte-map`; `inspect`
never exposes internals), `connectors.transfer` (imports are **re-executed** in the target, never trusted), `memory.py`
entries (content-addressed program, input kind, provenance, value dimensions, lineage, retention status), `arena.py`
(frozen external evaluation). EX-0 unifies these; it does not replace them.

```json
{"capability_id": "sha256 of canonical implementation",
 "origin": "cosmos | genesis | teacher:<name> | human",
 "kind": "transformation | element-function | predicate | codebook | strategy | environment",
 "input_types": ["list"], "output_type": "list",
 "implementation": <bounded JSON program; no Python, no network>,
 "dependencies": ["capability_id", ...],
 "execution_cost": {"operators": 5, "measured_ns_per_call": null},
 "acquisition_cost": {"seconds": 0.0, "work": 0, "episodes": 0},
 "behavioral_contract": {"probes": [...], "outputs_sha256": "...", "invariants": [...]},
 "validation_evidence": [{"by": "re-execution | arena | sealed family", "result": "...", "ref": "commit/file"}],
 "lineage": ["parent capability_id", ...], "limitations": ["..."]}
```
Rules: the receiver **re-executes** the contract before admitting (as `connectors.transfer`); no system approves its own
artifact; teacher-origin artifacts are accounted separately from autonomous ones (GENESIS.md §7); rollback = remove by id.
Strategies (Genesis → Cosmos) must also be bounded data (e.g. a scoring program over candidate features), never code.

**Implemented (2026-12-01): `exnihilo/exchange.py`, tests `tests/test_exchange.py` (8).**
- **Identity:** sha256 of kind + implementation only. Producer, evidence and costs can change without changing it.
- **Kinds:** an open vocabulary (now also relation, law, representation, instrument, generator, world). A receiver
  admits only kinds it holds an executor for, so extensibility never means executing what it cannot interpret.
- **Admission checks:**
  - identity
  - self-validation refused
  - executor present
  - declared substrate matches the receiver's
  - no self-dependency
  - dependencies already admitted, so cycles can never be admitted
  - re-execution hash matches
  - re-execution within a time limit (checked after the run, so executors must bound themselves)
- **Lifecycle:** a receiver substrate upgrade marks admissions stale; `revalidate` re-runs them and rolls back failures
  together with their dependents; `withdraw` logs a reason.
- **Executors tested:** transformation (Cosmos programs), strategy (MS1 controllers) and macro (RS1 world actions).
- **Not yet shown:** that any transferred capability improves the receiver's learning. Per Astra, that comes before
  any bidirectional loop.

## 3. EX1: bidirectional exchange (staged; after one-way transfers work)
Arms at identical total compute (discovery + validation + transfer charged): **A** independent; **B** Cosmos → Genesis only;
**C** Genesis → Cosmos only; **D** matched random bidirectional exchange; **E** validated bidirectional exchange; plus
**F** conventional shared library (ordinary memory sharing). Success: E > A and E > D in both directions; synergy only if E
exceeds what B and C predict jointly. Order: EX-1A (Cosmos → Genesis) → EX-1B (Genesis → Cosmos) → EX-2 (closed loop,
repeated cycles; measure trajectory, plateaus, negative transfer).

**Shared environment (to assess):** Boolean/relational structures are executable on both sides. HD1 circuits are truth
tables; Genesis's substrate works on integer lists. A bridge: bit-lists as Genesis inputs with element predicates, so a
Cosmos circuit becomes a Genesis predicate. Compatibility to be measured before EX-1A is designed in detail.

## 4. Principles
Immutable independent evaluator; rollback and lineage for every admitted artifact; no general intelligence needed for a
miniature loop, and no "recursive self-improvement" claim from simple artifact exchange.
