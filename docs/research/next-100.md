# The next 100 points: an attack on the proposals, and a ranking (2026-12-22)

Asked by the owner. One pass: reading and arithmetic, no run. Base `b768838`. Labels: [ours] a committed record;
[paper-memory] a paper I know and did not reopen today; [search] a search summary only; [guess].

## 1. Is the diagnosis right? Yes, and it can be said exactly

**The bottleneck is description length in her language.** Enumeration is universal search over her operators. Levin's
bound: a program of K bits costs about 2^K runs, and no search order beats that by more than a constant [paper-memory:
Levin 1973; Schmidhuber's OOPS, [arXiv cs/0207097](https://arxiv.org/abs/cs/0207097)].
- One level is log2(16.6) = 4.05 bits [ours: growth 16.6]. A 10 s solve runs at most 185,000 candidates = 17.5 bits,
  about level 4.
- The 8 hard concepts whose programs were checked sit at levels 9, 14 and 21 (lowest, median, highest) [ours: FORM-CHECK]:
  **36 to 85 bits.** The gap is 2^19 to 2^68.
- So 600 s (6 more bits) buys one concept, and 16 or 32 cases buy none: the examples already fix the function. The limit
  is computation, not evidence.

Theory leaves three ways out: (a) make the concept short by adding primitives; (b) supervise the steps between, so each is
short; (c) a prior learned from very large data, which is excluded at test time. With step labels a task that is
exponentially hard end to end becomes polynomial [search: [arXiv 2204.02892](https://arxiv.org/abs/2204.02892), ICLR 2023;
proved for gradient learners, and the same counting holds for search]. **Anything that is not (a) or (b) is the same
search again.**

**The strongest reason the diagnosis could mislead: the 24 concepts are how the test was built.** dev592 was generated
as compositions of 6 concepts per family, so "24 concepts hold 300 points" is partly its design. Where tasks were not
built that way, concept teaching earned nothing: TEACH +0 and lessons +1 on dev83; no relative-filter task among 58
failures of dev83 and SM55 [ours]. So +100 on dev592 by acquiring its concepts would show that she can be taught a
curriculum. That is worth showing, under that name.

**A second caution: every learning negative so far ran through one narrow route.** CURRICULUM-2, 2b, STEPPING-STONES and
SMALLER-LESSONS offered learned procedures only as one call on the raw input, outside any loop body [ours: DIAGNOSIS-2].
With the right pieces visible, a bare enumerator found 51 of 59 steps. Those four negatives are confounded. None of them
tested (b).

## 2. The proposals, in order of importance

- **P1 VISIBLE: keep, it is the experiment that matters.** It is the first clean test of (b). **A pass shows** that with
  a teacher's cut and the right pieces in sight each step is within her 17 bits. **It does not show** that she can find
  the cut (self-made sub-goals: 10 of 133), nor that pieces stay usable among many: VISIBLE offers only the step's own
  pieces, which is a perfect picker. **A fail** (under 24 of 47) with pieces visible would mean the steps themselves are
  too long or of forms she cannot build; then the lesson grain is wrong and (a) is the only way left.
- **P3 PERFECT-OFFER: keep, run right after.** It prices the picker P1 assumes. One number is already known: with the
  family's 6 exact concepts offered and the family known, 455 of 592; with the task's own, 483 [ours: ORACLE-2]. So six
  entries cost 28 tasks. The open question is 64 or more.
- **P2 teacher: change.** Do not ask for examples: more cases did nothing, and the bound says why. Ask for **steps**.
  A lesson is a chain of intermediate values, each step short. Measure against a placebo-lesson arm and count teacher
  answers as cost.
- **P4 ONE REI: keep as plumbing.** No points on the 724. It is where taught pieces must end up.
- **P5 shared concept across failed tasks: kill.** Suppose it works perfectly and pins the table of c from several
  tasks. That is c's alone task with more cases, which she already fails at 16 and 32 cases. It delivers evidence, and
  evidence is not what is missing. The nearest published line, predicate invention in meta-interpretive learning,
  invents shared predicates only inside a small fixed set of rule shapes [paper-memory]; it does not escape the count.

## 3. Three proposals

### N1. A textbook: standard list functions as primitives, written once, blind (route a; not a variant of P1 to P5)
- **Mechanism.** An offline teacher writes 50 to 150 functions from the functional-programming canon (group runs,
  rotate, interleave, histogram, running extremes, partition by key, digit functions) with no sight of any task set.
  Each is checked by execution on generated cases and installed as one metered operator, closed to the enumerators and
  opened per task by N2. A concept at level 14 becomes 1 symbol, about 6 bits.
- **Why it changes what can be built:** it is route (a). ORACLE-2 already measured the ceiling of exact concepts as
  operators: +272 with a family's six.
- **Source.** Every working synthesizer rests on a hand-chosen DSL; DreamCoder and LILO grow one
  ([arXiv 2006.08381](https://arxiv.org/abs/2006.08381), [arXiv 2310.19791](https://arxiv.org/abs/2310.19791))
  [paper-memory]. They assumed solved tasks to compress from, or a language model in the loop. REI has neither at test
  time and needs neither here: the teacher works offline, once.
- **Kill test (custodian count, no solver, under an hour).** The teacher writes the first 50 blind. The custodian counts
  how many of dev592's 24 concepts equal a textbook function, or one step from one, on 40 fixed inputs. **Fewer than 6
  of 24: dead.** The same count on the sealed families' concept lists, totals only, says whether it travels.
- **Gain [guess].** If half the concepts are covered and a task needs about 2.3 of them, 0.5^2.3 = 20 % of +272, about
  **+55 before picker losses.** Low confidence. It is knowledge, labeled taught, not learning.

### N2. A detector per entry, trained on her own dreams, judged once per task
- **Mechanism.** For each library or textbook entry, generate tasks that use it (exact execution makes these free) and
  fit a small classifier from input-output features to "this entry is used". At solve time score every entry once and
  open the top 6. The cost is 64 scores per task, not per candidate, so it meets the cost constraint that stopped the
  guides.
- **Why:** it holds branching near 16.6 while the vocabulary grows; without it every added entry pushes growth toward
  70.
- **Source.** DreamCoder's recognition model prices library entries per task [ours: survey, read in code]; it assumed
  a neural net over thousands of dreamed tasks, which is cheap here. REI's own NEURO-A predicted base operators for +5.
- **Kill test.** PERFECT-OFFER's bound under +100: dead with it. Otherwise on generated compositions of unseen depth:
  **recall of the needed entries in the top 6 under 80 %: dead.**
- **Gain:** none alone. It decides how much of N1 and N3 survives. 0.8^2.3 = 60 % at that recall.

### N3. Step lessons with visible pieces (P1 and P2 made one route b)
- **Mechanism.** A lesson is a chain of intermediate values for a concept, written by a teacher who sees the concept and
  never the test tasks. Each step is an ordinary small solve with earlier pieces visible, kept through the gate, opened
  later by N2.
- **Kill test: VISIBLE itself, at its frozen bar.** Then a fresh-concept test with a placebo-lesson arm.
- **Gain on dev592 if its own 24 concepts are taught [guess]:** 17 of 24 acquired gives 0.45 of 272 = 120; times N2's
  0.6 = **about +70.** That is teaching to the test and must be reported so.

## 4. The honest test

+100 on dev592 with lessons on dev592's concepts is a ceiling, not a result. What would mean she learned:
- **sealed families** nobody tuned on, each a stream: lessons or textbook first, then exams on compositions;
- **arms:** base; textbook (frozen before the families are opened); lessons from the custodian; placebo lessons;
- **score:** extra right minus 2 times extra wrong on later sessions, against learning off, with teacher answers and
  work reported;
- **labels:** every point taught or acquired. Textbook author and family author are the same vendor, so overlap
  between them is itself an effect; an outside benchmark is needed before any wider claim.

## 5. Recommendation

**Build first: nothing new. Read VISIBLE, then run PERFECT-OFFER.** Together they say whether route (b) works and what a
picker is worth. In parallel, with no solver work: the textbook's first 50 functions and the custodian's coverage count.
Whichever of N1 and N3 survives is then built with N2.

**Stop:** P5; any acquisition from examples alone (ASK with examples, more cases, more seconds); more search-order work.
The bound says these cannot reach 36 bits, and the records agree.

**What each VISIBLE outcome means, written before its numbers:** pass on inner and final steps: route (b) is open, build
N3 and N2. Pass on inner steps only: pieces are learnable and the last join is the gap; check the final steps' forms.
Fail with at most 10 % wrong pieces: the steps are too long, so finer lessons or the textbook. Fail with many wrong
pieces: the gate is the problem, and nothing kept can be trusted until it is fixed.

---

**Source check (added 2026-12-23, by the main session; the text above is unchanged).** The arXiv abstracts of the four
linked papers were opened. Full texts were not read, and Levin 1973 was not opened.
- **arXiv 2204.02892** (Wies, Levine and Shashua, "Sub-Task Decomposition Enables Learning in Sequence to Sequence
  Tasks", ICLR 2023): the abstract supports the direction. Intermediate labels make some otherwise unlearnable tasks
  learnable, provided the task splits into polynomially many simple sub-tasks, each depending on O(1) earlier results.
  It concerns learned sequence-to-sequence models. "Exponentially hard becomes polynomial" is not the abstract's
  wording, and carrying the argument over to program search is our own counting argument, not that paper's result.
- **arXiv cs/0207097** (Schmidhuber, OOPS): the abstract supports reuse of earlier solutions. It states no 2^K bound or
  constant factor; do not cite the abstract for the bound.
- **arXiv 2006.08381** (DreamCoder) and **arXiv 2310.19791** (LILO): the abstracts support "grow a library". LILO has a
  language model in the loop. That both rest on solved tasks to compress is not stated in the abstracts.
- Before any of these supports a claim in the paper, the relevant section of the full text must be read.
