# Shared protocol for guide experiments, v4 (2026-12-22)

v4 sets the bars of Amendment 3 (see "Bars" and the last section). v3 added the corrections near the end and fixed the charge
unit. No arm had a result at either change.

v2 matches Amendment 1 of `D:/Repos/rei-build/briefs/smart-search.md`. No result existed when it was written.

For the SMALL-GUIDE bake-off and GUIDE-2, so that their numbers compare. The split is code, not prose: import
[`experiments/SMALL-GUIDE/split.py`](../../../experiments/SMALL-GUIDE/split.py) (tested, fixed values).

## Data

1. **World** = 5 generated inputs. World id = its index; `split.part` uses it.
2. Run `search.Enumerator` unchanged on the world, up to 1 million candidates. Record every executed candidate through
   the no-op hook `_observe`: (operator, argument behaviors, result behavior, level). **Keep duplicates:** they are
   alternative derivations.
3. **Target** = a behavior first reached at depth 3 or more. Take 20 per world and part, stratified by depth.
4. **Realism set** = REI's own solutions to TEACH's generated tasks
   (`experiments/TEACH/results/2026-12-21/solve`, rows with `hidden_valid`). Test only.
5. Never: dev592, dev83, SM55, concept, custodian or sealed material.

## Split

- `part(program, world, entries)` gives `train`, `val`, `test`, `new_ops` or None (discard). Parts share neither a family
  nor a world.
- **Family** = a target's root operator plus the root operators of its arguments. Constants are folded.
- **Held out:** `d_every2`, `d_product`, `d_scan`, `zip` (chosen by hash from 26 eligible operators), and 16 taught
  entries (`held_out_entries`). No training or validation target uses them.
- All choices on `val`. Open `test`, `new_ops` and the realism set once.

## The decision being ranked

- **State:** the target, and the pool as it was before the step's level.
- **Candidates:** every type-correct (operator, argument values) of that level. Above 200,000, sample uniformly, keep all
  right ones, and scale the ranks.
- **Right:** *any* recorded step whose result lies on *some* derivation of the target, not only the first one found.
- Ties go to today's order.

## Measures

| | measure | role |
|---|---|---|
| **M3** | **work until the target is built**, relative to today's order: replay the record in the guide's order, count candidates, add the guide's own time (features included) as candidates; geometric mean | **the bar** |
| M1 | right step in the top 10, top 100 | descriptive |
| M2 | microseconds per scored choice, one core, features included | descriptive |
| M4 | M1 and M3 on `new_ops`, no retraining | descriptive, reported beside the bar |
| M5 | M1 and M3 on the realism set | descriptive, reported beside the bar |
| M6 | memory, training time, results after 10 / 100 / 1,000 / 10,000 training tasks, loss on earlier families when trained family by family | learned arms, descriptive |

- **Time to candidates:** 1 candidate = the measured mean time of one native candidate on the same core, reported once.
  Guide time is measured on compiled code too (v3, last section).
- **Never built within the record:** the task counts as the full record size for that arm; the share is reported.
- Intervals: bootstrap over worlds.

## Bars (Amendments 1 and 3 of `smart-search.md`, before any result)

- **Ranker GO:** M3 at least **5 times** less than today's order on unseen families (`test`), guide time charged, **and**
  better on M3 than both G2 and operator frequency.
- **Filter GO:** filter cost included, **either** at least one more level completed on at least 25 % of replayed failed
  searches at the same charged work, **or** at least 5 times less charged work to complete the same levels (geometric mean).
  **No true ingredient lost**, either way. Work saved in percent is descriptive.
- **g** = growth in candidates into the last completed level. Measured and reported before any arm; it is not a bar.
- **What a factor buys on real tasks:** ASK-RETRY's share of real failures that open at 6 times and 60 times the work.
  Quote it next to every M3 result.
- The final solver test is unchanged: +5 of 724, no set down more than 2, wrong fits at most +2, lifelong not lower.

## Who runs what

| track | owner | from here |
|---|---|---|
| rankers = GUIDE-2's offline step | neuro-a | `split.py`, this protocol, `arms.py` |
| filters = FILTER-1's replay, **runs first** | native | `cards.py` |

