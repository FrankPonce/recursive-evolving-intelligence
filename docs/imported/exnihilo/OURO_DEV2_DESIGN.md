# OUROBOROS v0, development round 2: structural operator families (design, committed before any run; 2026-12-03)

**Why.** The first development pilot (RESULTS "OURO-0 dev pilot") found B = D. With PROP-1B's operators, the
witnesses that matter downstream are found without feedback at matched compute. Astra asked for one *bounded*
development round on structurally motivated operator families, not for redesigning operators until B wins.

**Property under investigation (fixed here, independent of any observed result).** Operators whose useful
reconstruction requires *composing several computational relationships* (structural, arithmetic, or both).
Operators are **sampled from family grammars** with a fixed seed. No instance is hand-picked, and the grammars do not
reference the first-generation witness archive.

## Families (each a grammar; 4 operators sampled per family, seed 2026)
| family | grammar | what it tests |
|---|---|---|
| F1 compositional bijections (list → list) | a composition of k ∈ {2, 3} steps from {reverse, rotate-left, rotate-right, swap-ends, reverse-tail, rotate-left-2} | chaining inverses |
| F2 nested structural encodings (number, list → list) | E(n, T(x)): E ∈ {prepend, append, wrap-both-ends, insert-at-1}, T one bijection step | decomposition plus structural inverse |
| F3 coupled arithmetic (number, number → number) | p·a + q·b + k, p ∈ {1, 2}, q ∈ {1, −1, 2}, k ∈ ±1..9 | combining algebraic relations |
| F4 mixed numeric/structural (list → list) | cons(g(head x), T(tail x)), g = n + k or n − k, T one bijection step | transfer between types |
| F5 conditionally invertible | 2a + b + k (arg 0 recoverable only when parity allows), or x + [sum x] with T applied first | conditional reconstruction |
| F6 non-invertible controls | sort(T(x)); max(a, b) + k; x with duplicates removed after T | unsupported discoveries; reconstruction-only witnesses are reported as such |

**Oracle (arm F).** Each grammar carries its human-written inverse or reconstruction for the slots where one exists
exactly: reversed inverse steps, the decomposition of E, and exact arithmetic inverses where integral. It is never
visible to discovery.

## Acquisition (PROP-1B machinery, unchanged except for the operator table and D)
- **Slots:** inverse (unary), decompose and one-sided (binary); 3 sample seeds per slot.
- **Arms:**
  - **C** forward FastGuided, 20k candidates
  - **B** C plus a COSMOS-equipped backward step (the 18 first-generation witnesses, 200k operations)
  - **E** the same step with sham witnesses
  - **D** forward only with the **CPU budget equal to B's measured CPU** for that instance
- **D change (Astra):** CPU-matched, not a fixed candidate multiplier.
- **Classification:** the exhaustive bounded domain (certified / partial / rejected); decompose pairs jointly.

## Downstream (deterministic proxy of the frozen deployment)
- **Deployment:** forward to a complete level 3, then guarded Selective with the length index, 200k operations.
- **Arms:** A (first generation); B / C / D / E (first generation plus that arm's certified second-generation
  witnesses); F (first generation plus the oracle); G (B without first generation).
- **Tasks:**
  - **deep composition** (the primary utility endpoint here): y = W(f(S1, …)), with f a sampled operator, S
    sub-programs of 3–4 nodes, and W ∈ {none, reverse, prepend a 2-node number sub-program, add a 2-node number
    sub-program}, sampled. 8 per operator, seed 792.
  - **ordinary:** CA2 dev family 4 (80 tasks), for noninferiority.

## Measurements and decision rule (fixed before running)
- **H1:** (F − A) / backward-needing deep tasks ≥ 15 %, pooled over the primary endpoint.
- **H2:** (A + B-only certified witnesses) − A ≥ 5 % of backward-needing deep tasks, where B-only means witnesses
  certified by B and by neither C nor D.
- **Effect and power:** per-operator B − D, the between-operator SD, and the number of operators needed for 80 %
  power at that effect (operators are the statistical units).
- **Efficiency (OURO-EFF, separate and prospective):** total CPU (discovery plus deployment) per valid solve, B vs D.

**Decision:**
- **If H1 and H2 pass and B − D > 0 on dev:** propose freezing the *structural specification* (families, sampling,
  analysis), not these instances, for independent authoring.
- **If H1 passes and H2 fails:** report that feedback-specific headroom is absent for these families, and recommend
  pursuing OUROBOROS through other routes (acquired representations, retrieval mechanisms, structural transfer).
- **If H1 fails:** the task generator is the problem; report it.

**Budget:** this one round. One rerun is allowed only for an implementation bug, labelled as such; no design changes
after seeing results. Every failure is kept.
