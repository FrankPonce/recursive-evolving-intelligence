# FILTER-1, step 1: replay. Rules frozen before any measured result

**Question.** A candidate of the last level a search reaches is used only if it equals the target. How much enumeration work would be
saved by looking up the arguments that give the target instead of running every combination, and is anything lost?
What exists already: `EXISTING.md`. The solver is not changed; one iteration.

**Material.** The 724 development tasks (dev592, dev83, SM55), work 10 s, single-shot profile, Python reference backend.

**Replay** (`replay.py`). Each task is solved normally while its enumerators are recorded. For every search, the lookup then runs over the
same operators its last level had started, plus all operators of every earlier level (a solver does not know which level is the last).

- *Enumeration work*: everything charged for candidates in any enumerator, decompose's body streams included, uncharged pools excluded.
- *Replaceable*: work of the last level, only if nothing read that level afterwards. COMPOSE-1's searches, bidir's forward part
  (its backward pass reads it), decompose's forward search with fewer than 400 smaller subprograms, and any search not known to be
  safe count as **not** replaceable.
- *Saved*: replaceable work minus all lookup costs. Negative cases count.
- *Price of the lookup* (work rates): value index 7.5 us per entry and example; one test = 2 us + node visits of that evaluation + an
  execution's 54 us divided by the number of examples; 0.75 us per member moved or result remembered; each survivor pays the full
  price of a candidate. This is a model, not a measurement, so G1 is judged at **three times** this price.
- *True ingredients*: every candidate the enumerator really ran in the last level whose behavior is the wanted one. The wanted
  behavior is the task's target and up to two behaviors that level really found, each looked up as if it were the target.
- *Reach*: for a task without a valid answer, may the work of its last level have bought one? (A) the whole level by lookup, every
  operator, cheapest first; (B) then the first half of that level's enumeration and a lookup one level deeper over it. A and B
  together may spend only what the level cost. The smallest program of the first operator that hits is judged on the hidden cases.

**GO** needs all three:

| | test | bound |
|---|---|---|
| G1 | saved share of enumeration work, lookup at three times its price | at least 30 % |
| G2 | true ingredients lost | 0, with at least 1000 checked |
| G3 | tasks without a valid answer reached with a hidden-valid program | at least 5 |

G1 and G2 are the brief's (G1 made stricter by the price). **G3 is added**: a saving alone solves nothing, and the build's own rule is
+5 hidden-valid; if the replay cannot find 5, the build cannot pass. Otherwise NO GO: stop and report.
A run with a failed task, a missing row or a failed unit gate is invalid.

**Reported, not judged:** per operator the share ruled out before a normal evaluation, tests per combination and cost; per stage the
cost per search; the saved share of all charged work; wrong fits the lookup would add in tasks that now have no answer; levels that a
search repeats from the beginning. The lookup is exact; no inexact filter is used, so there is none to report.

**Seen before the freeze.** Local smoke runs on development tasks (SM-0 dev and the SM-1 development streams, 4 and then 48 tasks), to debug and
time the replay. They are listed in `SMOKE.md`. The bounds were set before the 48-task result was read and not changed after it.

**If GO, the build** (own plan, frozen before its results) follows the brief: off by default, Python and native identical, new operators
join by themselves, index and queries charged, rule on 724 tasks at work 10 s (hidden-valid at least +5, no set down more than 2, wrong
fits at most +2, lifelong not lower).
