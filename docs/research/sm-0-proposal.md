# SM-0: state machines, REI's first reasoning domain beyond integer-list transformations

**Result (added after the screen, nothing above changed):** `experiments/SM-0/RESULT.md`. GO for SM-1; the first
ability by rule 6.2 is predict (H 8, against learn 5 and plan 7); 7 of 55 hidden-valid at 1� and at 4�, all arithmetic
shortcuts.

Draft, 2026-12-20. Approved as P1 by Astra and the owner on 2026-12-20. Branch `claude/sm0-state-machines-1be56b`, from
`main` at `1ffbb03` (v7 accounting, NATIVE-3 merged). This document is deliverable 1. It was committed **before** any
row of the SM-0 headroom screen was read. The go rule for SM-1 (section 6.2) and the failure-classification rule
(section 6.3) are therefore fixed in advance. The expressibility counts in section 3 come from the generated material and
the kernel alone (`experiments/SM-0/refs.py`), not from REI's behavior.

Sources read: `docs/research/development-track-proposal.md` (sections 1 and 5), `docs/status/2026-12-20-overnight.md`,
`docs/research/lit-review-development.md` (paper branch; it covers curricula, development and library learning, and
has no section on automata learning), `rei/induce.py` (MBX branch at `17ad059`) and `rei/const1.py` (const-compose
branch). The engine is unchanged; nothing under `D:\automata-eval\` was opened.

## 0. Summary

| question | answer |
|---|---|
| Can the task format stay unchanged? | Yes. Actions, states and observations are flat lists of small integers. The start state is always 0, which matches `e_scan2`'s initial registers `[0, 0]` |
| Which abilities are expressible today? | Learning a transition function (T) and horizon-1 control (C1): yes for arithmetic and conditional machines. Prediction with hidden state (P, O): yes for arithmetic and conditional machines, at the caps' edge. Multi-step planning (C2): no; the language has no search |
| What binds? | **Fuel** (256 node visits per execution) more than nodes or depth. A transition body is evaluated once per step, and `d_ifn` evaluates both branches. Table-like machines (locks, random machines) exceed fuel even at length 9 |
| Minimal new primitives (justified in 3.3) | (1) `e_bfs`, bounded breadth-first search over a transition body, for planning; (2) a **table literal** (a list-valued constant), extending CONST-1's compact literals. Each is general, needs no kernel change and is measured here as a prototype only |
| Relation to LANG-2b | When the state is supervised (T, C1), a task yields LANG-2b's local constraints directly: rows (previous state, action) → next state. One new structural hypothesis ("scan with observed state") reuses `synthesize` unchanged |
| Relation to CONST-1 | Compact literals cut nodes and fuel. A table literal is the list-valued version of switch A, and table completion is constraint induction (switch C) for a table-valued hole |
| Material | 6 development families (D1-D6, 13 machines, 55 tasks) generated here and open to implementers. Confirmatory families are authored blind by a subagent, with the main session as custodian; this session never reads them |

## 1. Goal and Astra's requirements

SM-0 asks whether REI's existing shared solver and learning framework can be pointed at sequential, hidden-state
reasoning, and what it lacks. It is a design and headroom study on development material. It builds no new solver
component.

| Astra's requirement | how SM-0 meets it |
|---|---|
| hidden state, sequential dependencies, action-dependent transitions, delayed consequences | the output at step t depends on a state carried over every earlier action. In P only the final state is shown. In O states are seen only through a many-to-one output map. In lock machines one wrong action undoes earlier progress |
| distinguish (1) learning a transition function, (2) prediction, (3) planning | five task formats (section 2) on the **same** machines: T learns δ with every transition supervised; P and O predict with latent intermediate states; C1 and C2 plan. T, P and O share identical action sequences, so their differences are due to supervision alone |
| use the existing solver and learning framework | every task is an ordinary `{id, level, cases, hidden}` task solved by `Rei.solve`; solutions are ordinary programs that `learn` and `consolidate` can keep (section 5.4) |
| new primitives minimal, general, justified | two are proposed (section 3.3), neither is built into REI here, and each comes with the alternatives considered and the measurement that motivates it |
| keep the integer-list substrate as a regression suite | every SM-1 arm must pass a switch-off identity check and a no-loss gate on the existing 592-task dev screen (section 6.4) |

## 2. Task formats

All values are flat integer lists. States are 0..Q-1, actions 0..A-1, observations 0/1. Each machine starts in state 0,
and the start state is not part of the input.

| format | ability | input | output | what is hidden |
|---|---|---|---|---|
| **T** | learn | actions a_1..a_n | states s_1..s_n | nothing: every transition (s_{t-1}, a_t) → s_t is supervised |
| **P** | predict | actions a_1..a_n | [s_n] | every intermediate state: δ must be inferred from delayed consequences |
| **O** | predict | actions a_1..a_n | λ(s_1)..λ(s_n) | the state itself; it is seen only through a two-valued Moore output λ |
| **C1** | plan (horizon 1) | states s_1..s_n, each one action from the last | a_1..a_n, the smallest action with δ(s_{t-1}, a) = s_t | nothing; this is the inverse model, planning one step ahead |
| **C2** | plan | [start, target] | the canonical plan: the shortest action list, lexicographically smallest among the shortest | nothing in the input; the solver must search the machine |

Examples (D3, `reset5`: 0 no-op, 1 increment mod 5, 2 reset):

```
T   [0, 1, 1, 0, 2, 0, 0, 2, 0] -> [0, 1, 2, 2, 0, 0, 0, 0, 0]
P   [0, 1, 1, 0, 2, 0, 0, 2, 0] -> [0]
O   [0, 1, 1, 0, 2, 0, 0, 2, 0] -> [0, 0, 0, 0, 0, 0, 0, 0, 0]       (lambda = [s == 4])
C1  [0, 1, 2, 2, 0, 0, 0, 0, 0] -> [0, 1, 1, 0, 2, 0, 0, 0, 0]
C2  [3, 4] -> [1]
```

**Evidence.** Each task has 8 visible cases of length 4-9 and 12 hidden cases of length 4-9 that never repeat a
visible input. A separate set of 12 long hidden cases (length 12-16) is stored in `sm.hidden_long` and reported
separately as a length-generalization test, because fuel caps it (section 3.2). Final states are balanced across
reachable states in every set (rejection sampling against quotas), so no set is dominated by one state, as random
locks would otherwise be. Visible sequences are chosen, best of 200 draws, to exercise every reachable (state, action)
transition; the achieved coverage is recorded per machine (1.0 for 11 of 13 dev machines, 0.93 and 0.94 for the other
two). C2 uses all ordered pairs s ≠ t with a plan of at most 8 actions: 8 visible, the rest hidden (at most 12; at
least 4). C2 is generated only for machines with at least 4 states.

**Why these formats separate the abilities.** One machine yields up to five tasks. T and P differ only in how much of
the same trajectory is labeled. O hides the state behind λ. C1 inverts δ. C2 composes δ under search. A learner that
solves T but not P has δ but cannot infer latent state. One that solves T and P but not C2 can model but cannot plan.
Per-machine profiles across formats are the unit of analysis, not pooled solve rates.

**Why canonical outputs for planning.** REI accepts a program only if it reproduces every visible output exactly
(`rei/solver.py:_fits`), so a visible case needs one right answer. The canonical plan (breadth-first, actions in
increasing order) makes C2 a function. Validity of any plan that reaches the target (evaluator-side simulation) is
reported as a secondary measure in SM-1.

**Not included in SM-0 (later levels):** Mealy outputs λ(s, a); interleaved histories ([a_1, o_1, a_2, o_2, ...] →
next observation, which `d_every2` could split); goals given as a property (reach any state with λ = 1).

## 3. Expressibility today

### 3.1 Reference programs

`experiments/SM-0/refs.py` builds, for every dev task, the smallest program it can find in REI's current language
(language v2, REI's extras, A3 and `h_map`/`h_filter`). Candidates are family-specific arithmetic forms plus a generic
decision-tree encoder over the transition table (nested `d_ifn(d_gt(var, c), hi, lo)` by dynamic programming over
sub-rectangles, with don't-cares merged). Each is verified on every visible and hidden case in the kernel. These sizes
are upper bounds: REI may find smaller programs (for example, parity as `h_map(d_mod(x, 2), d_scan(x))`, 7 nodes).

Shapes (the `e_scan2` body receives `[s0, s1, x]`; `S0 = d_head(input)`, `S1 = d_nth(input, 1)`, `X = d_last(input)`):

| format | program |
|---|---|
| T | `e_scan2(pair(δ(S0, X), 0), input)` |
| P | `d_single(d_last(T))` |
| O | `h_map(λ(input), T)` |
| C1 | `e_scan2(pair(g(S1, X), X), input)`; register 1 carries the previous state, g is the inverse model |
| C2 | `e_bfs(δ(d_head, d_last), d_snoc(input, A))`, which needs the prototype primitive of 3.3 |

Examples: parity T is 13 nodes; the reset counter T is 21 nodes, matching the development-track proposal's local probe.

Counts on the 55 dev tasks (within all caps = at most 48 nodes, depth at most 9 and fuel at most 256 on every visible and
hidden case):

| format | tasks | within caps, current language | ... with CONST-1 literals | ... with a table literal | long hidden within caps, current / literals / table |
|---|---|---|---|---|---|
| T | 13 | 8 | 9 | 13 | 4 / 7 / 13 |
| P | 13 | 7 | 8 | 13 | 4 / 6 / 13 |
| O | 11 | 4 | 6 | 11 | 0 / 2 / 11 |
| C1 | 13 | 8 | 10 | 13 | 3 / 4 / 13 |
| C2 | 5 | 0 (4 with `e_bfs`) | 0 (5 with `e_bfs`) | 0 (5 with `e_bfs`) | not applicable |
| **all** | **55** | **27 (31 with `e_bfs`)** | **33 (38)** | **50 (55)** | |

By machine class, in the current language: arithmetic machines (parity, mod-k) are expressible in every format (T and
P 13-15 nodes, O 23). Conditional machines (reset, saturating, track, symbol parity) are expressible in T (16-22 nodes)
and mostly in P and C1, but O sits at the fuel edge (255-264). Table-like machines (locks, random machines) are
expressible in none of T, P or O: the bodies are 31-80 nodes and need 263-696 fuel at length 9.

### 3.2 What binds: fuel, not search caps

CAP-1 found that the kernel caps do not bind list tasks. For state machines they do, and fuel binds first. Of the 24
dev tasks that are not within the caps in the current language, fuel is a binding cap for 22, nodes for 12 and depth
for 4. Two kernel facts cause this:
1. a higher-order body is evaluated once per element, so fuel use grows as body size × sequence length;
2. `d_ifn` is an ordinary operator, so the kernel evaluates both branches before choosing one
   (`cosmos.execute`, `args=[ev(a, v) ...]`). Conditional bodies therefore pay for every branch at every step.

Consequences:
- **Length generalization is capped** by fuel/body size, not by learning. The 21-node reset counter is correct for
  every length but runs out of fuel after about 13 steps. Its long hidden cases fail for this reason alone. This is why
  the primary hidden set uses lengths in the visible range and the long set is reported separately.
- **Compact literals (CONST-1 switch A)** make each constant one node and one fuel step, inside the body and so at
  every step. That adds 6 within-caps tasks.
- **A table literal** turns any machine into `d_nth(TABLE, S * A + X)` (9-node body; T 13 nodes, O 17). All 55 tasks,
  including every long case, fit within the caps.

### 3.3 Proposed primitives (minimal, general; prototypes for measurement only)

| primitive | what it is | why it is needed | why it is minimal and general | alternatives considered |
|---|---|---|---|---|
| **`e_bfs`** (higher-order, `installed()` layer like `positional`) | `e_bfs(body, [start, target, n_actions])`: breadth-first search with actions in increasing order, at most 8 actions and 64 states; the body is a transition function `[s, a] → s'`; returns the canonical plan or refuses | Multi-step planning is search. REI's programs are total, fuel-bounded functions with no search construct, so a plan's length and content cannot be computed from [start, target] except by closed forms that exist only for special machines (development-track proposal 5.1 made the same point for constraint puzzles) | One operator. It takes any deterministic transition body, so it is not tied to a family. Its body is the same δ that T learns, so the planner reuses the learned model instead of a separate planning module. Body calls run through the kernel evaluator and are charged as fuel and visits like any higher-order body | (a) a closed-form policy per family: not general, and not expressible for most machines. (b) external planning by the evaluator: violates "one shared solver". (c) `e_fix`-based iteration: cannot branch over actions. (d) a general `e_search` over list states: larger than needed; revisit for EDEN |
| **table literal** (zero-arity list constant; extension of CONST-1 switch A) | one node whose value is a constant list of small integers, so that `d_nth(TABLE, index)` is a lookup | Transition tables are data, not computation. Today a constant list must be built element by element with `d_cons`/digit trees, and a table-like δ must be written as nested `d_ifn`, which exceeds fuel (3.2) | It adds no new operation, only a constant: the list-valued version of CONST-1's `c_<n>`, with the same scoped installation and the same storage rule (expanded when the expanded form fits the caps, otherwise counted). It applies to any lookup, not only to machines | (a) raise fuel (CAP-1 profile 48/9/1024): helps length but not nodes, and makes every program pay; (b) a lazy conditional: needs a kernel change (the kernel evaluates arguments eagerly); (c) arithmetic encodings of tables: large and brittle |

