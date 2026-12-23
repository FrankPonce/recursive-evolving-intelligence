# L1: impasses, unrealizability, and learning from unsolved tasks

Research note for the when-to-ask question (2026-12-22). Reading only: no external code was run or loaded, no
checkpoints or data were downloaded. Source files were read either as working-tree text in the local clones or as raw
source text from GitHub at a pinned commit. Two paper PDFs (Blaze, Nay) were fetched as text to check numbers.

Every item is tagged **[code]** (read in source at the named commit), **[paper]** (a claim in a paper, checked at the
source unless noted), or **[memory]** (from background knowledge, not re-checked this session; treat as unverified).

## The question, restated for REI

REI sees only visible examples, her own search, and her own library. About 73 % of failed tasks are solved once the
task's own missing concepts are supplied (oracle). "Why the search stopped" is useless (always budget). Clusters of
similar failures did not work. So we want signals for:

1. WHICH lesson: describe what is missing without naming it.
2. WHICH FAILURE FIRST: the lesson that opens the most tasks.
3. WHEN NOT to ask: more search, or a concept she already owns, would do.
4. DID IT HELP.

## Summary of what each line gives

| line | useful signal for REI | verdict |
|---|---|---|
| Soar impasses + chunking | a typology of why a decision can't be made (tie / conflict / constraint-failure / no-change); chunking only compiles what subgoal search already derived | useful as a frame for WHEN NOT to ask (tie = more search; no-change = missing knowledge); chunking itself gives no lesson selection |
| Repair theory, EBL | impasse -> local repair; EBL utility problem | frame only; the utility problem is a warning for DID IT HELP |
| Unrealizability (Nope, Nay, Blaze AFTA) | a proof that no program of the grammar fits the (visible) examples, computed by an abstract fixpoint over the grammar on the examples | **strongest idea**: an abstract reachability check on visible examples can certify "a concept is missing" and the abstract property that fails describes it |
| Popper learning from failures | failed hypotheses -> constraints that prune generalizations/specializations; minimal unsatisfiable sub-programs; "no solution" when the bounded space is exhausted | useful pattern for describing *why* near-misses fail; the exhaustion proof needs a bounded, fully searched space (REI never gets there) |
| DreamCoder unsolved tasks | unsolved tasks contribute nothing to compression; they are retried, optionally ordered by recognition-model entropy; ground-truth programs can be injected ("supervision") | the supervision path is exactly REI's oracle; nothing to learn about *detecting* a missing concept |
| Stitch | compresses solved programs only | useless for this question |
| LILO | unsolved tasks clustered by natural-language embeddings; an LLM writes one function per cluster | clusters-of-failures again (already failed in REI) plus language REI does not have; useless as a detector |

## 1. Impasse-driven learning

### 1.1 Soar impasses [code]

Soar, github.com/SoarGroup/Soar at commit `6956c1942254c5b3f428bdd634a2a071511fe4c3` (2026-12-18).

- Impasse detection is in `Core/SoarKernel/src/decision_process/decide.cpp`:
  - `run_preference_semantics` (line 1131) evaluates the preferences for a context slot and returns an impasse
    type: `CONSTRAINT_FAILURE_IMPASSE_TYPE` when more than one candidate is *required* or a required one is also
    *prohibited* (lines 1247, 1258); `CONFLICT_IMPASSE_TYPE` when better/worse preferences form a cycle (line 1459);
    `TIE_IMPASSE_TYPE` when several candidates remain and are not all indifferent (line 1855).
  - `decide_context_slot` (line 2927) adds the fourth kind: `NO_CHANGE_IMPASSE_TYPE` when the slot is not decidable
    (line 2940) or when preference semantics produced no winner at all (line 3006, "no winner ==> no-change impasse").
  - `create_new_impasse` (line 1896) builds the substate; `create_new_context` (call at line 2762) pushes it below
    the bottom goal and records state-no-change vs operator-no-change.
- Chunking (explanation-based chunking, EBC) is triggered when a substate returns a result to a superstate:
  `Core/SoarKernel/src/soar_representation/instantiation.cpp:1339` calls
  `Explanation_Based_Chunker::learn_rule_from_instance` (`explanation_based_chunking/ebc_build.cpp:751`), which
  runs `perform_dependency_analysis` (`ebc_backtrace.cpp:432`, backtracing through instantiations via
  `backtrace_through_instantiation`, line 159), collects the superstate conditions that the result depended on
  ("grounds"), variablizes them (`ebc_variablize.cpp:262`) and adds the rule to the Rete. If no grounds exist the
  chunk is abandoned (ebc_build.cpp:838, `if (!m_lhs)`).