## Ranker arms: five candidates at most

| candidate | variants, fixed now | code |
|---|---|---|
| 1. GUIDE-2 tables trained beforehand | with and without restarts | neuro-a |
| 2. GUIDE-2 learning during the task | with and without restarts | neuro-a |
| 3. **Soft cards** | from cards only; plus in-task counts (`observe`) | `arms.SoftCards` |
| 4. **Nameless boosted trees** | one round; two rounds; both with `descriptor(card)` bits instead of names | `arms.Trees` |
| 5. **Mushroom** | random expansion; learned expansion | `arms.Mushroom` |

- **Mushroom rules** (from `mushroom-body.md` 2.8, `f7c5a5f`):
  - the readout is ridge regression, updated exactly after each solved task, not the fly's own rule;
  - controls: the same readout with **no expansion** (`none`), and a **dense** expansion of equal cost (`dense`);
  - equal total cost needs no padding, because M3 charges guide time: the cheaper readout gets the difference as search;
  - the better variant on `val` speaks for the arm. A gain is credited to the sparse layer only if that variant beats
    *both* controls on `test`.
- Lexicase, bandit and novelty history are dropped, to keep the limit of five.
- **References**, not candidates: today's order; random; operator frequency; **G2** (`engine/exnihilo/guidance.py`, REI's
  own earlier context table, blind to the task); NC2; logistic regression; an MLP of 2 x 64 on the same features and data.
- Hyperparameters are the defaults in `arms.py`, except `SoftCards.observe(weight)` in {5, 20, 80} and `Trees(n)` in
  {50, 100, 200}, chosen on `val`.

## Filter arms

1. Length only. 2. Exact: today's inverses, length index and partial lookup. 3. Exact plus the element-body index.
4. Operator cards. 5. Cards plus the joint rule on the second argument.

**Operator card, exact definition:** `cards.py` (`mine`, `pool_masks`, `survivors`, `partner`). In words:
- 2,000 successful runs on seeded typed inputs; 41 fixed relations between one argument and the result.
- A fact is kept if it was defined at least 200 times, never violated, and false for at least 5 % of unrelated pairs.
- Joint facts fix the length or number of the second argument, given the first and the result.
- Undefined (nested lists, text, other kinds) never excludes. No facts means no filter.
- **Cards are observed, not proven.** They may defer a candidate, never delete it. Report them apart from the exact arms:
  "no true ingredient lost" must hold on the replay for the arm that claims the GO.

**Element-body index:** for each (x, y), a bitset of the pool's bodies F with F(x) = y. For an elementwise operator, AND
the bitsets over all positions of all examples: what is left is exactly the set of bodies that map the list to the
target. It is exact, so it loses nothing. Values outside the
tabulated 0..99 (negative or large elements) must be evaluated on demand, not treated as "no body". Filters work the same way with F(x) true for kept and false for dropped
elements, when the kept elements can be aligned in only one way; otherwise fall back to today's scan.

## Why M3 and G2 are not optional

- **Recall does not predict solves.** In ENIGMA the graph network had the higher test accuracy and proved fewer problems
  (23,262 against 24,347). NEURO-A and GUIDE-1 are REI's own cases of a decent predictor with little or no gain.
- **G2 went from 70 to 108 of 160 on its own distribution and did not transfer** (`docs/STATE-OF-REI.md:34, 67`). A new
  context table has to beat G2 on families it has not seen, or it is G2 again.