**Description length, not size alone.** With a table literal, an arithmetic machine also has a 13-node table program.
Ordering hypotheses by nodes alone would tie it with the arithmetic form, and the table program does not generalize to
unvisited transitions. CONST-1's description length (nodes + λ × bits of the constant) is the natural ordering: a 15-entry
table pays for its bits, so the arithmetic form wins when both fit. This must be fixed in SM-1's preregistration, not
tuned on results.

Neither primitive is used by REI in the SM-0 screen. `experiments/SM-0/prims.py` implements `e_bfs` only so that
`refs.py` can measure C2 reference sizes. Adopting either one is a separate, preregistered decision with native parity.

## 4. Generator design

`experiments/SM-0/machines.py` (families) and `tasks.py` (conversion). A machine is plain data:
`{family, params, Q, A, delta[Q][A], lam[Q] or None}`, start state 0.

| family | Q | A | transition | class |
|---|---|---|---|---|
| parity | 2 | 2 | (s + x) mod 2 | arithmetic |
| modk | k | A | (s + x) mod k | arithmetic |
| symparity | 2 | 3 | (s + [x = j]) mod 2 | conditional |
| reset | k | 3 | 0 if x = 2, else (s + x) mod k | conditional |
| satreset | k | 3 | 0 if x = 2, else min(s + x, k − 1) | conditional |
| track | k | 3 | clamp(s + x − 1, 0, k − 1) (left, stay, right; walls) | conditional |
| lock | L + 1 | A | L if s = L; s + 1 if x = code[s]; else 0 | table |
| random | Q | A | uniform random table, strongly connected, minimal under a random two-valued λ, relabeled canonically | table |

