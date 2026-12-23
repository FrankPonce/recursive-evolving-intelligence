# POOL-SIGN: element pools sampled on negative values too: preregistration (frozen 2026-12-22, before mechanism and results)

## The defect

Every higher-order call the enumerators build (`h_map`, `h_filter` and the rest) takes its body from a pool made once per
process. The pool keeps one body per behavior on a fixed sample, and the samples hold no negative number:

| pool | sample | where | used by |
|---|---|---|---|
| number elements | 0 to 99 | `engine/exnihilo/search.py` `make_pools_count`; `rei/native_enum.py` `make_pools_count_native` | bidir, REI-best (macfac, conceptgraph, decompose), argument-preserving composition |
| row elements | 40 rows of 0 to 9 | `engine/exnihilo/typed.py` `sample_rows` | REI-best's row operators, LANG-STR |

So `abs(x)` duplicates x and is dropped, and any two bodies that differ only on negatives collapse into one.

**Not affected:** deduce lists its bodies explicitly (`abs` included). LANG-2b induction, COVER, COMPOSE's body synthesis
and the enumerators' own tables compare behavior on the task's own values. macfac and conceptgraph also describe stored
memories on lists of 0 to 19; that affects ranking, not which bodies exist, and is not changed here.

**Known before.** `engine/exnihilo/elempool.py` (engine record 69.7) names this defect and holds a replacement, off by
default. That replacement changes three things at once: the sample, missing calls with the input last, and the rule that
drops `[op, q, q]`. COMP-1 measured it at 4 against 1 on top of decomposition (p = 0.38). Here only the sample changes.

## The change (one variable)

Extra `POOLSIGN`, off by default. The number sample becomes -50 to 99; the row sample gains 20 rows of -9 to 9. Both
contain the old samples, so no pair of bodies told apart today is merged. Candidate order, the 1,500-candidate cap, the
3-operator limit and all other rules stay. Pool builds stay uncharged, as now. The cap can cost something: keeping more
distinct bodies makes later levels larger, so some bodies found near the cap today may no longer be reached.

## Screen

Single-shot default (A, `NEW+ALL+M2r+W2`) against A + POOLSIGN (B), equal work of 10 reference s, native3, learning off,
on dev592, dev83 (77 tasks), SM55 and the 30 string dev tasks.

## Frozen rule: one iteration

POOLSIGN joins the single-shot default iff all hold:
1. hidden-valid(B) is not lower than A on any of the four sets;
2. hidden-valid(B) is higher than A in total;
3. wrong fits(B) are not higher than A in total;
4. the unit gate passes, with no errors in any arm and no compiled disagreements (compiled checks run on the three
   integer sets; the harness does not compile string tasks).

Otherwise it stays off. No tuning and no second run.

## Headroom, stated before the run

These sets can barely show a benefit. Of their 754 tasks, 4 have a negative number in the visible inputs (all in dev83) and
17 have one in the visible outputs. Failing rule 2 would therefore mean "no gain on these sets", not "no value on signed
data".

**Descriptive only, outside the rule:** 12 sign-heavy tasks (`tasks/signed.jsonl`), both arms. The mechanism's author wrote
them, so they show whether the missing bodies are reached at all, not how often such tasks occur.