- **A constant factor below g buys no full level** (PULSAR's 4.8x completed none, `docs/imported/exnihilo/RESULTS.md`), but it
  can still open tasks inside a level (v4, last section).

## M3 and the overlap count in code (added 2026-12-22, before any result)

Every ranker arm uses `experiments/SMALL-GUIDE/replay.py`, so that all arms are charged alike.

- `record(xs, max_level, cap)` runs the enumerator unchanged and keeps every executed candidate, duplicates included.
- `right(rec, target)` marks every construction on a derivation of the target. None of them may be used as a negative.
- `work(rec, target, ...)` replays best-first until any construction of the target is taken. A candidate is charged guide
  time when it becomes **available**, not when it is taken. `fixed_us` is per target and includes in-task fitting time.
- `us_per_candidate` is the measured time of one **native** candidate. A slower reference would make guides look cheaper.
- `lam` (guide strength) and every other setting are chosen on `val`, then fixed for `test`.
- A target that the guide does not reach inside the record costs the whole record. That is a lower bound on its true cost, so
  the share of unreached targets is printed next to the factor.
- `growth(rec)` gives g; levels cut short by `cap` are left out of it.
- `overlap(train, test)` is an integrity count printed with **every** result: the share of test targets whose program, whose
  program up to constants, and whose family appeared in training. All three must be 0 on `val` and `test`; otherwise the
  result does not count.

## Corrections from the review of GUIDE-2b's draft (2026-12-22, before any result)

Measured on one self-made world (5 integer lists), so these are orders of magnitude, not results:

| vocabulary | candidates at levels 1, 2, 3, 4 | growth |
|---|---|---|
| base | 32; 774; 12,758; 212,771 (complete) | 24; 16; 17 |
| base + 64 taught entries | 96; 6,868; at least 293,036 (cut by the 300,000 cap) | 72; at least 43 |

- **Right is narrow.** A closure over *all* producers marks a median of 125,631 of 300,000 candidates as right, because values
  are rebuilt in circles; `right()` marks 5. Use `replay.decision(rec, target, level, drop_ops)` for labels: right = new at that
  level and on a derivation; other candidates that rebuild a needed value are left out; held-out operators are dropped.
- **Targets come from completed levels only.** A cut level holds only the operators that happen to run first.
- **g** is the growth into the last completed level of the record, where most targets are, not level 2 over level 1.
- **Shared features** (error in `arms.py`): argument bits alone are the same for every operator applied to the same arguments
  (293,036 candidates, 12,452 distinct argument tuples). All arms on X now use `arms.features`, which adds the card bits and
  "required and held" / "required and violated".
- `SoftCards.observe` takes shares of the examples, not counts.

## Charge unit (v3, before any result)

The unit stays one **native** candidate. The guide's own cost must then also be that of compiled code, since that is what
would ship. Python guide time over native candidate time measures the language; Python over Python assumes, without a
measurement, that both speed up equally.

- **Gate:** `us_per_value` and `us_per_choice` come from a small native kernel that computes the arm's features and scores. It
  must give exactly the Python features, and scores equal to 1e-6 relative, on recorded values and candidates. Time it on the
  run's machine, at the run's sizes and under the same load as the native candidate; median of 3.
- **No kernel, no discount:** an arm or a part without a tested kernel is charged its measured Python/numpy time in the same
  native unit. This includes in-task fitting. No estimated speedups and no operation counts in the gate.
- The constants are measured and committed **before** any choice on `val`, because they influence it.
- Every replay stores picks, scored candidates, built values and fixed time, so other charges need no new replay.
- **Descriptive, beside the gate:** picks only (no charge, an upper limit); all guide time in Python over a native candidate;
  all guide time in Python over a Python candidate. They never decide a GO.
- An arm that misses the bar even on picks alone fails because of its ranking. One that passes on picks and fails the gate
  fails because of its cost. Say which.

## Why the ranker bar is 5, not max(5, g) (v4, Amendment 3, before any result)

- One self-made world gave g of about 17 (base vocabulary) and at least 43 (with the taught entries), so max(5, g) would have
  been in the tens and could reject a guide worth having.
- "A factor below g buys nothing" does not hold on today's REI: in ASK-RETRY, 6 times the work opened 15 of 410 failed tasks,
  more than the +5 the final test asks for.
- **Known when this was changed:** those candidate counts and ASK-RETRY. No arm had been run. The change makes a GO easier, so
  every result quotes g and says whether the factor also exceeds it.
- **Limits of the reason:** ASK-RETRY measured 6 times, not 5, on real tasks with an unchanged order. A geometric mean of 5 on
  generated targets is not 5 times more work on every real task. The final solver test still decides, unchanged.
