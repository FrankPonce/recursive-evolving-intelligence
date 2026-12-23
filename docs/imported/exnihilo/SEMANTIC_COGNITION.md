# Semantic cognition for REI: literature assimilation and three prototype peers

Branch `explore/semantic-cognition`, from `explore/invention-engine` at `dad9b74` (2026-12-07). This is exploratory
work: nothing here touches `lineage/rei`, the files pinned by `PREREG_EXT1.md`, Rule et al.'s 35 development tasks or
their 200 evaluation tasks.

**Question.** Astra proposed that REI's knowledge should become a structured space of computational possibilities, not a
pile of programs. Three questions follow from that proposal:
1. What does the literature offer that REI could reproduce, adapt, or needs to invent?
2. Can a first version of each idea be built as an isolated, default-off reasoning peer that keeps ordinary search as a
   fallback?
3. Does any of them change what REI solves on fresh, independently written material at matched budgets?

**Constraints kept:**
- no language model in REI's runtime;
- learned parts only from REI's own experience: every qualifier, cost and feature here comes from executing her
  operators and memories, or from partial solutions inside the task;
- no model weights downloaded;
- no Verda use (everything ran locally).

## 1. Summary
- **Literature.** 11 works were verified against primary sources. Item 8's title was corrected: arXiv 1607.04809 is the
  prototype *tools* report. Section 2.1 says, for each work, what REI would reproduce, adapt or invent.
- **Peers.** Three default-off reasoning peers were built, each keeping ordinary search as its fallback:
  - `probe-v1`: Probe's just-in-time learning from partial solutions;
  - `macfac-v1`: MAC/FAC two-stage retrieval over semantic memory;
  - `conceptgraph-v1`: a typed computational knowledge graph whose qualifiers REI learns by execution, consumed by
    Hoogle+-style reachability.
- **Development comparison.** 40 fresh, independently written tasks at C = 200,000 against plain search (P, 11 solved):
  - **concept graph:** 15 (+4 / −0, sign test p = 0.125). Its unique gain composes two remembered lessons. The control
    that would show the type guidance itself matters has not run yet;
  - **MAC/FAC:** EXT-1's memory solves minus one (12 against 13) at about 1/70 of the activation cost;
  - **probe-v1:** 11, the same as its random-cost sham, so negative. Its contextual variant solves 12.

  All six gained tasks are out of plain reach at 4×. This is development evidence only, with a disclosed confound:
  Claude wrote both the tasks and the curriculum.
- **Diagnostic after Astra's assessment (section 8), same material.**
  - The graph without type guidance also solves 15, and a behavioural beam over the same concepts with no graph solves
    14. So the SC-1 gain comes mostly from trying short, checked chains of known concepts before search, not from
    type-guided relations.
  - Shuffled (wrong) qualifiers fall to 11. True qualifiers matter only as a frontier key.
  - MAC/FAC feeding the graph keeps 15 at lower total cost.
  - SC-2 (section 9): 120 tasks written by Kimi, with the protocol frozen first. Primary not supported (KG 4 against
    P 2 of 120, p = 0.5). The reliability reading failed (8 visible-only fits against 4). The material sits at a floor,
    so SC-2 cannot discriminate. No gain on independent material is established.

## 2. Literature, verified against primary sources

Each citation was checked on its arXiv page or HTML full text, its Crossref record, or the publisher's or author's page.
The full check, with URLs and mechanism notes, is in the session notes (`citations-semantic-cognition-2026-12-07.md`).
ACM DL, Wiley, ScienceDirect and Springer refused automated access, so their metadata comes from Crossref. Anything
that could not be read on a primary page is marked *not verified*.

| # | Work | Verified record |
|---|---|---|
| 1 | Barke, Peleg, Polikarpova. *Just-in-Time Learning for Bottom-Up Enumerative Synthesis* | PACMPL 4(OOPSLA), 1–29, 2020; DOI 10.1145/3428295; arXiv 2010.08663 |
| 2 | Forbus, Gentner, Law. *MAC/FAC: A Model of Similarity-Based Retrieval* | Cognitive Science 19(2):141–205, 1995; DOI 10.1207/s15516709cog1902_1 |
| 3 | Guo, James, Justo, Zhou, Wang, Jhala, Polikarpova. *Program Synthesis by Type-Guided Abstraction Refinement* (Hoogle+) | PACMPL 4(POPL), 1–28, 2020; DOI 10.1145/3371080; arXiv 1911.04091 |
| 4a | Soar Manual, Chapter 6, *Semantic Memory* | soar.eecs.umich.edu/soar_manual/06_SemanticMemory/ |
| 4b | Laird, Mohan. *A case study of knowledge integration across multiple memories in Soar* | Biologically Inspired Cognitive Architectures 8:93–99, 2014; DOI 10.1016/j.bica.2014.03.006 (record only; text not read) |
| 5 | Hogan, Blomqvist, Cochez, d'Amato et al. *Knowledge Graphs* | ACM Computing Surveys 54(4), Article 71, 2021; DOI 10.1145/3447772; arXiv 2003.02320 |
| 6 | Alivanistos, Berrendorf, Cochez, Galkin. *Query Embedding on Hyper-relational Knowledge Graphs* (StarQE) | ICLR 2022 (per the arXiv comment); arXiv 2106.08166 |
| 7 | Arakelyan, Daza, Minervini, Cochez. *Complex Query Answering with Neural Link Predictors* (CQD) | ICLR 2021 (oral); arXiv 2011.03459 |
| 8 | Cochez, Decker, Prud'hommeaux. *Knowledge Representation on the Web revisited: Tools for Prototype Based Ontologies* | arXiv 1607.04809 (2016). **Corrected title.** The formal model is in the companion ISWC 2016 paper, *… The Case for Prototypes*, LNCS pp. 151–166, DOI 10.1007/978-3-319-46523-4_10 |
| 9 | Mishra, Jagannathan. *Specification-guided component-based synthesis from effectful libraries* | PACMPL 6(OOPSLA2):616–645, 2022; DOI 10.1145/3563310 |
| 10 | Wong, Ellis, Tenenbaum, Andreas. *Leveraging Language to Learn Program Abstractions and Search Heuristics* (LAPS) | ICML 2021, PMLR 139:11193–11204; arXiv 2106.11053 (PMLR lists the first author as "Lionel Wong") |
| 11 | Lee. *Combining the top-down propagation and bottom-up enumeration for inductive program synthesis* (Duet) | PACMPL 5(POPL), 1–28, 2021; DOI 10.1145/3434335 (abstract only; full text not read) |