Controls built in:
- **Canonical labels.** Random machines are relabeled in breadth-first discovery order from state 0, so labels carry no
  information beyond structure. Arithmetic families keep their natural labels, because the natural label is part of
  their structure: a counter's state is its value.
- **Minimality.** Moore minimization is recorded per machine (`minimal_Q`); random machines must be minimal.
- **Strong connectivity** for random machines, so that no absorbing sink trivializes a task. Locks have one absorbing
  state by design.
- **Balanced evidence and coverage** (section 2).
- **Deterministic seeds.** Rebuilding gives byte-identical files (`dev/SM0-D*-io.json`, `-src.json`).

**Difficulty axes**, each a generator parameter:

| axis | range in dev | expected effect |
|---|---|---|
| states Q | 2-6 | table size; plan length |
| actions A | 2-3 | table size; branching for C2 |
| transition structure | arithmetic < conditional < table | body size and fuel (3.1) |
| supervision | T (full) < O (through λ) ≈ P (final only) | latent-state inference |
| delay | locks: progress is undone by one wrong action | long-range dependence |
| length | visible 4-9; long hidden 12-16 | fuel and length generalization |
| evidence | 8 visible cases; transition coverage | identifiability (6.3) |
| plan depth | 1-5 actions in dev | search needed for C2 |

