# Proposal: knowledge admission and consolidation (2026-12-18; architecture + diagnostic plan, NOT implemented)

**Why.** LIFE-1, LIFE-2, ORACLE-1, LANG-1 and STUDY-1 fail the same way: REI turns discoveries into active knowledge
without deciding whether they deserve it.
- Accumulated knowledge reduces later performance: LIFE-1 −21, LIFE-2 −8 even with relevance.
- Studying produces solutions, not concepts: STUDY-1, D − A = −3.

The next milestone (owner and advisor) is **positive lifelong transfer**: accumulated experience makes REI more
capable on genuinely new problems under a fixed reasoning budget. Not a new record at L3.

## 1. Knowledge lifecycle (separate *remembering* from *thinking with*)

| tier | what it holds | who uses it | how something gets in |
|---|---|---|---|
| **episodic** | every attempt: visible cases, strategies, compute, outcome (lineage episodes + study queue) | studying, recognition of recurring situations | always (cheap; never offered to search) |
| **quarantine** (tentative / contested hypotheses) | programs that fit an experience but lack evidence | studying, later re-examination | any visible fit |
| **procedural memory** | specific, verified-to-fit programs, recallable by retrieval (MAC/FAC) | retrieval on demand, *not* the search grammar | a fit plus basic sanity (kernel limits, not redundant) |
| **concepts** | canonical, possibly parameterized abstractions (multi-hole), with contracts (properties REI has *proven*, kept apart from *observed* ones) | consolidation, activation | admission criteria (§2) |
| **active vocabulary** | the few concepts offered to a given task's search as named operators | the solver | per-task activation (relevance), progressive widening |

Today REI has only two tiers: everything fitting goes to memory and to the library, and the library is fully active.
**Most of what she learns should stay remembered but inactive.**

## 2. Admission criteria (learner-available evidence only)

**A candidate is promoted from quarantine or procedural memory to a concept only on evidence REI herself has:**
- **recurrence:** it explains, or is a part of, solutions to ≥ k independent experiences;
- **semantic novelty:** its behaviour on her own probes differs from every existing concept;
- **compression:** it shortens her solution corpus (MDL, Stitch-like);
- **cost:** size, evaluation fuel, and its search cost once active;
- **demonstrated reuse:** when it was activated, a later independent experience was solved that was not solved
  without it (counterfactual, on her own experiences).

**Never used:**
- hidden evaluator outputs;
- the authors' concept identities.

**Self-generated probes reveal disagreement; they do not establish intended behaviour.**

**Canonicalization.**

| relation between two candidates | action |
|---|---|
| syntactically identical | merge |
| provably equivalent (algebraic rules) | canonicalize |
| equal on extensive own probes | cluster tentatively, keep both |
| equal on the 8 visible cases | never merge permanently |

## 3. Diagnostic ADMIT-1: organizing knowledge, separated from discovering it

**Design.**
1. A learning phase on fresh development families produces a **frozen candidate pool**: every fitting program and
   episode, all arms identical.
2. Arms then differ **only in the retention policy**, applied to that same pool.
3. Each arm is evaluated on downstream tasks at 10 s:
   - the families' L3 and controls;
   - **and** a lifelong stream: later families, against a fresh start.
4. Admission compute is logged and reported.

| arm | retention policy |
|---|---|
| A | current REI (all fits → memory + active library) |
| B | episodic only (nothing offered to the solver) |
| C | procedural memory only (retrieval yes, active library no) |
| D | admission by recurrence + demonstrated reuse (+ novelty) into the active library |
| E | D, with canonicalization and dedupe before admission |
| F | D + per-task relevance activation (LIFE-2's selector) |

**Isolation:** dedupe (E vs D), relevance (F vs D), memory vs library (C vs A), episodic (B).

**Primary measure:** positive lifelong transfer, i.e. Σ (lifelong − fresh) over later families > 0 with more
positive families than negative ones. Secondary: L3, controls, library size, search cost.

## 4. Multi-hole, re-scoped (PARAM-1, separate)

- **Purpose:** reduce lifelong library growth and generalize to **unseen parameter values**, not recover LANG-1's
  missing concepts.
- **Test:** a dedicated benchmark where concepts recur with different constants (thresholds, offsets, moduli).
  Train on some parameter values; test on unseen ones. Measure library size and argument-search cost against
  separate constant-specific operators.
- **Implementation:** a port of `binary_templates` with provenance, REI-side (`imported/exnihilo-multihole`).
- **Ordering:** PARAM-1 comes after ADMIT-1 settles the tiers. Parameterized concepts are one admission path (arm
  E+).

## 5. Learned cognitive control (later)

- **What gets learned:** which experiences to study, which candidates will be reused, which concepts to activate,
  which strategies deserve more computation.
- **How:** first, simple symbolic contracts, counting, kNN and contextual bandits (LinUCB); **MBX as one arm against
  them**. Its previous negative result stands until it beats these baselines.

## 6. Constraints

- The current solver stays the reproducible baseline.
- No sealed material is used.
- Every run is pre-registered, smoke-tested in its target environment first, then run on Verda within the day's cap.
- Nothing is adopted because it increases the *number* of learned programs or abstractions.

## 7. What is needed before ADMIT-1 can run

1. **Code:** a tier structure in `Rei` (quarantine, procedural memory and active vocabulary as separate stores;
   today semantic memory and the library both get everything).
2. **Material:** a frozen candidate-pool export from a learning phase.
3. **Families:** 6-8 fresh development families for the lifelong stream (Sonnet, unchanged brief).
4. **Tests:** no hidden information reaches admission; quarantined items are never offered to search.