### 2.1 What each work gives REI: reproduce, adapt, or invent

Mechanism statements are paraphrased from the primary pages named above.

**1. Probe.**
- **What it does:**
  - learns a PCFG *during* the search, from partial solutions (programs that satisfy a proper subset of the examples);
  - takes only the first (cheapest) program per new example subset ("First Cheapest"), never rewarding a subset twice;
  - updates p(R) = p_u(R)^(1 − Fit(R)) / Z, where Fit(R) is the largest fraction of examples solved by a selected
    partial solution that uses rule R;
  - after a batch that selected new partial solutions, empties its bank and cache and restarts at cost 0.
- **Reproduced:** partial solutions, First Cheapest with new subsets only, the update rule's ordering, the restart.
- **Adapted:**
  - REI counts cost in integer levels. Probe's costs are quantised to `fit_grammar`'s three tiers, so the exploration
    floor of section 52 holds;
  - cycles are candidate slices, not Probe's 6·C cost bound;
  - half the budget stays with the ordinary enumerator (M3's split).
- **Original:** a contextual variant that also cheapens the (parent, slot, child root) triples of the selected partial
  solutions in `guidance.ContextualEnumerator`.
- **Not stated in Probe's text read:** whether Z normalises per nonterminal, and the Fit of a rule used by no partial
  solution (taken as 0 here).

**2. MAC/FAC.**
- **What it does:** retrieval in two stages. MAC takes the dot product of cheap, structure-free content vectors against
  all of memory. FAC runs SME's structural alignment only on what MAC passes.
- **Not verified on a primary page:** each stage's selector keeps the best item and everything within 10 % of it (this
  came only from search snippets of the authors' copies), and the content vectors count functor occurrences.
- **Reproduced:** the two-stage shape, and a cheap vector filter before an expensive structural evaluation.
- **Adapted:**
  - the content vector holds relational behaviour features of input/output pairs (length relations, element
    containment, order, positional agreement), because REI's tasks are examples, not predicate-calculus descriptions;
  - FAC is execution on the task's inputs, scored by semantic memory's similarity, not SME.
- **Original:**
  - every one-step variant of a memory (memory after or before a unary operator) is a retrieval candidate of its own;
  - memories are encoded once on a fixed battery of inputs, so MAC never executes anything at task time.

**3. Hoogle+ / TYGAR.**
- **What it does:**
  - places in a Petri net are abstract types, transitions are library components, and tokens are available values;
  - a shortest valid path gives candidate terms;
  - a candidate that fails the concrete type check is spurious, and a proof of untypeability refines the abstraction.
- **Reproduced:** reachability over abstract types, then a concrete check of each path.
- **Adapted:**
  - REI's tasks have one input, so paths are unary chains (no token counting);
  - the abstract types are property sets learned by execution (sorted, unique, all even, …) plus relations to the
    original input;
  - a spurious chain is simply discarded (no refinement of the abstraction).
- **Original:** the abstract types are qualified by REI's own execution evidence, not by declared signatures.

**4. Soar semantic memory and the 2014 integration case study.**
- **What it does:**
  - long-term identifiers;
  - cue-based retrieval, where constants and linked identifiers must match exactly and other identifiers are wildcards;
  - ties broken by activation, either base-level (Petrov's approximation, k = 10) or spreading activation added on top;
  - explicit store commands.
- **Already in REI:** `semantic_memory`'s content-addressed ids, provisional status and usage counts are close to this.
- **What REI lacks:** cue-based partial matching and recency/frequency activation. These are a later candidate, not
  built here.
- **The 2014 case study:** its text could not be read, so nothing is taken from it.

**5. Knowledge Graphs (Hogan et al.).**
- **What it gives:**
  - data models, including property graphs with key-value pairs on edges;
  - reification, higher-arity edges and annotations for context;
  - deductive knowledge (ontologies and rules, by materialisation or query rewriting);
  - inductive knowledge (embeddings, rule mining).
- **Used here:** the vocabulary. A concept is a main triple (input type, concept, output type) with qualifiers
  (requires, ensures, preserves, relations, evidence).
- **Rules over the graph:** the chain composition of relations is a small hand-written rule set. It is deductive
  knowledge in the survey's sense, applied by forward chaining during reachability.

**6. StarQE.**
- **What it does:** query embedding over hyper-relational graphs, where qualifiers refine an edge and usually narrow its
  answers.
- **Used here:** only the qualifier idea, without embeddings: requires and preserves restrict when a concept applies
  and what it carries forward.
- **Not built:** a learned query embedding would need training on REI's experience. It stays a later option, with the
  same rule as the 64-unit recognition model: it must beat count-based versions at matched cost.

**7. CQD.**
- **What it does:**
  - one link predictor trained on single edges;
  - complex queries answered by t-norm combination (min or product), with continuous optimisation (CQD-CO) or a beam
    over entities (CQD-Beam).
- **What corresponds in REI:** a beam over intermediate states is what `reach` does with `per_state` paths per abstract
  state. The link predictor's role is played by the execution-learned qualifiers.
- **Not built:** a t-norm-scored, soft version of reachability, which would let a chain be partly consistent. That is the
  natural next step if hard consistency proves too strict.

**8. Prototype-based ontologies.**
- **What it does:**
  - a prototype is (id, base prototype, add set, remove set);
  - every inheritance chain ends at the empty prototype;
  - the interpretation flattens each prototype into a single add set by a fixpoint along the chain.
- **What fits REI:** this matches how REI's memories relate: a remembered program is often "that memory, with one step
  added or removed".
- **Not built.** A natural extension: store a memory as a prototype of its nearest parent memory plus an edit. That would
  give the graph inheritance edges and make variant retrieval a structural query.

**9. Mishra and Jagannathan.**
- **What it does:**
  - component-based synthesis over effectful libraries, specified by Hoare-style pre- and postconditions;
  - bidirectional search;
  - conflict-driven learning that records failed paths.
- **What corresponds in REI:** the qualifiers are a weak form of pre- and postconditions.
- **Original adaptation, not built:** recording failed chains as conflicts for later tasks.

**10. LAPS.**
- **What it does:** DreamCoder with a joint prior over programs and their natural-language descriptions (an IBM Model 4
  translation model), and a compression objective that favours abstractions aligned with single words.
- **Status for REI:** this is the route for REI's own words. Her "names" for concepts could play the descriptions' role,
  with a count-based translation model and no language model.
- **Not built:** REI has no description stream yet.

**11. Duet.**
- **What it does (abstract only):** enumeration builds small subexpressions, and top-down propagation assembles them into
  the full program, for arbitrary grammars.
- **Not verified:** the inverse-semantics mechanism (the full text could not be read).
- **What corresponds in REI:** REI already has backward search with witnesses (`schedule`, typed backward search, S2).
  Duet is the reference design for joining that to the concept graph: the graph proposes the outer chain and the
  enumerator fills the holes.
- **Not built here.**

## 3. Fresh material (`examples/sc_fresh_tasks.py`, `data/sc-fresh/`)
- **Authorship.** Claude wrote 54 list functions as plain Python on 2026-12-07, from general programming knowledge,
  before rereading the curriculum and without opening any Rule et al. task. They are not written in REI's operator
  language, so some are out of her reach, as human-authored tasks are.
- **Split.** 14 calibration functions (`k01`–`k14`) and 40 development functions (`f01`–`f40`). The two sets share no
  function, and their seeds are disjoint (7701+i and 7801+i).
- **Cases.** 6 visible and 10 hidden per task. Inputs are integer lists with values 0–19 and lengths 0–9; some
  functions need at least 1 or 2 elements.
- **Disclosed overlap.** Claude also wrote the curriculum (`curriculum/cs_v0.json`, `math_v1.json`). The runner
  therefore lists every task that a lesson solves outright on all 16 cases, and reports solves with and without those
  tasks. Only arms whose memory includes the lessons can profit from the overlap.
- **A substrate fact found in calibration.** REI's `sort` orders by serialized form, so `[10, 2, 3]` stays
  `[10, 2, 3]`. With values up to 19, a numeric sort is not one operator for her. Tasks f02, f11, f12, f23, f24 and
  f33 are harder for this reason; Rule et al.'s values reach 99, so the same holds there. The concept graph learns this
  by itself: on its battery, `sort` does not ensure `sorted` (`tests/test_semantic_cognition.py`).

## 4. The three peers (default off; each keeps ordinary search as a fallback)
All three run under M3's runtime: folds, numeric, typed, strict-v1, the accelerated profile. Budgets are counted in
candidates, as in M3. Every execution a peer makes at task time is charged to the task's budget C: activation runs,
chain checks, guard searches and restarted enumerations. Encoding memories and concepts on a battery happens once per
memory, so it is a storage-time cost and is reported separately.

### 4.1 `probe-v1` (`exnihilo/probe.py`)
1. **Plain first slice.** A first slice of `first` × C runs as plain enumeration, using
   `construction.FactorialEnumerator` with `traces.TracingEnumerator`'s fit masks. If it solves the task, the result is
   identical to plain search (tested).
2. **Select.** First Cheapest: one program per example subset (the first in enumeration order), proper subsets only,
   and only subsets not selected before.
3. **Update and restart.** Probe's Fit is computed per operator and quantised to tiers 1..`tiers`. A new enumerator
   restarts with these costs. Cycles double in size, and each cycle that selects new subsets updates and restarts again.
4. **Preserved plain search.** If the cycles fail, the plain enumerator from step 1 resumes with the reserved share
   (plain share 50 % of C, as in M3).

The reasoning peer is `probe-v1` in `exnihilo/reasoning.py`.

**Ablations:**
- `PR-all` learns from every partial solution (Probe's "All"), not First Cheapest;
- `PR-sham` makes the same number of operators cheap, chosen at random;
- `PR-ctx` also cheapens the selected solutions' (parent, slot, child root) triples (contextual, original).

### 4.2 MAC/FAC retrieval (`exnihilo/macfac.py`)
1. **Encode.** `encode(g)` runs every memory variant (17 per memory: as is, and before or after each of 8 unary
   operators) on a 12-input battery once. Each variant gets a vector over 44 relational features.
2. **MAC.** The task's visible pairs get the same features, and every variant is scored by cosine. MAC keeps the best
   variant and everything within 10 % of it, at least 8 and at most 24.
3. **FAC.** Only the shortlisted variants run on the visible inputs, scored by `semantic_memory.similarity`.
4. **Search.** The top 8 go to `semantic_memory.search` with M3's guard (20,000) and plain share (50 %), unchanged.

At task time this costs at most 24 × 6 = 144 executions. The full scan (`SM.activate`) costs about 15,000 against the
same memory.

The reasoning peer is `macfac-v1`.

**Ablations:**
- `MAC` alone (no execution at task time);
- `RF`: a random shortlist of 24 variants, then FAC (does MAC's choice matter?);
- `SG`: the full scan with the same guarded search (EXT-1's TG configuration, the comparison of interest).

### 4.3 Typed concept graph (`exnihilo/concept_graph.py`)
1. **Nodes and edges.** The graph holds REI's unary operators (for lists and numbers) and her remembered executables.
   Each is a typed transition with qualifiers learned on a 51-input battery (`learn_concept`), and `Graph.statements()`
   prints them as hyper-relational statements.
2. **Start and goal.** A task's visible inputs give the start type: their common properties, plus all relations to
   themselves. Its outputs give the goal: the properties and relations common to every visible pair.
3. **Reachability.** `reach` runs breadth-first to depth 3 over abstract states, keeping 3 paths per state. A chain is
   consistent when everything it guarantees (properties and relations) is observed in the goal. Consistent chains are
   ranked by how much of the goal they guarantee, minus a length penalty.
4. **Use in search.**
   1. The ranked chains are executed on the visible cases, at most 3,000 executions. The smallest fitting chain is a
      candidate, and M3's guard applies to it.
   2. Otherwise, the memories on the top 12 chains become one-hole macros (up to 8). Their operators cost tier 1 and
      all others tier 2, and this guided enumeration runs on half of the remaining budget.
   3. Plain search takes the rest.

The reasoning peer is `conceptgraph-v1`.

**Ablations:**
- `KG-path`: chains only, then plain search;
- `KG-rand`: the macros and cheap operators are drawn at random from the graph's concepts (the irrelevant-knowledge
  control for step 4.2).

## 5. Calibration (`results/sc-calibration-2026-12-07`; 14 calibration tasks, C = 200,000, local, 9 arms in parallel)

| arm | solved of 14 | without lesson overlap (of 10) | visible-only | candidates | task-time activation executions | storage executions | CPU s |
|---|---|---|---|---|---|---|---|
| P | 9 | 6 | 0 | 1,230,203 | 0 | 0 | 148 |
| PR first 0.05, tiers 2 | 9 | 6 | 0 | 1,162,901 | 0 | 0 | 133 |
| PR 0.05 / 3 | 9 | 6 | 0 | 1,152,722 | 0 | 0 | 146 |
| **PR 0.1 / 2** | 9 | 6 | 0 | 1,109,299 | 0 | 0 | 125 |
| PR 0.1 / 3 | 9 | 6 | 1 | 986,316 | 0 | 0 | 131 |
| PR 0.2 / 3 | 9 | 6 | 0 | 1,135,584 | 0 | 0 | 146 |
| SG (full scan) | 10 (+k13) | 6 | 0 | 1,215,171 | 124,363 | 0 | 119 |
| MF (MAC/FAC) | 10 (+k13) | 6 | 0 | 1,128,440 | 1,845 | 23,664 | 111 |
| KG | 10 (+k13) | 6 | 0 | 1,000,059 | 0 | 6,999 | 126 |

- **Headroom.** P solves 9 of 14, so the material is not at ceiling. k13 (prefix sums) is out of plain reach at 4C
  (800,000 candidates).
- **Lesson overlap.** Four calibration tasks are solved outright by a curriculum lesson: k03, k04, k12, k13. The memory
  arms' only gain, k13, is one of them, so it is the curriculum overlap and not evidence for retrieval.
- **Probe settings.** No setting changes solves. The rule, stated after seeing these results and before the development
  run: most solves, then fewest visible-only fits, then fewest candidates. It selects first = 0.1, tiers = 2. With tiers
  = 3 the run was cheaper but produced one visible-only fit.
- **Retrieval cost.** MF reproduces SG's solves exactly. At task time it spent 1,845 executions, against SG's 124,363
  (about 67 times fewer). Its one-time encoding of the memory cost 23,664 executions, which pays for itself after about
  three tasks.
- **Material identity.** `data/` is git-ignored by policy. The generated tasks are deterministic (`python
  examples/sc_fresh_tasks.py`), and their sha256 hashes are in `results/sc-fresh-hashes-2026-12-07.json`.

## 6. Development comparison (`results/sc-development-2026-12-07`; 40 fresh development tasks)
- **Setup.** C = 200,000 candidates per task. All 12 arms ran in one local run, one process per arm, with the tasks in a
  fixed order. Source commit `e59e66e`; profile accelerated; probe set to first 0.1, tiers 2; guard 20,000; plain share
  50 %. Wall time 829 s.
- **Starting memory.** Memory arms start from EXT-1's TG memory: the G3 corpus (transferred) and the 44 curriculum
  lessons (taught). They remember what they solve along the stream.
- **Lesson overlap.** Three tasks are solved outright by a lesson: f03 (`map.square`), f08 (`scan.running_max`), f36
  (`dcalc.telescoping`). That leaves 37 clean tasks.
- **No bars were fixed before this run.** It is a first development comparison and exploratory. Bars for a replication
  are proposed in 6.3.

| arm | solved of 40 | of 37 without overlap | gains / losses vs P | sign p | visible-only fits | candidates (M) | task-time activation execs | storage execs | CPU s |
|---|---|---|---|---|---|---|---|---|---|
| P (plain) | 11 | 10 | – | – | 5 | 5.71 | 0 | 0 | 593 |
| PR (probe-v1) | 11 | 10 | 0 / 0 | 1.0 | 4 | 5.44 | 0 | 0 | 568 |
| PR-all | 11 | 10 | 0 / 0 | 1.0 | 5 | 5.31 | 0 | 0 | 580 |
| PR-sham | 11 | 10 | 0 / 0 | 1.0 | 3 | 5.69 | 0 | 0 | 575 |
| PR-ctx | 12 | 11 | f09 / – | 1.0 | 6 | 5.12 | 0 | 0 | 591 |
| SG (full-scan memory; EXT-1's TG) | 13 | 10 | f03, f08, f25, f26 / f04, f37 | 0.69 | 4 | 5.28 | 361,905 | 0 | 486 |
| MF (MAC/FAC) | 12 | 9 | f03, f08, f25 / f04, f37 | 1.0 | 5 | 5.39 | 5,142 | 25,092 | 492 |
| MAC only | 12 | 9 | f03, f08, f25 / f04, f37 | 1.0 | 5 | 5.32 | 0 | 25,092 | 487 |
| RF (random shortlist + FAC) | 9 | 8 | – / f04, f37 | 0.5 | 5 | 5.94 | 4,435 | 24,888 | 533 |
| **KG (concept graph)** | **15** | **12** | **f03, f08, f15, f25 / –** | **0.125** | 6 | **4.37** | 0 | 7,560 | 510 |
| KG-path (chains only) | 15 | 12 | f03, f08, f15, f25 / – | 0.125 | 7 | 4.68 | 0 | 7,611 | 536 |
| KG-rand (random macros, cheap ops) | 14 | 11 | f03, f08, f15, f25 / f37 | 0.375 | 5 | 4.94 | 0 | 7,458 | 571 |

**Accessibility at 4C.** None of the six gained tasks (f03, f08, f09, f15, f25, f26) is solved by plain search at
800,000 candidates. At this scale the gains are reach, not reordering.

### 6.1 Reading, mechanism by mechanism

**probe-v1 is negative here.**
- PR, PR-all and PR-sham all solve P's 11 tasks and nothing more.
- Learned costs did not beat random costs on solves, and First Cheapest did not beat "All".
- What it does buy is efficiency: 5 % fewer candidates than P, with no losses.
- The one solve beyond P comes from the contextual variant PR-ctx (f09, absolute differences, out of plain reach at 4C).
  It also solved f04 and f37 at about 20,000 candidates, where P needed 158,000 and 179,000.
- Read as: within-task learning over *unigram* operator costs is too coarse for REI's language. Over (parent, slot,
  child) triples it is a candidate, on one task's evidence.

**MAC/FAC is a cost result, not a solve result.**
- MF reaches SG's solves minus one (f26) at about 1/70 of the task-time activation cost: 5,142 executions against
  361,905.
- Its one-time encoding cost of 25,092 executions is repaid after about three tasks (SG spends about 9,000 per task).
- MAC alone does as well as MF. The random shortlist RF loses every memory gain (9 solves), so the cheap vector does
  carry the retrieval, and an uninformed shortlist does not.
- MF missed f26 because its shortlist missed the right variant of `la.vector_sum` ("after adjacent"); the full scan found
  it. That is MAC's expected recall cost.
- SG and MF both lose f04 and f37, as M3 lost c072: the plain reserve (about 90,000) is below what plain needs
  (158,000 and 179,000). This is the budget split's cost, not retrieval's.

**The concept graph is the best arm, with caveats.**
- KG solves 15 against P's 11: 4 gains, 0 losses, sign test p = 0.125 (not significant). It is 12 against 10 on the
  clean tasks, and it spends 23 % fewer candidates than P.
- Its unique gain, f15 (2v + 1), is a chain of two remembered lessons, `map.double` and then `map.increment`.
  Semantic memory's variants (a memory with one unary operator) cannot express it, and plain search does not reach it
  at 4C. This is the structural contribution: typed composition of memories with memories.
- f25 (prefix sums, reversed) is a lesson plus an operator, which SG and MF also find by recall.
- The composition stage (step 4.2) did not change solves: KG-path also scores 15. It did convert plain-reserve solves
  into cheaper ones: f04 and f37 were solved at about 25,000 candidates, against 158,000 and 179,000 in P.
- KG-rand keeps the chain stage and randomises only the composition stage, so it is **not** a control for the chains.
  A real control (random chains under the same check budget) was not run. **Until it runs, it is not shown that the
  type-guided ranking, rather than simply trying many memory chains, causes the f15 gain.**
- **False fits rise a little:** KG has 6 visible-only fits against P's 5, and KG-path 7. With 6 visible cases, a
  checked chain over memories can fit by accident; the guard does not catch a chain that is the smallest fitting program.

### 6.2 What this does and does not show
- **It shows:**
  - on independently written tasks, execution-learned, qualified typed transitions over REI's operators and memories,
    consumed by reachability, reach tasks beyond plain search at 4C, including one (f15) that needs two memories
    composed;
  - MAC/FAC cuts retrieval cost by about 70× with almost no loss;
  - within-task partial-solution learning over unigram costs adds nothing beyond its sham.
- **It does not show:**
  - significance (p = 0.125 at best, one run, 40 tasks);
  - that the type guidance matters (the random-chain control is missing);
  - gains free of the curriculum. Every memory gain uses a lesson, and Claude wrote both lessons and tasks. f03 and f08
    are direct overlaps; f15 and f25 are compositions of lessons;
  - anything REI acquired herself. This is WORMHOLE (teaching) evidence plus a retrieval and structure mechanism, not
    OUROBOROS evidence.
- **The material is now development material.** The 40 tasks have shaped the reading above. Confirmation needs a new
  set written independently, ideally by someone other than the curriculum's author.

### 6.3 Proposed bars for a replication (to be fixed before it runs)
- **Material:** a fresh set of at least 60 tasks from a different author, or from another non-Rule source, with lesson
  overlap measured and excluded before the run.
- **New controls:**
  - **KG-randchain:** the same number of chain checks over random concept chains of the same lengths;
  - **KG-noqual:** chains without the consistency filter, ranked by length only.
- **Readings:**
  1. the graph helps if KG ≥ max(P, SG, KG-randchain) + 3 on the clean tasks;
  2. the qualifiers matter if KG ≥ KG-noqual + 2;
  3. no regression if KG loses at most 1 task against P;
  4. MAC/FAC is adopted for activation if MF ≥ SG − 1 at no more than 1/10 of SG's task-time activation cost.
- **probe-v1:** PR-ctx would need ≥ P + 2 and ≥ PR-sham + 2 before any further work on it.

## 7. Files
- `exnihilo/probe.py`, `exnihilo/macfac.py`, `exnihilo/concept_graph.py`: the mechanisms (default off).
- `exnihilo/reasoning.py`: peers `probe-v1`, `macfac-v1`, `conceptgraph-v1`. They are registered, but no default plan
  uses them.
- `tests/test_semantic_cognition.py`: 13 tests (budget respected, plain-equivalence of probe's first slice, retrieval
  cost, execution-learned qualifiers, consistent chains, checked peer outputs).
- `examples/sc_fresh_tasks.py`, `examples/sc_study.py`: the material and the runner.
- `results/sc-calibration-2026-12-07`, `results/sc-development-2026-12-07`, `results/sc-fresh-hashes-2026-12-07.json`.

**Not touched:**
- `lineage/rei` (only forks were used);
- every file pinned by `PREREG_EXT1.md`;
- `research/sealed/`;
- Rule et al.'s tasks.

## 8. After Astra's SC-1 assessment: Probe's sham result explained, controls built, a diagnostic and SC-2 (2026-12-07)

### 8.1 Where this agrees and differs with the assessment
- **Agreed:**
  - SC-1 is not confirmation;
  - keep everything separate from EXT-1 and REI-A/REI-B;
  - controls come before combining mechanisms;
  - keep multi-digit inputs;
  - record the sort defect, do not fix it.
- **Differ 1: "without sacrificing any plain solves" needs a qualifier.** KG's chain stage runs before plain search and
  costs at most 3,000 executions. Its composition stage and plain reserve split the rest, so plain search keeps at least
  about 98,000 candidates. Any task plain needs more than that for is at risk. In SC-1 none was, because the composition
  stage found f04 and f37 cheaply. The same split cost SG and MF those two tasks, so the zero is partly luck about which
  tasks need deep plain search.
- **Differ 2: the "+36.4 %" framing.** It is 4 tasks out of 40. Two of them (f03, f08) are direct curriculum overlaps
  that every memory arm gets. On the 37 clean tasks it is 12 against 10.
- **Probe: a mechanistic explanation for "equals its sham", from SC-1's rows.** The two tasks where probe arms beat
  plain search's order by far (f04 at about 21,000 candidates against 158,000; f37 at about 21,000–25,000 against
  179,000) are `h_filter(F, x)` and `h_map(F, x)`. The element function F comes from the fixed higher-order pool, which
  operator costs never touch, so the solution has a single costed operator. Any tiering that leaves `h_filter` or
  `h_map` at tier 1 narrows everything else and finds them early, learned or random. On f20 and f29 the learned costs
  were faster than the sham (20,673 against 106,063; 47,796 against 71,706), but not by enough to change solves.
  - **Reading:** with this language, partial-solution learning over unigram costs mostly acts as a generic narrowing.
  - **Test, if Probe is revisited:** learn costs inside the element pool, or over contextual triples (PR-ctx's f09),
    and compare against a sham that preserves the higher-order operators' tier.
  - **No further Probe work** until that test is designed.

### 8.2 Controls built (`exnihilo/concept_graph.py`, tests in `TestSC2Controls`)

| arm | what changes against KG | question |
|---|---|---|
| `KG-noqual` | `reach(guided=False)`: the same frontier and the same composition opportunities, but no consistency filter and no goal score; chains are checked shortest first | Does type guidance (filter and ranking) matter? |
| `KG-shuf` | `shuffled(graph)`: each concept carries the qualifiers of another concept with the same input and output kinds. The graph's size and its multiset of qualifiers are kept | Do meaningful relationships matter? |
| `MEM-chain` | `beam_chains`, no graph: the same concepts and depth 3, kinds respected, chains chosen by behavioural similarity to the visible outputs (beam 8), up to 20,000 executions charged to C, then the same check allowance | Is the gain just from allowing longer compositions of memories? |
| `MFKG` | MAC/FAC (k = 24 to 48) picks the memories; the graph keeps every operator but only those memories. Activation and encoding are charged | Can cheap retrieval feed the graph? |

### 8.3 Diagnostic on SC-1's development tasks (readings fixed before running)
These 40 tasks are already development material, so this is a **diagnostic, not a test**. It decides which controls
SC-2 must carry and whether MFKG is worth carrying. The run uses the same runner, budget and settings as SC-1, with arms
P, KG, KG-noqual, KG-shuf, MEM-chain and MFKG.

**Readings:**
- **type guidance matters** if KG ≥ KG-noqual + 2;
- **meaningful relationships matter** if KG ≥ KG-shuf + 2;
- **the graph is more than longer compositions** if KG ≥ MEM-chain + 2;
- **MFKG is carried into SC-2** if MFKG ≥ KG − 1 at lower task-time cost;
- whatever happens, f15 is reported per arm.

A KG lead of 1 or less over a control means that control explains the SC-1 gain on this material.

### 8.4 Diagnostic result (`results/sc2-diagnostic-2026-12-07`; source `b4e9d44`; SC-1's 40 development tasks; C = 200,000; 6 workers; 506 s)

| arm | solved of 40 | of 37 clean | gains / losses vs P | visible-only | candidates (M, incl. activation) | activation execs | storage execs | f15 |
|---|---|---|---|---|---|---|---|---|
| P | 11 | 10 | – | 5 | 5.71 | 0 | 0 | no |
| KG | 15 | 12 | f03, f08, f15, f25 / – | 6 | 4.37 | 0 | 7,560 | path, 22,537 |
| KG-noqual | 15 | 12 | f03, f08, f15, f25 / – | 4 | 4.75 | 0 | 7,458 | path, 23,000 |
| KG-shuf | 11 | 9 | f08, f34 / f04, f37 | 5 | 5.59 | 0 | 7,356 | no |
| MEM-chain | 14 | 11 | f03, f08, f15 / – | 7 | 4.55 | 0 | 7,560 | compose, 35,454 |
| MFKG | 15 | 12 | f03, f08, f15, f25 / – | 7 | 4.24 | 9,365 | 33,723 | path, 20,464 |

KG reproduces SC-1 exactly: the same 15 tasks and the same candidate count. The runner is deterministic in candidates.
Accessibility at 4C: f03, f08, f15, f25 and f34 are all unsolved by plain search at 800,000.

**Readings, as fixed in 8.3:**
- **Type guidance matters: not met.** KG-noqual also solves 15, with fewer false fits (4 against 6) and 9 % more
  candidates. The consistency filter and the goal score add nothing to solves.
- **Meaningful relationships matter: met, in a narrow sense.** KG-shuf solves 11 and loses f04 and f37 as well as the
  four gains.
  - Since KG-noqual still uses the true qualifiers to group the frontier into abstract states, the true qualifiers matter
    through *which chains are kept and extended*, not through the final filter.
  - Wrong qualifiers mislead the frontier and the composition stage.
  - Taken with the previous reading: correct execution-learned qualifiers are a usable diversity key for the frontier;
    as a goal filter they are not needed on this material.
- **The graph is more than longer compositions: not met.** MEM-chain, with no graph (a behavioural beam over the same
  concepts and depth), solves 14 and finds f15 too. Of SC-1's 4 gains, 3 are explained by allowing checked compositions
  of memories before search. Only f25 separates them, by 1, below the bar of 2.
- **MFKG is carried into SC-2: met.** MFKG solves 15 with fewer total candidates (4.24M against 4.37M, activation
  included) and less CPU (322 s against 344 s). Encoding cost more (33,723 storage executions), but that is paid once.
  With 152 memories the graph is small, so MFKG's case is scaling, not solves.

**What changes in the SC-1 story:**
- The gain on this material comes mainly from **trying short, checked chains of known concepts before search**, not from
  type-guided relations.
- The concept graph is one good way to pick those chains: abstract-state grouping keeps them diverse. A behavioural beam
  is nearly as good.
- Astra's question "semantic relationships or longer compositions?" is answered, on development material, as **mostly
  longer compositions**. The relationships help only as a frontier key, and only when they are true.

### 8.5 SC-2 design (draft; to be fixed before any SC-2 task is written)
- **Frozen before task construction:**
  - the full source commit and runtime configuration (pulsar stamp, contexts, seeds);
  - the curriculum (`cs_v0.json`, `math_v1.json`) and the G3 corpus.
- **Material:**
  - at least 60 list-function tasks, written by an author other than Claude, blind to the curriculum and to REI's
    operator list;
  - values that include multi-digit and negative integers (the sort defect stays measured, not avoided);
  - direct lesson overlap computed after construction and reported separately; the readings use the clean tasks.
- **Arms:**
  - P (plain);
  - SG (EXT-1's memory);
  - KG;
  - KG-noqual;
  - MEM-chain;
  - MFKG;
  - KG-shuf (the misleading-relations control).
- **Readings on clean tasks:**
  1. **chains help:** max(KG, KG-noqual, MEM-chain) ≥ max(P, SG) + 3, and that arm loses at most 1 task against P
     (McNemar or a sign test reported, p < 0.05 needed to call it significant);
  2. **the graph is the better chain selector:** KG ≥ MEM-chain + 2;
  3. **type guidance:** KG ≥ KG-noqual + 2;
  4. **retrieval scales:** MFKG ≥ KG − 1.
- **Reported:** paired task-level gains and losses, total CPU, candidates including activation, storage executions, and
  visible-only fits.
- **Scaling study (separate, after SC-2):** grow the memory from 152 to about 500 and 1,000 concepts with REI-acquired
  programs (the Cosmos archive and G3-style experience), not Claude-written lessons. Measure solves, activation and
  chain-check cost, and storage cost per arm. The question is whether capability grows without a matching growth in
  retrieval and construction cost.
- **Open, for Frank:**
  - who writes the SC-2 tasks (Frank, Codex in blind context on Frank's quota, or an existing non-Rule source, which
    needs a download approval);
  - whether to push this branch.

### 8.6 The sort defect
REI's `sort` orders by serialized form. This is a substrate limitation, recorded here and in `docs/RESULTS.md` (SC-1).
It is not fixed: EXT-1 and every pinned file are untouched. It is kept as a candidate MIRROR experiment. Can REI find a
counterexample (a list whose sorted output is not non-decreasing under her own `d_gt`), construct a corrected sort, and
validate it, all on a versioned experimental substrate? Future fresh material keeps multi-digit and negative values.

## 9. SC-2: externally authored material (`PREREG_SC2.md`; `results/sc2-2026-12-07`; source `81437c0`)

### 9.1 How it ran
- **Material.** Kimi (`kimi-k3-1-pro`, Verda inference) wrote it in four isolated single-message calls, with no
  retries. They used about 88,000 output tokens; no Verda compute was used. All 120 tasks passed the frozen drop rules
  (15 per family), and every module passed the safety review unedited (`results/sc2-material-2026-12-07`).
- **Run.** Locally, 7 arms, C = 200,000, 2,456 s wall.
- **Lesson overlap.** Two tasks are lesson overlaps (D01 prefix sums, D02 second differences), leaving 118 clean tasks.
- **CPU contention.** The main REI session's unit-test suite ran during part of the run. Solve counts are unaffected
  (budgets are in candidates); per-task CPU is contended for part of the run.

### 9.2 Frozen readings (`examples/sc2_analyze.py`)

| arm | solved of 120 | of 118 clean | visible-only fits | candidates (M) | activation execs | storage execs | CPU s |
|---|---|---|---|---|---|---|---|
| P | 2 | 1 | 4 | 22.96 | 0 | 0 | 2,178 |
| SG | 4 | 2 | 3 | 22.80 | 1,231,574 | 0 | 1,795 |
| KG | 4 | 3 | **8** | 21.94 | 0 | 7,305 | 2,291 |
| KG-noqual | 3 | 1 | 6 | 22.38 | 0 | 7,101 | 2,057 |
| MEM-chain | 4 | 2 | 7 | 22.30 | 0 | 7,203 | 2,081 |
| MFKG | 4 | 2 | 6 | 22.25 | 33,960 | 31,428 | 2,185 |
| KG-shuf | 2 | 1 | 3 | 23.09 | 0 | 6,948 | 2,302 |

- **Primary, KG against P on clean tasks: not supported.** 2 gains (C01, D26), 0 losses, p = 0.5.
- **Secondaries (Holm): none supported.**
  - KG against SG: 2 / 1, p = 1.0;
  - KG against MEM-chain: 1 / 0, p = 1.0;
  - KG against KG-noqual: 2 / 0, p = 0.5.
- **Reliability: failed.** KG has 8 visible-only fits against P's 4 (the bar was P + 2). By the frozen interpretation
  rule, KG is not reported as a gain.
- **Descriptive:**
  - MFKG is non-inferior to KG (2 against 3 clean);
  - KG-shuf equals P;
  - none of the gained tasks (B14, C01, D01, D26) is solved by plain search at 4C.
- **Families.** Every solve falls in four families: Sequence transformations (all arms: A07), Mathematical patterns,
  Multi-step transformations and Combinatorial reasoning. No arm solves anything in Arithmetic, Conditional behavior or
  State-dependent computations, or more than one Aggregation task.

### 9.3 What this means
- **SC-2 cannot discriminate between the arms.** Plain search solves 2 of 120 (1.7 %). With at most 4 solves in any
  arm, no comparison could reach significance. This is the headroom lesson again, at the floor this time: the protocol
  had no headroom gate, and none could be measured without exposing the material before the freeze. The fix for SC-3
  is a frozen gate: if P solves fewer than 15 % of the tasks, the comparison is declared uninformative before the
  other arms are read.
- **A capability finding stands on its own.** On integer-sequence problems written by an independent model, with
  negative and multi-digit values, REI's language and search reach 2 to 4 of 120 tasks at 200,000 candidates. On Rule
  et al.'s tasks (EXT-1) plain search reached 60 of 200. The gap is the material: longer inputs, negative values,
  conditional and stateful rules, and REI's lexicographic `sort`.
- **False fits are the real risk of chaining.** Most visible-only fits are `d_even(...)` programs on boolean-output
  tasks: 8 visible booleans are easy to match by accident. Chain-checking arms try many more short programs, so they
  hit more such accidents (KG 8, MEM-chain 7, MFKG 6, against P 4 and SG 3). Before any chaining faculty is used
  for real, it needs a fit criterion that rejects programs a random-label check would accept, for example a
  minimum-description or held-out-visible split.
- **For the canonical migration:**
  - MAC/FAC still holds as a cost mechanism; SG paid 1,231,574 activation executions here against MFKG's 33,960;
  - the concept graph holds only as a selectable peer with an explicit false-fit warning. No gain on independent
    material is established.

### 9.4 Extra analysis (not in the protocol): solves against per-task CPU
Astra asked for capability against computation. A true matched-CPU comparison needs time-budgeted reruns (plain search
given the memory arm's CPU, and the reverse), and those were not run. This is a within-run proxy: the solves whose
per-task CPU stayed at or below t.

| run | arm | t ≤ 1 s | 2 s | 5 s | 10 s | 20 s | 40 s |
|---|---|---|---|---|---|---|---|
| SC-1 dev (40) | P | 5 | 6 | 6 | 9 | 11 | 11 |
| | KG | 2 | 6 | 13 | 13 | 15 | 15 |
| | SG | 3 | 4 | 11 | 11 | 13 | 13 |
| | MF | 4 | 8 | 10 | 10 | 12 | 12 |
| | PR | 5 | 7 | 9 | 10 | 11 | 11 |
| SC-2 (120) | P | 2 | 2 | 2 | 2 | 2 | 2 |
| | KG | 2 | 2 | 3 | 4 | 4 | 4 |
| | MFKG | 2 | 2 | 4 | 4 | 4 | 4 |
| | SG | 2 | 2 | 4 | 4 | 4 | 4 |

- **Below about 1 s per task, plain search leads.** The memory and graph arms pay a fixed start-up cost (activation,
  chain checks, the guard).
- **From about 5 s, the chaining arms lead** on SC-1's material.
- SC-2's CPU is partly contended (9.1), and its counts are at the floor.
