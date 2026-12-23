# RELATIVE-1: amendment 1 to RULE.md, section "What is built", item 1 (2026-12-22). Before any run on judged material

`RULE.md` (frozen at `31ee713`) stays as written; this file corrects one sentence of it, as the repository does for
frozen records. **No number of the rule changes.** Nothing has been run on dev592, dev83, SM55, the lifelong streams or
the 60; neither the builder nor the auditor has seen the 60 or the 8 tasks.

## Why

The builder's note (`REACH.md`, `ad601b6`, made-up tasks only): deduce has 2 of a task's 10 reference seconds, and one
chain state's element-alone and induction candidates take 0.3 to 1 s. So in the frozen order ("after the element-alone
candidates of a chain state have failed") deduce reaches relative candidates on the input and almost never behind a
step: 6 right of 33 made-up one-step tasks, against 28 for a prototype that passes over all one-step states at once. A
relative pass over all one-step states costs under 0.02 s. The frozen order would test the scheduling accident, not the
form. This is a fault in the rule's wording, found before any run; it is disclosed here that the amendment was written
after seeing the builder's made-up numbers.

## What changes

The builder proposed answering from that pass at once. **Not accepted as proposed,** because an answer deduce finds
today at a one-step state could then be replaced by a relative one, which the plan promised not to do. Instead:

1. **On the input (chain depth 0): unchanged.** Relative candidates are tried after the input state's element-alone
   and induction candidates have failed, and a fit is returned at once.
2. **Behind steps: one cheap pass per depth, kept as a fallback.** When deduce has built the frontier of one-step chain
   states, and again for two-step states, it makes one relative pass over that frontier, in frontier order, before the
   ordinary candidates of those states. **The first relative fit is remembered, not returned.** Deduce then continues
   exactly as today.
3. **The fallback is returned only where deduce would otherwise return nothing** (its search is exhausted or its time is
   up). So every answer deduce finds today, at any chain state, is still the answer; the only change to today's
   behavior with the switch on is the work the passes take.
4. Guard, order of aggregates, comparisons and map forms, the depth limit of 2, the rewrites, the switch, the counter
   and the unit tests: as frozen. One unit test is added: on a made-up task where an element-alone answer exists at a
   one-step state and a relative candidate also fits, deduce returns the element-alone answer.
5. `RELATIVE_STATS['units']` includes the passes.

The two-step pass may be cut short by deduce's deadline like any other work; that is not an error.

## What the result must say

That the order was amended before any run, why, and that line 5 was at risk under the frozen wording. The trap half
(line 6) and the 724 (lines 1 and 2) are where a cost of the amendment would show.

## Correction to this amendment (2026-12-22, from the main session's reading; wording only, no behavior changes)

Item 3 above says "every answer deduce finds today, at any chain state, is still the answer". **That is false as
written.** Three routes remain by which the switch can change an answer REI gives today:

1. **On the input, a relative fit is returned at once** (item 1, the frozen behavior, kept). It comes before the one-step
   states are tried, so it can replace an ordinary answer deduce finds today behind a step.
2. **The passes spend work inside deduce's share.** An ordinary answer deduce reaches late today can be cut off.
3. **A fallback fit is an answer from deduce,** so it pre-empts the stages that run after deduce and would have answered.

**What the amendment does guarantee, and no more:** a relative fit found *behind a step* never replaces an ordinary
answer that deduce still reaches within its share. The added unit test claims exactly that.

The main session accepted the amendment with this correction and stated that it is the last change: from here a fault
means NO VERDICT, not a second amendment. `routes.py` (added after the freeze; descriptive, decides nothing) reports the
three routes separately as far as the rows allow.