Dev set: D1 parity and symparity; D2 modk (3, 2) and (5, 3); D3 reset 3, reset 5, satreset 4; D4 track 6; D5 two
3-symbol locks (A 2 and 3); D6 three random machines (3×2, 3×3, 4×2). That gives 13 machines and 55 tasks: T 13, P 13,
O 11, C1 13, C2 5. Levels follow REI's 0-3: T arithmetic is L0; conditional T and arithmetic P and C1 are L1; O and
conditional P are L2; table P and O and every C2 are L3.

## 5. Relation to LANG-2b, CONST-1 and the store

### 5.1 LANG-2b body induction (`rei/induce.py`)

I1 builds a higher-order body from local constraints: for each structural hypothesis it extracts rows (body inputs →
target element) from the visible cases and calls `synthesize(rows, targets, grammar, budget)`. State machines fit the
same interface:
- **T, "scan with observed state":** rows `(s = previous target element, or 0; x = input element) → target element`.
  Reconstruction: `e_scan2(pair(body[s := d_head, x := d_last], 0), input)`. This is one new `Hypothesis` with shape
  `same`. Its reliability test is LANG-2b's own (functional rows, at least 4).
- **C1, "scan with previous input":** rows `(p = previous input element, or 0; n = input element) → target element`.
  Reconstruction: `e_scan2(pair(body[p := d_nth(., 1), n := d_last], d_last(input)), input)`.
