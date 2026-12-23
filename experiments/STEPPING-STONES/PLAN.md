# STEPPING-STONES (revised): give REI the pieces of composed ideas as short, reusable, checked steps

**Status:** FROZEN (2026-12-22) with its harness at this commit, on the main session's confirmation; the material's three
SHA-256 hashes match mbx's (concepts.json 393ba84b…, concepts.py 8e4f326e…, witnesses.json 0351d102…). Nothing in the rule,
arms, budgets or material changes from here. Direction approved by the owner; research in
`docs/research/acquiring-large-concepts.md`.

**Smoke (one line, its scores not used for anything):** sst1 on the real material at e2da883 (first 3 concepts, tiny
budgets, 8 vCPU): witnesses, parts alone, arms A to D, the 724 sample and the summary ran, exit 0, no error rows.

**Base:** main, single-shot default (scoreboard 184/2). **Material:** written by a same-vendor model (mbx), which is
development evidence, disclosed on every result.

## What a pass would and would not show

**The parts come from a teacher** (the material's author). A pass shows that a teacher who knows the decomposition can
raise her score through steps she checks and keeps. It does **not** show that she can find the parts herself. In every
published system read (DreamCoder, Zhao et al., the Minimalist Machine), the parts or the order also came from the
authors.

## Question

Does learning a concept's parts, kept only after an honest check, raise her score on **new tasks that need the idea**?

(a) "The concept itself is acquired" is reported, but transfer decides.

## Material (SPEC-mbx.md)

**16 concepts,** chosen so that today's single shot rarely acquires them from examples. That is measured by arm A, not
assumed from a node count. The old premise "nothing above 22 nodes" is replaced: witness size is a poor measure (H09 at
22 and H12 at 10 were both found at 15 nodes), and some misses are short programs of an unreachable form (window, filter
and index bodies).

**Mix:** at least 6 concepts are short but of such a form, and at least 6 are long and plain.

**Per concept:**
- 2 to 4 parts, a matched placebo set, and 4 transfer tasks;
- 2 of the transfer tasks are **chains** (the concept, then a step);
- 2 are **not chains** (a branch, a derived input, inside a higher-order body, or combined with another concept). Even
  with perfect pieces, ORACLE-1 solved chains 36 of 46 but non-chains only 3 of 31. That count dates from before
  COMPOSE-1 was built for those shapes; mbx is asked for ORACLE-2's split.

**Input types (agreed with mbx):** concepts and transfer tasks take one integer list; parts may also take one whole
number (element functions, predicates). For number inputs only the enumerating stages work, so fewer such parts are
expected to be acquired alone; integrity and the alone results are reported split by input type. Transfer witnesses
call the concept as `["@S01", arg]`; the runner installs the concept's witness under that name before checking
witnesses. Node counts take a constant as one node.

**Part types follow the concept.** At least a third of all parts are not list → list (predicates, element functions,
lookups): the pieces she lacks. Results are reported by store (named entry or procedure).

**Two groups, reported apart:** short concepts of a hard form, and long plain ones. The short group may have no natural
parts within reach (native works on wider forms separately). **Stated beforehand:** if only the long group gains, the
claim covers only that group. Position questions are not part of this test (native).

## Steps (harness only; no REI code change for the test)

1. **Each part alone first,** from 8 examples at 10 and 60 reference s. Reported split by form (body inside or outside
   the enumerator's pools), by size and by type.
2. **The gate before keeping** (revised after RULE-CHECK, see below):
   - 20 broad typed inputs drawn from the concept's whole natural domain, wider than the worked cases: for lists,
     empty, negatives, repeats, sorted, long and large values; for a single whole number, zero, negatives, small and
     large. They are answered by the teacher (the author's reference). The material's rules are defined on the widest
     natural domain; inputs where the reference says "not defined" (only where the rule has no meaning) never count for
     or against a piece.
   - **The gate is unproven.** Inside the domain, 5 broad questions exposed only 14.7 % of TEACH's wrong programs, and
     5 near ones 39.4 %. This run measures it on its own terms (rule 5).
   - All 20 right: kept.
   - A mismatch: one relearn round, with the mismatching inputs added as worked cases, then 20 **new** inputs; kept only
     if all are right.
   - At most 40 gate answers plus the relearn cases per piece; the total per arm is reported.
3. **Keeping uses REI's existing stores:**
   - list → list parts as named library entries (`rei.library`, called by name in ordinary search, `Rei._named`);
   - parts of other types as learned procedures (`rei/taught.py`, offered by CURRICULUM-2b's relevance stage).
4. **The target:** from 8 examples, with what was kept, then **the same gate in every arm**. D checks its placebo parts exactly as B checks its parts. The total number of teacher answers per
   arm is reported, so B cannot win through extra answers alone.

**Arms** at equal search work (T = 120 reference s per concept; unused allowance passes on; the check's questions are
not search and are reported apart):

| arm | what it sees |
|---|---|
| A | target examples only |
| B | the parts in the author's order, then the target |
| C | the parts in a seeded shuffle (descriptive) |
| D | the placebo parts, then the target |

## Outcomes and rule (fixed before any run)

- **Transfer, deciding:** the 64 transfer tasks at work 10 s with the arm's kept steps after that concept. Score is
  right − 2 × wrong on hidden cases. Chains and non-chains are reported apart.
- **Acquisition:** the target exact on 32 hidden cases.
- **No harm:** the 724 development tasks with each arm's full set of kept steps, against BASE.

**Teacher answers are not equal across arms** (on the toys, A 40, B 160, D 140): B and D answer the gate for every part,
A only for its target. **B against D is therefore the fair comparison for pieces**, and B against A reads only as "lessons
help at all". Answers per arm are reported.

**Hidden cases (custodian's interface):** 32 per item, a quarter like the visible examples ("as shown") and the rest over
the wide domain. **Exact on ALL hidden cases decides** acquisition, keeping and transfer; the as-shown / wide split is
descriptive. Gate inputs are drawn from the whole domain (`draw_hidden` with a separate seed, excluding visible and
hidden inputs).

**The empty list:** the hidden set always contains the empty list for the 93 items defined on it. The gate may ask it
too (the only input shared by the gate and the hidden set, in every arm), so a rule wrong only on the empty list is
rejected instead of kept and counted as kept wrong. Stated beforehand; all other gate inputs are disjoint from the
hidden ones.

**S05 and S07:** three of their parts (S05.part3, S07.part1, S07.part2) reappear in another form inside their witness.
Every result is reported with and without these two concepts; the rule is judged on all 16.

**PASS** if all of these hold:
1. transfer score B ≥ A + 4 **and** B ≥ D + 4 over the 64 tasks;
2. acquisition B ≥ A + 3 and B ≥ D + 3 of 16;
3. the 724: no set below −2 adoption score, and 0 solve errors;
4. integrity: with each part tried alone at 60 reference s, at least half of all parts are acquired (reported split
   by input type). Otherwise the result is "material out of reach", with no verdict.
5. the gate: at most 10 % of all kept pieces (parts and targets, all arms) are wrong on hidden cases inside the domain.
   Otherwise the result is "gate not good enough", with no claim about pieces.

**Also reported:**
- pieces kept but wrong on hidden cases (rule 5), and pieces rejected although right on hidden cases;
- C;
- the two groups apart, and the results by store;
- teacher answers per arm;
- dev592 failures opened by kept pieces, from the 724 run, at no extra cost.

**Cap check:** the harness logs, per solve, how many of the held library entries were offered. In single shot no cap
binds in code: `select_with_teach` offers all own entries unless relevance is on. If a cap is ever seen binding in the
smoke, the main session is told before the freeze. (LIB-BOUND, lifelong only, drops the relevance ranking:
`rei/libbound.py:139-155` sorts a set by name; confirmed.)

**If it passes:** build "acquire, check, keep" as a REI step for ASK-1 stage 2 (a teacher hands over parts). The next
question is whether she can find parts herself (1b).

**If it fails on transfer:** stop teacher-part lessons. The gap is in using pieces (nodes 2b and 3), not in having them.

## Lifelong (descriptive)

Today's lifelong offer would hold new pieces back:
- LIB-BOUND gives unproven library entries 1 probation slot of 4 per solve, and demotes an entry after 3 offers without
  use (`rei/libbound.py` Config).
- In ONE REI, 154 of 184 stored entries were offered and 21 used [ours].

So the test runs in single shot. One descriptive arm replays B's transfer tasks under the lifelong profile with
LIB-BOUND and counts how often each piece is offered and used.

## Run

**Verda script** with `SMOKE=1`, parallel over (concept, arm), unit gate first. About 15 CPU hours: about 30 minutes on
32 cores, about 2 hours on 8. Under $6.

**Before mbx's material,** the harness runs on toy concepts of my own (not development material).

## Order changed after RULE-CHECK (2026-12-22, before any freeze)

**What happened.** The earlier draft kept a piece only after a five-question attack (broad inputs, the program's own
constants, broken regularities, one-place edits), then a 20-input final check. RULE-CHECK step 2 (`f194b2d`,
`claude/rule-check`) tested that attack on TEACH's 178 wrong programs, and it is dead under its frozen rule:
- five questions exposed 74.5 % (broad) and 76.2 % (attack), against 80 % needed;
- the attack part added 1.7 points, against 10 needed.

**What changed.**
- The attack stage and its generators are removed; they are not used under another name.
- What remains is the plain gate above. No earlier figure is cited for it: the 97.0 % from RULE-CHECK's data came
  mostly (about four in five exposures) from inputs outside the task's domain, which this gate does not count. The gate
  is measured here: pieces kept but wrong on hidden cases (rule 5, at most 10 %) and right pieces rejected.
- In the node 1 ranking, rank 1 (the checking method) is replaced by this gate. Rank 2 (this test) stays, because what
  it needs is a gate that keeps wrong pieces out, and rule 5 measures exactly that.
