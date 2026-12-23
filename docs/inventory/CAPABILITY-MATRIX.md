# Capability migration matrix: EX NIHILO (and Automata) → REI (audit of 2026-12-17)

Requested by the owner before AB-3. No sealed set was used and AB-2 is unchanged. Read-only sources:
- the `ex nihilo` repository: every local and remote branch, 23 worktrees, no tags;
- Automata `main` at `198eb531`.

Every number below was checked against its source record (cited). Numbers quoted from memory in the owner's notes are
marked where they differ.

## Status vocabulary (the owner's distinction)

| status | meaning |
|---|---|
| **implemented** | code exists in this repository |
| **validated** | a recorded experiment supports it (dev, sealed or pre-registered; stated) |
| **integrated** | it is reachable through a single REI entry point (Genesis / `reasoning.solve` / lineage), not only from a runner script |
| **active** | it is switched on in what REI actually ran in this repository (A1-*, AB-1, AB-2) |

## 1. Where the engine came from

- **Imported commit.** `engine/` is a verbatim copy of `explore/invention-engine` at `18a1510` (2026-12-07). That is
  Ex Nihilo's latest core branch, and every research branch merged into it.
- **Already inside the import** (0 commits missing):
  - `claude/prop1b-37a57e` (PROP-1B);
  - `claude/dreamy-elbakyan-8355de` (PULSAR);
  - `claude/prop1a-external-45b147`;
  - `explore/semantic-cognition`;
  - `explore/instrument-discovery`;
  - `origin/explore/invention-engine`.