- **P and O give no rows**, because the intermediate states are latent. A second step must first complete the latent
  states. The natural mechanism is exact table completion: a depth-first search over transition-table cells in order of
  first use, consistent with the visible cases (classical exact automaton identification; this is general knowledge, not
  checked against a source in this pass). It yields rows that `synthesize` can turn into a body, or a table for the table
  literal.
- **Grammar.** I1's frozen body grammar has + − × mod div abs and no conditionals, so it covers arithmetic machines.
  Conditional machines need an equality indicator or binary min/max. `experiments/SM-0/diag.py` measures both grammars
  on the dev rows, as a diagnostic.
- **C2** needs `e_bfs` plus a δ consistent with the visible plans; table completion with a plan-optimality check is the
  analogous inference.

### 5.2 CONST-1

- Switch A (compact literals) reduces nodes and, more importantly here, fuel: a constant inside a scan body is
  re-evaluated at every step.
- The table literal is switch A for a list-valued constant, with its storage rule.
- Table completion is constraint induction (switch C) for a table-valued hole: the visible cases constrain the cells,
  and only consistent tables are instantiated and verified.
- CONST-1's description length should order table programs against arithmetic ones (3.3).

### 5.3 COMPOSE-1, STORE-GAP

Not needed for SM-0. Two-branch composition plays no role in the formats above. `e_scan2`, `h_map`, `d_single` and
`d_last` are all in the environment REI's own stages share (CAPABILITY-0), so SM programs are storable today. STORE-GAP
does not apply unless REI-best finds them with REI-best-only operators; the screen records `via`.

### 5.4 What carries across abilities (for SM-1)

A T solution is a list → list program, so `learn`/`consolidate` can keep it. A P solution is one or two structural steps
above it (`d_single(d_last(T))`), so a library entry from T makes P a short chain for deduce. The δ body itself is a
list → number function, which today's library cannot keep (it keeps only list → list entries, `rei/solver.py:590`).
Reusing a learned δ inside `e_bfs` therefore needs either keeping T as an entry and extracting its body, or I4's
"acquired number abstractions". This is the cross-ability transfer question for SM-1 streams (6.4), and it is flagged,
not solved, here.

## 6. Metrics, baselines and preregistration

### 6.1 SM-0 headroom screen (this deliverable; development, diagnostic)

- **Configuration.** REI's default at `1ffbb03` (named abstractions, recursive library, semantic memory on, CTX off,
  REI-best BESTD). Each task is solved from the same fixed pre-task state (a new REI, memory corpus preloaded, empty
  library), in its own `exam()`, with nothing learned. A fresh v7 meter is used per solve. The backend is the Python
  reference locally (native3 on Verda; v7 makes them equivalent by Gate 0).
- **Arms.** B0 at 10 reference seconds (1×). B0 at 40 (4×) is **a diagnostic only**: extra compute is not a baseline to
  adopt.
- **Measures**, per format and class:
  - visible fit;
  - hidden-valid (primary);
  - long-hidden valid;
  - wrong fits (visible fit, hidden fail);
  - `via`, program size, work units, exhaustion.

### 6.2 Go rule for SM-1 and choice of the first ability (fixed before the screen was read)

Definitions, on the 55 dev tasks:
- E_a = tasks of ability a with a within-caps reference in the **current** language (from 3.1: learn 8; predict 11;
  plan 8, since C2 counts 0 without `e_bfs`).