What matters for REI:

- The impasse type is computed from *the agent's own decision state*, not from the outcome. A **tie** means
  "knowledge exists but cannot discriminate" (the remedy is search or ranking knowledge). A **no-change** means
  "no knowledge proposes anything" (the remedy is new knowledge). REI's budget exhaustion is always a tie in this
  sense, which is why "why the search stopped" carried no information: she never reaches a no-change state because a
  bottom-up enumerator always has more candidates.
- Chunking never creates knowledge the subgoal did not derive; it caches a derivation. In REI terms it is library
  learning from solved tasks, which REI already does. It does not tell an agent which outside lesson to request.
- The REI translation of the tie/no-change split needs a way to tell "the target is reachable but not yet reached"
  from "the target is unreachable with what I own". Section 2 gives one.

### 1.2 Asking a teacher at an impasse [paper, partly memory]

Rosie (Soar-based interactive task learning; Mohan & Laird, AAAI 2014,
<https://ojs.aaai.org/index.php/AAAI/article/view/8756>) asks the human instructor when processing fails and learns
from the answer with an interactive EBL variant. The companion paper states that Rosie "engages the human instructor
in a subdialog if it fails at any stage" (Mohan, Mininger & Laird 2014). That it is triggered by Soar impasses
specifically is my recollection [memory], not confirmed in the text fetched. Material: tabletop robot tasks; no
program-synthesis measurements. Relevance: the trigger in Rosie is a *specific* missing item (an unknown word, an
unknown goal), so the question names its object. REI's problem is that her failures do not name their object.

### 1.3 Repair theory and EBL [memory]

- Brown & VanLehn (1980), repair theory: a procedure that reaches an impasse (a step that cannot apply) invokes a
  local repair heuristic; systematic student bugs are explained as impasse + repair. VanLehn (1988), "Toward a theory
  of impasse-driven learning": learning happens at impasses. Useful idea: an impasse is *local* (a specific step of a
  specific procedure), which is what lets the repair or the lesson be targeted.
- EBL (Mitchell, Keller & Kedar-Cabelli 1986; DeJong & Mooney 1986) and the **utility problem** (Minton, PRODIGY,
  around 1988-1990): learned control rules can slow the system down; PRODIGY kept a rule only when estimated savings
  exceeded its match cost. Numbers not re-checked. Relevance: DID IT HELP should be measured on charged work over
  the tasks the lesson was predicted to open *and* on the rest, since a lesson can slow other tasks (REI already
  knows this from library growth).

Verdict for line 1: a frame, not a mechanism. The tie/no-change distinction is the right shape for WHEN NOT to ask,
but REI needs a computable stand-in for "no-change", which line 2 supplies.

## 2. Proving that no program in the language fits

### 2.1 Nope (CAV 2019) [paper]

Hu, Breck, Cyphert, D'Antoni, Reps, "Proving Unrealizability for Syntax-Guided Synthesis",
<https://arxiv.org/abs/1905.05800>.

- Signal: the problem restricted to a finite example set E is unrealizable implies the full problem is unrealizable
  (Lemma 1). The grammar is encoded as a nondeterministic recursive program over E whose assertion fails only if some
  term meets the specification on all examples; a program verifier (SeaHorn) proves the assertion safe. Examples are
  added by a CEGIS loop.
- Measured: 59 of 132 variants of 60 SyGuS LIA benchmarks, average 15.59 s; the variants restrict the grammar
  (LimitedIf, LimitedPlus, LimitedConst). Incomplete: Lemma 2 gives an unrealizable problem whose every finite
  restriction is realizable. Bit-vector benchmarks excluded (SeaHorn unsound there). Code: not stated (only ESolver
  is linked).
- Fairness: the benchmarks were built to be unrealizable by restricting grammars; it is a proof-capability test,
  not a test of whether the proof helps a learner.

### 2.2 Nay (PLDI 2020) [paper]

Hu, Cyphert, D'Antoni, Reps, "Exact and Approximate Methods for Proving Unrealizability of Syntax-Guided Synthesis
Problems", <https://arxiv.org/abs/2004.00878>.

- Signal: **grammar flow analysis (GFA)** on the examples. For each nonterminal N, compute an abstract value
  n_E(N) over-approximating the set of output *vectors* (one component per example) that terms derived from N can
  produce. Equations follow the grammar productions; the solution is a least fixpoint. The problem on E is
  unrealizable if no vector in n_E(Start) satisfies the specification (an SMT query).
