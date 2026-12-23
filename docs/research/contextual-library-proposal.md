# Proposal: persistent memory + contextual working vocabulary (CTX series) (2026-12-18; NOT implemented)

**Origin.** ADMIT-1 plus the advisor's review at `4bf94fe`. The same knowledge helps or harms depending on *how and
when* REI accesses it:
- an active library helped compositions *within* the families it came from (held-in L3: 14 vs 0-1);
- it hurt *new* families (−5 to −7);
- keeping everything active over a lifelong stream cost −16 against fresh starts; admission reduced that to −7.

The **dependency audit** withdrew the conclusion that "procedural memory transfers best". The procedural arm silently
lost 44 of 87 programs whose named dependencies it lacked.

**Four pillars** (advisor): persistent knowledge, dynamic working memory, recursive concept learning, learned
cognitive control. This proposal covers the first two. Multihole and MBX stay out of the first diagnostic.

## 1. Architecture

| function | mechanism | bound |
|---|---|---|
| **memory** | long-term store of *dependency-complete* procedural memories: program + its full named-dependency graph (bodies), content-addressed; concepts and quarantine as in ADMIT-1 | unbounded |
| **retrieval** | MAC/FAC-style recall of memories for a task (and later per reasoning step) | top-r |
| **activation** | the **working vocabulary**: operators the *enumerator* may build with | **bounded: |selected| + |transitive deps| ≤ W** |
| **composition** | the solver (unchanged) | 10 s |
| **consolidation** | admission, canonicalization, later multihole | — |
| **cognitive control** | which context, what to retrieve and activate (later: kNN, LinUCB, MBX) | — |

**Execution-available is not enumeration-available.**
- A retrieved memory's dependencies are installed so it *runs* (macfac recall, direct application). They are not
  added to the operator set the enumerator, deduce or conceptgraph build from.
- To verify in implementation: conceptgraph's `add_base_ops` and the enumerators read the global operator table, so
  the execution-only registry must be scoped to the memory stages.
- A test must prove that an execution-only dependency never appears in an enumerated program.

**Context-local active library.**
- Concepts learned in the current context are active **immediately, without probation**: ADMIT-1 showed probation
  costs within-context learning (R0: 23 vs 37).
- Whether a concept is *retained* globally, and *re-activated* in later contexts, are separate decisions, as in
  ADMIT-1.
- On a context switch the previous context's active set returns to long-term memory. It is retrievable, not active.

## 2. Context: explicit, then inferred, then interleaved

| stage | REI is told… | purpose |
|---|---|---|
| **CTX-1 explicit** (oracle diagnostic) | when the context changes (curriculum boundaries) | upper bound: if perfect context boundaries do not help, nothing learned will |
| **CTX-2 inferred** | nothing | REI detects context from learner-available signals: transformation features of recent tasks (macfac features), which memories are being recalled, a run of failures |
| **CTX-3 interleaved / recurring** | nothing; related and unrelated tasks mixed, contexts recur | the case that matters for general intelligence |

**Recurring contexts need new material:** families with **two sessions over the same hidden concepts** (session A
and session B: different tasks, same concepts), written blind by Sonnet. A context can then recur later in a stream.

## 3. CTX-1 diagnostic (explicit context; dependency-complete knowledge)

**Stream:** fresh families in order, with recurrences, e.g. S0A, S1A, S2A, S0B, S3A, S1B. In each session REI learns
L0-L2, consolidates, and is evaluated on L3 and controls with learning off.

| arm | knowledge across contexts |
|---|---|
| FRESH | a new REI per session (same within-context mechanisms) |
| ALL | lifelong, everything active (REI before ADMIT-1) |
| MEM | persistent dependency-complete procedural memory only; no active library across contexts |
| LOCAL | context-local active library, no cross-context retrieval |
| LOCAL+MEM | context-local active library, plus persistent procedural retrieval (execution-only) |
| LOCAL+MEM+ACT | as LOCAL+MEM, plus bounded temporary activation of retrieved concepts into the working vocabulary (W fixed) |

**Within-context mechanisms are identical across arms**, including FRESH: the immediate local library, no probation.

**Before freezing:**
1. Verify that activation **binds**: count selected *and* transitive operators, and confirm the arms' working
   vocabularies actually differ at the expected library sizes. ADMIT-1's degenerate control must not recur.
2. Verify dependency completeness: every memory imported in every arm that should have it, with 0 missing
   dependencies, by an audit like `experiments/ADMIT-1-knowledge-admission/audit/depaudit.py`.
3. Smoke-test locally, then on Verda.

**Measures:**
- L1-L3 and controls per session;
- **positive lifelong transfer** (arm − FRESH on later sessions);
- the **recurrence benefit** (second-session performance minus first-session performance on the same concepts);
- retention;
- realized compute (reasoning, retrieval, activation, consolidation);
- working-vocabulary size including dependencies;
- retrieval success (a recalled memory used in a solution);
- negative transfer.

**Draft decision rule (to be frozen with the plan):** LOCAL+MEM (or +ACT) is adopted as REI's knowledge architecture
only if:
1. Σ(arm − FRESH) over sessions after the first > 0, with more positive sessions than negative;
2. the recurrence benefit is > 0 and greater than FRESH's (FRESH has none by construction, so this is > 0);
3. arm − ALL ≥ +3;
4. controls ≥ FRESH − 2.

CTX-2 and CTX-3 follow only if CTX-1 shows that context helps at all.

## 4. Implementation scope (when approved)

- **Dependency-complete memories:** a memory entry carries its dependency bodies; an execution-only registry is
  scoped to retrieval stages; a test that execution-only operators are never enumerated.
- **Context-local library:** `Rei.context` (explicit in CTX-1), the active set per context, and the immediate
  activation of local concepts.
- **Bounded activation of retrieved concepts** (W), with transitive counting.
- **New material:** two-session families (Sonnet; brief variant: "session B uses the same six concepts, different
  tasks"). The brief variant must be validated like brief-v2.

Not in CTX-1: multihole, MBX, learned context inference.