- S_a = tasks of ability a solved hidden-valid by B0 at 1×.
- S4_a = the same at 4×.
- Headroom H_a = |{expressible tasks not solved at 1×}|.

Rules:
1. **Go for SM-1** if the total headroom H = Σ H_a ≥ 8, and compute does not close it: S4 − S1 ≤ H / 2 (summed over
   abilities). If H < 8, the current core already reaches most of what it can express. SM-1 then starts from the
   representation primitives (3.3) instead of induction, and is redesigned before any preregistration.
2. **First ability to target:** the ability with the largest H_a whose SM-1 mechanism needs **no** new primitive (learn
   via the observed-state hypothesis; predict via table completion plus `synthesize`). Ties go to learn, because predict
   and plan build on δ. Planning cannot be first under this rule, since C2 needs `e_bfs`. If C1 alone has the largest
   headroom, that is reported, but the rule still applies to the ability as a whole.
3. **Tasks solved without a within-caps reference** (REI finding a program outside my reference forms) count toward S
   and are listed. They mean the references are upper bounds, not that the rule changes.

### 6.3 Failure classification (fixed before the screen was read)

Every task not solved hidden-valid at 4× gets exactly one label, by precedence:
1. **evidence**, for P and O: `diag.py`'s exact identification finds that the visible cases do not determine the
   machine, that is, the first consistent machine at the minimal state count fails the hidden cases. No learner could
   be expected to generalize from this evidence. This is a property of the material, reported to fix the generator.
2. **missing primitive**: C2 (no constructor for a variable-length plan in the current language).
3. **representation**: no within-caps reference in the current language (binding cap recorded: nodes, depth or fuel).
4. **search reach**: a within-caps reference exists but was not found. Subdivided by reference size (≤ 15 nodes or
   larger) and by whether LANG-2b's `synthesize` finds the body from supervised rows (T and C1 only;
   `diag.py induce`).

Wrong fits are counted separately, as **overfit** (identifiable evidence) or **evidence** (not identifiable).

### 6.4 SM-1 preregistration skeleton (to be frozen after SM-0; numbers are proposals)

**Question.** Does a minimal state-machine mechanism inside REI's shared solver raise hidden-valid solves on
**blind-authored** state-machine families at equal work, per ability, without harming the integer-list regression suite?

**Arms** (all v7, 10 reference seconds, native3 where coverage is complete, otherwise the Python fallback):