- Exact version (naySL): semi-linear sets, solved by Newtonian program analysis; exact for LIA and CLIA on finite E,
  giving a decision procedure for those problems on finite examples. Approximate versions: predicate abstraction,
  widening, or constrained Horn clauses (nayHorn).
- Measured (same 132 benchmarks): naySL 70/132, average 1.97 s; nayHorn 59/132, average 0.63 s; Nope 59/132, average
  15.59 s; naySL solved 11 Nope could not. Cost of naySL grows roughly exponentially with the number of nonterminals
  and with 2^|E|; only benchmarks needing at most 4 examples were solved. Code: not stated in the paper text read.

### 2.3 Blaze (POPL 2018) [paper]

Wang, Dillig, Singh, "Program Synthesis using Abstraction Refinement", <https://arxiv.org/abs/1710.07740>.

- Signal: an **abstract finite tree automaton** (AFTA) whose states are abstract values (predicates) on the examples.
  Algorithm in Fig. 7, line 4: "if L(A) = ∅ then return null"; the text says an empty AFTA language is "a proof that
  there is no DSL program that satisfies the" examples. Spurious candidates are refined away with proofs of
  incorrectness.
- Measured: 108 SyGuS string benchmarks, Blaze 90 solved (average 0.49 s), CFTA (concrete FTA) 56; baselines run
  interactively "to cast them in the best light". Important negative: all techniques, Blaze included, **timed out**
  on 18 `univ_x` benchmarks whose desired program "cannot be expressed in the underlying DSL". The emptiness proof
  exists in principle but did not fire in practice on the inexpressible tasks.
- Code: not checked (Java; no repository confirmed this session).

### 2.4 Later work [paper, abstracts only]