- **Not in the import** (commits on the branch that `18a1510` lacks):

  | branch | missing commits | content | relevance to search |
  |---|---|---|---|
  | `claude/ouro-acq-confirm-964d8d` | 2 | OURO-ACQ pre-registration plus a Codex-sealed operator family (`examples/ouro_acq_confirm.py`, `ouro_acq_lang.py`); **prepared, never run** | OUROBOROS link-1 confirmation |
  | `claude/exciting-vaughan-47d7b4` | 2 | QUASAR Q1 runners; **negative** (no tensor-network headroom); its write-up is already imported | low |
  | `explore/multihole` | 1 | **H18-lite: arity-generic, multi-hole abstractions** in `cosmos.py` plus a pilot; development only | **high:** AB-1/AB-2 libraries hold only closed list→list pieces |
  | `explore/scaffolding` | 3 | `exnihilo/scaffold.py`, structural scaffolding decomposition with credit reliability; library-retention ablation (+0.85 [0.30, 1.35], dev) | medium |
  | `explore/architecture-study` | 1 (plus `main`'s commits) | `ARCHITECTURE_FUTURE.md` (already imported); prototype P1b, value reweighting inside the enumerator: "never fewer solves, 1.68× fewer executions, no extra depth" (dev) | medium |
  | `explore/neuromorph` | 13 | NEUROMORPH bench, Brian2 parity; **NM-SIM-1b refuted** (the biological circuit is worse than random rewirings and abstract hashes, at about 800× the cost) | low for search |
  | `main` | 101 | website and product work; no `exnihilo/` code changes against the import | none |

## 2. The matrix (search, abstraction and self-improvement capabilities)

| capability | origin (commit / branch) | validation evidence | REI equivalent | implemented | validated | integrated | **active in AB-2** | missing / note | recommended action |
|---|---|---|---|---|---|---|---|---|---|
| **PULSAR** fast paths M1, M3, M3b, M5 (`accelerated` profile) | `586b6fe` → merged; in `18a1510` | ×4.62 enumeration, ×5.40 Genesis wake; fixed 10 s: 61 → 103 and 63 → 107 valid (PULSAR.md, RESULTS) | `exnihilo/pulsar.py` | yes | yes | yes (`pulsar.profile`) | **yes in AB-2** (OFF in AB-1 and A1, the library default) | M2 struct-cache, M6 and M7 are `experimental`, not in the profile | make `accelerated` the REI default; test whether M2 is safe with higher-order operators |
| **PROP-0** bidirectional search with hand-written witnesses | dev; in `18a1510` | 144 → 173 valid (+20 %), development families | `backward.py`, `witnesses.human_witnesses` | yes | dev | yes (Genesis) | no (AB-2 used the acquired set) | — | a hand ∪ acquired arm |
| **PROP-1A** acquired, certified witnesses | in `18a1510`; archive `4dd72670…` | 359 → 611 of 800 (fresh generator families); **sealed independent 46 → 99 of 166** (PREREG_PROP1A, PROP1A_EXT) | `witnesses.load_archive`, `Genesis.reason('bidirectional')` | yes | **sealed** | yes | **yes** (15 active witnesses, AB-2 `full`) | witnesses certified on A3; none for the A4/A5 operators (`d_nsort`, `d_div`, `d_every2`, `d_scan`) | acquire witnesses for the new operators (AB-3 candidate) |
| **PROP-1B** witness-guided discovery of new witnesses | `claude/prop1b-37a57e`, in `18a1510` | discovery **27 → 54 of 69** (pilot 1), 20k candidates; OURO-DEV2: 92 vs 36 (2.6×) at matched CPU. **Downstream headroom absent** (RESULTS OURO-DEV2) | `examples/prop1b_discover.py`, `ouro_dev2.py` | yes | dev pilots | **no** (runner only) | **no** | an access policy is needed: adding many witnesses raises budget exhaustion | use it for acquiring witnesses for A5 operators; measure downstream solves, not discovery counts |
| **SHARE-0** operator-length index (selector `sel1gi`) | in `18a1510` | removes the second-generation cost: 570,773 → 118,229 operations on the losses (RESULTS SHARE-0) | `backward.Selective(index=True)` | yes | dev | yes (`selector='sel1gi'`) | **no** (AB-2 used `selector='all'`) | — | switch on with acquired witnesses; check reach |
| **SEL-1** selective witness activation | in `18a1510` | "partial, not yet a credible deployment architecture" | `backward.Selective` | yes | partial | yes | no | guard bug fixed post hoc | keep off |
| **SCHED-1** protected, resumable reasoning schedules | in `18a1510` | validated: exact resumption; fixed-time results in RESULTS SCHED-1 | `schedule.py`, `Genesis.reason('scheduled')` | yes | yes | yes | **no** (AB-2 re-coded W20R by hand) | — | replace AB-2's hand-coded bidir with `reason('scheduled')` |
| **decompose-v1** goal-directed decomposition with dynamic body synthesis | `explore/invention-engine` (§69.9) | **COMP-1 (pre-registered, 240 tasks): DEC-v2 156 vs ST-v2 137, McNemar p = 0.0019**; EXT-2: 35 of 120 vs plain 14 | `exnihilo/decompose.py`, `reasoning` peer `decompose-v1` | yes | **pre-registered** | yes | **no.** AB-2's `deduce.py` is a narrower re-implementation (no aggregates, no head/last goals, no observational-equivalence body streams) | — | **use decompose-v1 instead of `deduce.py`**, or ablate them against each other |
| **decompose-v2 + COGITO v0** (conditional bodies, stateful, deliberation) | §70.2 | development only | `decompose2.py`, peer `decompose-v2` | yes | dev | yes | no | — | ablate |
| **scheduled-best-v1** (typed forward with row pools, backward witnesses, folds, numeric, library) | §68 | EXT-2: 27 of 120 vs plain 14 | peer `scheduled-best-v1` | yes | yes (EXT-2) | yes | no | — | part of REI-best |
| **REI-best-d-v1 / BESTD-v2** portfolio: MAC/FAC 25 %, concept graph 15 %, decompose-v1 60 %; language v2; in-stream memory | §68-69; **recorded in lineage checkpoint 14** | **EXT-2 (pre-registered, Kimi tasks): 38 of 120** (plain 14; qwen3:4b 53). COMP-1: 164 of 240 | `reasoning.solve(plan=BESTD)`, `rei_best_dev.py` | yes | **pre-registered** | yes (lineage) | **no. AB-1 and AB-2 bypassed REI's own canonical configuration** | — | **adopt it as REI's default solver**; development comparison in §3 |
| **language v2** (positional operators, **`d_nsort` numeric sort**) | §69.1-69.2 | EXT-2 configuration | `exnihilo/positional.py` (`installed()`, default off) | yes | yes (EXT-2) | opt-in | **no.** AB-1/AB-2 re-added a numeric sort in A4 | the base `sort` text-order defect is recorded as a MIRROR candidate in RESULTS | use `positional.installed()`; retire A4's duplicate |
| **elempool v2** (element-function pools) | §69.7 | COMP-1: +4 against 1 on top of decomposition (p = 0.38) | `elempool.py` (default off) | yes | weak | opt-in | no | "superseded by decompose-v1 dynamic bodies" | leave off |
| **kernel strict-operators** | §? (invention engine) | about 4 % fewer candidates at matched time | `strict.py` | yes | dev | opt-in | no | — | low priority |
| **MAC/FAC retrieval / in-stream memory** | semantic-cognition | EXT-2 R3: +1 (in-stream); COMP-1: BESTD's lead came from MAC/FAC on a suite with shared parts | `macfac.py`, `semantic_memory.py` | yes | dev / EXT-2 | yes (REI-best) | **no** | — | part of REI-best |
| **library learning (Genesis knowledge, protected portfolio)** | foundations | CA2 confirmed (+9 of 60, sealed Codex family) | `knowledge.py`, `Genesis.reason('portfolio')` | yes | **sealed** | yes | **no.** AB-1/AB-2 use their own compressor (`ab1v2.py`) | Genesis's compressor needs recurrence ≥ 2; AB's keeps whole solutions | reconcile: one library mechanism, with recursion tested |
| **multi-hole (parameterized) abstractions** (H18-lite) | `explore/multihole` (**not imported**) | development pilot only | none | **no** | dev | no | no | AB libraries cannot hold "map with a hole" | import with provenance; pilot on G0 |
| **structural scaffolding** | `explore/scaffolding` (**not imported**) | dev pilots | none | no | dev | no | no | — | import; compare with decompose-v1 |
| **Σ2 structured synthesizer** (typed lexical goals, closures, shared resumable subgoal graph, θ intervals, if-split) | §73.1, in `18a1510` | 36 vs 37 of 40 against exhaustive search at small sizes (a check on development targets); reaches 13-node programs. CUMULUS headroom with an oracle library: 7 of 10 (§73.4; **tests not re-run, paused**) | `sigma2_synth.py` (**Σ2 language, not REI's list DSL**) | yes | dev | **no** (Σ2 is a separate substrate) | no | not connected to REI's main DSL | decide whether REI's core moves to Σ2 (owner decision; ADR) |
| **OB2 certified laws** | in `18a1510` | skip about 11 % of executions; **no solve gain** (OB2-F) | `ob2_laws.py` | yes | negative for solves | no | no | — | leave off |
| **OUROBOROS link 1** (Cosmos → Genesis) | PROP-1A | confirmed (above) | as PROP-1A | yes | sealed | yes | yes (via witnesses) | — | — |
| **OUROBOROS v0** (does the improved Genesis improve the next discoveries?) | protocol draft, OURO-0 dev pilot | not frozen; "witness route to OUROBOROS suspended" (Astra, 2026-12-03) | `ouro0_dev.py` | yes | no | no | no | OURO-ACQ sealed confirmation exists on an unmerged branch, **never run** | candidate AB-3 design input |
| **EVENT HORIZON** representation acquisition | in `18a1510` | EH2-0 oracle diagnostic: raw 9 → oracle E/D 82 of 88 (upper bound); EH2-A **blocked on a design decision, no registered run** | `eh2a_*.py` | yes | oracle only | no | no | — | later |
| **COSMOS law discovery / value predictor** | in `18a1510` | RS1 confirmation **failed**; value predictor experimental | `cosmos.py` | yes | negative | — | no | — | — |
| **guidance (mined predicates, OB1)** | in `18a1510` | **OB1 closed negative**; `guidance.mined-predicates` rejected | — | yes | negative | — | no | — | do not revive without a new idea |
| **value reweighting inside the enumerator** (P1b) | `explore/architecture-study` (**not imported**) | never fewer solves, 1.68× fewer executions, no extra depth (dev) | none | no | dev | no | no | — | AB-3 baseline candidate for learned guidance |
| **QUASAR** tensor networks | `claude/exciting-vaughan-47d7b4` | Q1: no headroom at equal compute | — | — | negative | — | no | — | none |
| **MBX** mushroom-body associative learner | Automata `main` `198eb531`, `research/mbx/` (**not imported**) | **negative** (`docs/benchmarks/mbx-v0.md`): final accuracy MBX v0 0.878, v1 0.837, kNN 0.820, **LinUCB 0.897**; kNN learns fastest from one example (0.563) and runs 8× faster. **Never tested on search** | none | no | negative (procedure selection) | no | no | — | if AB-3 tests learned search guidance, import verbatim with provenance and include kNN, LinUCB, frequency and P1b as baselines |
| **NEUROMORPH** | `explore/neuromorph` (**not imported**) | NM-SIM-1b **refuted** | none | no | negative | — | no | — | none |

## 3. The actual ceiling (development family G0 only; no sealed set)

Run: `experiments/AB-2-search-reach/audit_reibest_dev.py`, set up as `engine/examples/rei_best_dev.py` does it:
- lineage checkpoint 14;
- PULSAR accelerated;
- language v2;
- the taught memories (G3 corpus and lessons);
- in-stream memory.

Tasks ran in curriculum order at 10 s each. Result: `experiments/AB-2-search-reach/results/G0-reibest-audit-dev.json`.

| arm (G0, development family) | L0 /12 | L1 /12 | L2 /20 | L3 /19 | controls /10 |
|---|---|---|---|---|---|
| REI-best (BESTD-v2, in-stream memory) | 10 | 7 | 0 | 0 | 0 |
| REI-best without in-stream memory | 10 | 2 | 0 | 0 | 2 |
| decompose-v1 alone (language v2) | 10 | 2 | 0 | 0 | 3 |
| AB-2 `full`, no library (`results/G0-ab2loop-dev.json`) | 11 | 10 | 1 | 1 | 2 |
| AB-2 `full:recursive` (same file) | 11 | 10 | 14 | 7 | 2 |

**Reading (development only, one family).**
- On this material, Ex Nihilo's canonical REI-best is **not** stronger than AB-2's combination.
  - Its in-stream memory helps at L1 (7 against 2), but it composes nothing at L2 or L3.
  - AB-2's recursive library is what reaches L2 and L3.
- **Strong caveat.** AB-2's substrate operators (cumulative sum, every-other) and `deduce.py`'s choices were made
  after looking at G0 and F0, so G0 favors AB-2. On EXT-2's independent material REI-best was the strongest
  configuration (38 of 120).
- The honest conclusion: the two lines are **complementary**.
  - REI-best brings memory retrieval, decompose-v1's aggregates and head/last goals, scheduled-best and a
    pre-registered track record.
  - AB-2 brings the recursive library and data-derived constants.
- **The next step:** test REI-best as the solver inside the recursive loop, against AB-2 `full`, on fresh development
  families that neither was tuned on.

## 4. Findings

1. **REI's own canonical configuration was bypassed.** Lineage checkpoint 14 records `rei-best-d-v1`. AB-1 and AB-2
   instead ran AB-built solvers on a reference profile, and AB-2 rebuilt a narrower decomposer (`deduce.py`) and
   re-added a numeric sort (A4) that language v2 already had.
2. **Dormant by default.** The engine's defaults leave most validated capabilities off:
   - PULSAR uses the `legacy` profile;
   - `Genesis.reason` defaults to `portfolio`, with selector `all`, not the validated `sel1gi`;
   - language v2, elempool and strict operators are opt-in context managers.

   Anything that calls the engine without selecting them gets the slowest, narrowest REI.
3. **PROP-1B is present, but only as a runner.** Its lesson matters for AB-3: more witnesses did not mean more solves
   (OURO-DEV2: downstream headroom absent).
4. **Never imported:** multi-hole abstractions, structural scaffolding, value reweighting (P1b), MBX, and the OURO-ACQ
   sealed confirmation.
5. **AB-2's claim stands as recorded** ("better search plus recursive learning compounds on fresh families"). It did
   not use REI's canonical solver, but on the one development family checked (§3), REI-best alone composes nothing
   beyond level 1. The recursive library is what adds levels 2 and 3, so the two are complementary rather than one
   superseding the other.

## 5. Recommended actions (before AB-3; owner to approve)

1. **One REI entry point.** Make `reasoning.solve` with REI-best (lineage checkpoint 14), the `accelerated` profile
   and language v2 the default solver in this repository, and route AB-style runners through it.
2. **Development ablation on new development families** (not G0 or F0, which AB-2 was tuned on): REI-best vs AB-2
   `full`, each with and without the recursive library, plus a merged solver (REI-best's peers plus `deduce.py`'s
   constants). Then decide which solver the loop uses.
3. **Import with provenance:** `explore/multihole` (parameterized abstractions), `explore/scaffolding`, P1b value
   reweighting, and MBX (Automata `research/mbx/`). Imported dormant, each to be ablated before adoption.
4. **Witnesses for the A5 operators** via PROP-1B's machinery, measured on downstream solves.
5. **Owner decision:** whether REI's core moves to the Σ2 language with its structured synthesizer (CUMULUS), which
   is the deeper architecture the owner described.
6. **AB-3 only after 1-4,** with fresh sealed families (all F, G and H sets are spent).