| arm | contents |
|---|---|
| B0 | REI's default at the freeze commit (LANG-2b I1 on if adopted by then) |
| B0×4 | B0 at 40 s: diagnostic, reported, never a bar |
| M1 | B0 + LANG-2b with the two SM hypotheses (observed-state scan, previous-input scan); grammar as frozen at the SM-1 freeze (I1, or I1 + equality indicator if section 6.2's diagnostic supports it) |
| M2 | M1 + latent-state table completion (bounded DFS, charged as `generated`/`executed`/`visits_logical`) feeding `synthesize` for P and O |
| M3 | M2 + compact literals (CONST-1 A) + table literal, ordered by description length |
| M4 | M3 + `e_bfs` installed + plan-consistent table completion (C2) |

**Material.** Confirmatory pool SMC (section 7): 6 blind-authored families, about 24 machines and 110 tasks (T, P, O
and C1 for every machine; C2 where Q ≥ 4).

**Primary outcome.** Hidden-valid solves per ability: learn = T; predict = P + O; plan = C1 + C2.

**Gates** (each Mx against max(B0, the previous arm), so every component must add something):
1. **Ability gain:** for the targeted ability, Mx − B0 ≥ +6 of about 24-48 tasks, with the exact one-sided sign test on
   discordant tasks p ≤ 0.05 (Holm across the abilities claimed).
2. **No ability loss:** Mx − B0 ≥ −1 on every other ability.
3. **Generalization:** wrong fits Mx ≤ B0 + 2. Long-hidden validity is reported, never gated (it is fuel-bound for B0).
4. **Beats compute:** Mx at 1× ≥ B0×4 on the targeted ability. This is the bar LANG-2b I1 met, and it shows
   construction rather than time.
5. **Regression suite** (integer-list substrate): with every SM switch off, the 592-task dev screen (const-compose's
   `screen.py`) is identical to B0, 592/592. With the switches on, hidden-valid ≥ B0 − 2 (B0 = 114 at accounting v6;
   re-baselined under v7 at the freeze), and work per regression task ≤ 1.05 × B0's.
6. **Integrity, all 0:** contamination; exam state changes; over-allowance accepts; errors; a determinism replicate on a
   second machine (one arm, all tasks) differing.

**Secondary.**
- Per-machine ability profiles (which formats each machine is solved in).
- Plan validity (any plan reaching the target).
- Work per solve.
- Description-length choices (table vs arithmetic).
- Cross-ability transfer in a stream (T → P → C1 → C2 per machine with learning on, against the same tasks in exam
  mode): reported, gated only in a later SM-2.

**Sample-size reasoning.** With about 24 tasks per format and an expected discordance of 15-30 % for a mechanism
targeted at the format, the sign test needs about 9 of 10 or 12 of 15 discordant tasks to go the mechanism's way, so
+6 net is the detectable floor. Smaller effects are reported as not distinguishable.

## 7. Material plan

| set | authored by | who may read it | use |
|---|---|---|---|
| **Development D1-D6** (`experiments/SM-0/dev/`) | this session, by `machines.py` with fixed seeds | anyone | design, screens, mechanism development, smokes |
| **Confirmatory SMC** | a separate subagent, through the main session as custodian, from the brief below | the custodian only, until the run; implementers never | one frozen SM-1 run |

**Brief for the blind author** (the main session sends it; this session will not see the result):
- Write 6 machine families as data in the source format above (`delta`, `lam`, start 0, Q 2-6, A 2-3, deterministic,
  complete). At least 2 families must not be variants of D1-D6's families; suggested directions are a shift register
  ("last k actions"), two interacting counters, majority over a window, or a machine with two absorbing outcomes. Each
  family has 3-5 machines with seeds the author chooses.
- Lambda: a two-valued Moore output per machine that keeps the machine minimal.
- No machine may be isomorphic to a dev machine. The validator checks this by canonical form; the dev set is open to the
  custodian.
- The custodian converts the machines with `tasks.py`'s converter (a pure function of machine and seed), using seeds the
  implementers do not know, and runs `validate.py` (SM-1 work item: format, determinism, exact conversion,
  non-isomorphism, reachability). It prints counts and hashes only.

This mirrors G0-G11 and H0-H5. As for every confirmatory pool, freshness is checked against the development material,
and the pool is used once.

## 8. Connection to EDEN (on hold; one paragraph only)

EDEN's worlds, as specified in the development-track proposal section 6, are state machines over a vector state with
one rule per slot. Each EDEN step (state, action) → next state is a T row. Inducing a slot's rule is T's observed-state
induction, and an EDEN goal is C2. SM-0's formats, generator and the `e_bfs`/table-completion mechanisms are the
substrate EDEN-0 would reuse. The development-track proposal already made EDEN-0 depend on SM-0 showing that REI can
induce transition bodies of this size. Nothing EDEN-specific is designed or built here.

## 9. Costs and operations

- **SM-0 dev screen:** 55 tasks × (1×, 4×), Python reference, 2 local workers: about 30 minutes wall time worst case.
  A Verda script (`experiments/SM-0/verda_sm0.sh`, LF, smoke first) reproduces it with native3 on 8 workers in under
  10 minutes, at about $0.10. The main session launches it if a cloud replicate is wanted.
- **SM-1:** 6 arms × about 110 confirmatory tasks + B0×4 + a determinism replicate, plus the 592-task regression screen
  for the arms with switches on. That is about 6-10 CPU-hours in Python (less with native3), roughly $0.50-1.00 at
  $0.40/h.

## 10. Risks

- **Fuel dominates.** If SM-1 does not adopt literals, every conditional or table machine stays fuel-bound, and the
  experiment measures the kernel's fuel rule rather than learning. This is mitigated by M3 being an explicit arm.
- **Canonical plans.** These reward one tie-breaking rule. The rule is simple and documented, and plan validity is
  reported alongside.
- **Arithmetic shortcuts.** REI may solve counters through prefix sums (`d_scan`) rather than as machines. This is a
  legitimate solution, and long-hidden validity and the per-machine profile show whether it generalizes.
- **Dev material is small** (13 machines). SM-0 is a headroom screen, not evidence of capability; all claims wait for
  the blind pool.