Unrealizability logic (Kim, Hu, D'Antoni, Reps, POPL 2023, <https://arxiv.org/abs/2211.07117>) and Wuldo (Nagy, Kim,
Reps, D'Antoni, OOPSLA 2024, <https://arxiv.org/abs/2401.13244>): Hoare-style proofs about infinite sets of programs;
reusing proven nonterminal summaries is reported 1.96 times as fast as proving from scratch. Benchmark counts: not
stated in the abstract. These target verification of program sets, too heavy for REI's per-task loop.

### 2.5 What this could be in REI

REI's bottom-up search with observational equivalence (OE) already *is* a concrete FTA over the visible examples:
each pool entry is a value vector, one component per example. Two consequences:

1. **The concrete version cannot prove anything under a budget.** Exhausting all programs up to size k modulo OE is
   a certificate "nothing of size <= k fits", but REI always stops on budget, and Blaze shows even a complete
   AFTA did not prove inexpressibility in practice (18 univ_x timeouts).
2. **The abstract version can be cheap and size-independent.** Run a GFA/Kleene fixpoint over *types* (the
   nonterminals of REI's typed DSL plus owned library entries) in a small abstract domain over the visible example
   vectors, and check whether the target output's abstract value is reachable. Candidate domains, each cheap and each
   naming a *property*, not an operator:
   - **length relation**: for list outputs, the set of reachable (input-length -> output-length) relations,
     represented as linear forms a + b*len(x) per example vector (a semi-linear set, Nay's domain applied to lengths).
     If the target's lengths are outside the closure, the missing concept is "something that changes length this
     way" (for example, duplicates, pairs, or grows by more than any owned op allows).
   - **value provenance**: is every output element in the closure of {input elements, DSL constants} under owned
     operations' abstract semantics? If the library can only select, reorder, or filter, a new value in the output
     proves an arithmetic or construction concept is missing.
   - **order/multiset**: output a permutation of input? sorted? a sub-multiset? A target that is a non-sorted
     permutation with no owned permuting operator other than sort/reverse is an abstract no-change.
   - **sign/parity/range** for int outputs; **character-class/length** for text.
   If the target is abstractly unreachable: a soundly proven "no-change" (ask; the failing property describes the
   lesson). If it is abstractly reachable: a "tie" (more search, better ranking, or composition of owned concepts may
   do; do not ask yet). This is the WHEN NOT to ask answer, with a guarantee in one direction only: abstract
   reachability does not mean concrete reachability, so "reachable" is not proof that no lesson is needed.
   Soundness requires each owned operator's abstract transformer to be a true over-approximation; a wrong transformer
   silently turns into a false "missing concept" claim, so transformers need unit tests against the concrete ops.
   Cost: the fixpoint is over (types x abstract values), independent of program size; no example inputs beyond the
   visible ones are needed.

Open risk: on REI's failures, the missing concept may often be expressible-in-principle at a large size (a
composition), in which case every abstract check says "reachable" and the signal is silent. The oracle's 73 %
counts concepts that *help*, not concepts that are *necessary*. A first test should therefore measure how many
oracle-helped failures are abstractly unreachable under each domain (a development count on existing failure
records), before building anything else.

## 3. What learners do with unsolved tasks and partial programs

### 3.1 DreamCoder [code]

Local clone `D:/Repos/arena/dreamcoder-ec` at cb0e63f (working tree only).

- Unsolved tasks have empty frontiers and contribute nothing to compression: `consolidate` in
  `dreamcoder/dreamcoder.py:668-695` passes all frontiers to `induceGrammar`, and empty frontiers carry no programs.
- The **supervision** path: for an unsolved task that has a ground-truth program, `dreamcoder.py:679-683` replaces
  its empty frontier with the supervised program (`Frontier.replaceWithSupervised`, `dreamcoder/frontier.py:147`)
  before compression. This is the same thing as REI's oracle lesson; DreamCoder has no mechanism to decide when to
  use it.
- Task ordering for retries (`dreamcoder/taskBatcher.py`): `UnsolvedTaskBatcher` (line 66) retries tasks solved
  fewer than two times; `UnsolvedEntropyTaskBatcher` (line 152) and `UnsolvedRandomEntropyTaskBatcher` (line 173)
  pick unsolved tasks with the **lowest entropy of the recognition model's predicted grammar**
  (`entropyRandomBatch`, line 83; `RecognitionModel.taskGrammarEntropies`, `dreamcoder/recognition.py:803`). The
  signal is "the model is confident what this task needs". Measurement of these batchers: not stated in the DreamCoder
  paper as far as I know [memory]. For REI, a low-entropy failure is a candidate for "more search would do" (the
  model knows what to use), a high-entropy failure for "something unfamiliar is needed"; but this needs a trained
  recognition model and was never validated as a lesson signal.
- Enumeration budgeting (`dreamcoder/enumeration.py:78-178`) enumerates in description-length bands
  (`lowerBound`, `upperBound`, `budgetIncrement`); completing a band is a certificate "nothing under this cost
  fits under the current grammar". It is not used as a learning signal.

### 3.2 Stitch [code]

Local clone `D:/Repos/arena/stitch` at 350804b. A grep of `src/*.rs` for unsolved/partial/failure finds nothing
beyond pattern holes in the compression search (`src/compression.rs`, `HoleChoice`, line 800). Stitch compresses a
corpus of solved programs only. Useless for this question.

### 3.3 LILO [code; no license, described only]

Local clone `D:/Repos/arena/lilo` at 7812c49.

- `src/models/sample_generator.py:47-48, 418-424`: an option draws the prompt's final task from **unsolved** training
  tasks, so LLM-guided synthesis targets unsolved tasks, with solved tasks as in-context examples.
- `src/models/gpt_abstraction.py:385-431` (`_get_task_examples`): collects tasks with empty frontiers, clusters
  their natural-language embeddings with KMeans, and gives each cluster's descriptions to an LLM to write one new
  function per cluster. Whether this path is part of the reported LILO results: not stated in what I read.
- For REI: this is clustering of failures (already failed in REI) plus language descriptions and an external model
  REI does not have at run time. Useless as a detector.

### 3.4 Popper: learning from failures [code]

github.com/logic-and-learning-lab/Popper at commit `1048be967d0abf90334273761424088af94664d1` (2026-12-15).

- `popper/loop.py:155` `build_constraints_noiseless`, after each hypothesis is tested:
  - covers all positives -> prune generalizations (lines 165-167);
  - covers too few positives -> prune specializations (lines 169-171), and look for **minimal unsatisfiable
    sub-programs** (lines 180-186) via `UnsatCoreFinder.explain_incomplete` (`popper/unsat.py:14`, recursive search in
    `explain_totally_incomplete_aux`, line 50): it generalizes the failed program, keeps generalizations that still
    cover nothing, and yields the minimal ones as constraints (a body that is unsatisfiable on the background
    knowledge becomes an `UNSAT` constraint banning every program containing it);
  - inconsistent (covers a negative) -> prune generalizations, and `explain_inconsistent` (line 428) finds the
    individual rules responsible (lines 239-247).
- The search ends either on timeout (`loop.py:68-70`) or when the generator has no more programs; with no solution
  found, `best_hypothesis` stays empty (`loop.py:152`). Within Popper's bounds (max rules, body size, variables) and
  without timeout, exhaustion is a proof that no program in the bounded language fits.
- Papers: Cropper & Morel, "Learning programs by learning from failures" (MLJ 2021, arXiv 2005.02259) [memory for
  numbers, not re-checked]; Morel & Cropper, "Learning logic programs by explaining their failures"
  (<https://arxiv.org/abs/2102.12551>): the abstract gives no numbers, only that explanation can "drastically reduce
  hypothesis space exploration and learning times".
- For REI: the idea worth borrowing is the **minimal failing sub-program**: Popper explains a failure by the smallest
  part of a candidate that already makes it fail. REI's analog: for near-miss candidates (programs right on some
  examples or on part of the output), find the smallest subterm whose value vector already rules out success. This
  sharpens a description of what is missing. Popper's exhaustion proof needs a bounded space fully searched, which
  REI does not reach.

## 4. A concrete proposal assembled from the lines above (not from any one source)

These are my proposals; none was measured anywhere in this form.

1. **Abstract no-change test (WHEN NOT to ask; WHICH lesson).** Section 2.5. Ask only when the target is abstractly
   unreachable; the failing domain property is the description ("outputs longer than any owned op can produce",
   "output values not derivable from inputs and constants").
2. **Missing-operator spec from the pool (WHICH lesson, concretely).** After a failed search, for each pool value
   vector v (and pairs v1, v2 for binary), check whether the mapping v_i -> y_i (per example i) is *functional*:
   equal inputs must map to equal outputs. A functional mapping is a candidate I/O spec for one missing unary (or
   binary) concept: "a function that takes these values to these outputs". This is the witness/subgoal idea of
   FlashMeta (Polozov & Gulwani 2015) and Soar's operator-no-change subgoal, applied to REI's own pool. It is a cheap
   hash join over the pool. It is weak on its own (with few examples many mappings are functional), so rank by
   simplicity of v's program and by agreement across tasks.
3. **Which failure first.** Union the candidate specs across failed tasks: two tasks plausibly need the same lesson
   when their candidate mappings are jointly functional (no contradicting pair) and share an abstract signature. The
   lesson that the largest jointly-consistent group points to is asked first. Unlike clustering failures by task
   similarity (which failed), this groups failures by *what the missing piece must do*.
4. **Did it help.** Pre-register, for each lesson, the set of tasks predicted to open; after the lesson, rerun under
   work budgets and count predicted vs unpredicted openings and the charged-work change on tasks that were already
   solved (utility problem, 1.3).

First test, cheap and on existing records (development data): for the failures where the oracle helped, how many are
abstractly unreachable under each candidate domain, and how many unhelped failures are falsely flagged? That decides
whether item 1 is worth building.

## 5. Useless lines and why

- "Why the search stopped" as an impasse type: under a budget, a bottom-up enumerator is always in a tie, never a
  no-change; Soar's typology needs a decision procedure that can run out of proposals, which REI's search cannot.
- Concrete exhaustion proofs (complete FTA, Popper's empty generator, DreamCoder's completed bands): they require
  searching the bounded space to the end; REI's budgets never get there, and Blaze's 18 inexpressible univ_x tasks
  timed out rather than being proven.
- Exact unrealizability (Nope, naySL): built for LIA/CLIA grammars, exponential in 2^|E| and nonterminals, solved
  only problems needing at most 4 examples, and needs an SMT/verification stack. The *idea* (GFA over examples) is
  the useful part; the exact machinery is not.
- Stitch: no handling of unsolved or partial programs.
- LILO: clusters unsolved tasks by language and asks an LLM; REI has no language descriptions and clustering
  already failed.
- DreamCoder: unsolved tasks are only retried; supervision is an oracle with no trigger.

## Sources

- Soar: <https://github.com/SoarGroup/Soar/tree/6956c1942254c5b3f428bdd634a2a071511fe4c3>
- Popper: <https://github.com/logic-and-learning-lab/Popper/tree/1048be967d0abf90334273761424088af94664d1>
- Nope: <https://arxiv.org/abs/1905.05800>
- Nay: <https://arxiv.org/abs/2004.00878> (PLDI 2020, <https://doi.org/10.1145/3385412.3385979>)
- Blaze: <https://arxiv.org/abs/1710.07740> (POPL 2018, <https://doi.org/10.1145/3158151>)
- Unrealizability logic: <https://arxiv.org/abs/2211.07117>; Wuldo: <https://arxiv.org/abs/2401.13244>
- Morel & Cropper: <https://arxiv.org/abs/2102.12551>
- Mohan & Laird 2014: <https://ojs.aaai.org/index.php/AAAI/article/view/8756>
- Local clones: DreamCoder cb0e63f, Stitch 350804b, LILO 7812c49 (working trees under `D:/Repos/arena/`)
