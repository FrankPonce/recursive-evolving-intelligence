# COMPOUND-1: brief for the custodian (mbx)

**Version 5, 2026-12-23. Proposed by the custodian and accepted by the main session after the counts of batch B's witnesses, before any REI run on batch B.** Only the rule for batch B changed, and how many domains are used. The wording is the builder's. The builder (sm0) must never see the material: no function, name,
description, example, witness or task. Send only hashes and the counts listed at the end.

**Why it changed.** All changes rest on structural counts and on the count of the first screen. A screen decides only which concepts are eligible. **No result of the experiment exists.**

| version | asked for | found |
|---|---|---|
| 1 | 24 domains, 2 natural uses of A, no function equal to an earlier one anywhere | at most 9 of 32 domains |
| 2 (`1d81fef`) | 4 batch A concepts, at least 3 lists; equality only between domains; requested overlap in chapter 2 | 8 of 32 domains can fill batch A; first screen: 30 of 98 concepts already acquired |
| 3 (`def79be`) | 3 batch A concepts, at least 2 lists; new first chapters of 14 exercises | 32 of 48 domains before the second screen, about 19 projected after it |
| 4 (`44cb86a`) | 3 batch A concepts, otherwise 2 | 35 domains can fill batch A, only 20 of them batch B |
| 5 (`723d00e`) | batch B: 3 concepts that all use A are enough where no other concept has a witness | 25 domains, 5 of them by the new rule |
| 5, wording corrected 2026-12-23 | the same, where no other concept qualifies, for lack of a witness or because it equals a chosen concept | the same 25; in one of the 5 an equality removed the only other concept with a witness |

## What is needed

**All complete domains, never fewer than 24.** Each has 3 or 2 basic concepts (batch A), 4 later concepts (batch B), or 3 by the rule of version 5, and 10 tasks.

| step | what | who |
|---|---|---|
| 1 | first chapters for 48 domains (12 of the first round, 36 new ones with 14 exercises), witnesses, structural rules | done |
| 2 | which usable concepts REI already acquires without a lesson (`compound.py screen`), on Verda | through the main session |
| 3 | choose batch A for all domains afresh; stop and report the number of domains | you |
| 4 | new second chapters, only for the surviving domains | a new blind author |
| 5 | witnesses and choice for batch B; tasks; final check | you |

**No domain is rewritten after a screen.** If fewer than 24 domains are left, new domains with 14 exercises are authored, never a further attempt at an old one. One topic and one author call per chapter; topics are not pooled. The old second chapters
are not used.

## Batch A: 3 per domain, otherwise 2

A concept can be chosen if
- its witness is exact and the lesson asks for **at most 4 steps** (`compound.py count`, "A asked, full");
- REI does not already acquire it in the screen. **This is the only check that runs REI, and it is for batch A only;**
- it equals no batch A concept already chosen for another domain, on 1,000 fixed inputs.

Go through the domains by number and through each chapter in the author's order.
1. Take the first **3** that qualify, **at least 2 of them returning a list**.
2. If the domain cannot fill that, take the first **2**, **at least 1 returning a list**.
3. If it cannot fill that either, it is dropped: it chooses nothing and blocks nothing.

**Equality with earlier sets or the textbook does not exclude a concept.** Mark it in `concepts.json` with `"earlier": true` and count it. The runner also gives the result without the marked concepts and what builds on them.

**Witnesses stay as they are.** The search was not the same in both rounds: up to 28 nodes in the first, only up to 4 asked steps in the second. That was before any screen result and touches only which concepts are eligible, the same for every arm.
No witness is searched for or shortened after a screen.

`screen.json` names concepts, so it goes to you and not to the builder.

## Second chapters

One fresh author call per domain. The author sees only that domain's **chosen** functions (3 or 2), with their descriptions and examples, so that nothing can build on a function that was dropped. Use this wording, changed only where it is unclear:

> Here is the first chapter of a small exercise book about functions on lists of whole numbers. Write the second chapter: 8 further exercises for a student who has finished the first. At least 5 of them should build on
> functions of the first chapter; spread these over different functions. The others should fit the topic without using the first chapter. Give each a plain description, a short Python function that calls the first chapter's functions
> where it builds on them, and 3 examples. A function takes one list and returns a list or a number. Avoid functions that every textbook has (sorting, reversing, summing).

Do not tell the author that a learner or an experiment exists, or why the exercises should build on the first chapter.

## Batch B: 4 per domain, otherwise 3

| domain has | that use a batch A concept | that use none |
|---|---|---|
| 3 batch A concepts | 3 | 1 |
| 2 batch A concepts | 3, or 2 if the chapter has only 2 that qualify | 1 or 2 |

**Version 5, only if no concept of the chapter that uses no batch A concept qualifies, for lack of a witness or because it equals a chosen concept:** the first 3 that use a batch A concept are enough, for domains with 3 or with 2 batch A concepts. Such a domain has no comparison concept. A domain that can
fill the table is filled by the table and never changed to this rule.

Take the first ones in the author's order that also meet these rules; drop the domain if it cannot supply them:
- the witness is exact and has at most 28 nodes after expansion, as in LESSONS-2;
- it equals no concept of either batch already chosen, in any domain. Matches with earlier sets or the textbook are marked and counted, as above;
- **do not check whether REI can learn it.**

## Witnesses

In REI's operators, as for LESSONS-2, one per concept, written before any run of that concept. Where a batch B concept uses a batch A concept, write the call instead of repeating the steps:

`["use", "<id of the A concept>", <argument program>]`

- The argument may be any program on B's own input, including `["input"]`.
- Mark a use only if the author's own function computes that value. **Do not restructure a concept to create a use.** If you see that a step equals an A concept that the author did not call, mark it and count it separately.
- Batch A witnesses contain no `use`. A `use` may not stand inside a loop body, because lessons ask for an A concept on whole lists.

## Tasks, 10 per domain

| kind | number | what |
|---|---|---|
| `AB` | 6 | at least one batch A and one batch B concept |
| `A` | 2 | batch A concepts only |
| `control` | 2 | none of the domain's concepts, similar length and look |

- Fresh compositions of 1 to 3 concept calls with at most one ordinary step more. Never the same function as a concept.
- `concepts` lists the ids called directly. 8 visible and 32 hidden cases, drawn like the concepts' cases.
- Write them before the main run. The screen of batch A is the only run allowed earlier.

## Files (staged outside git)

| file | content |
|---|---|
| `concepts.json` | `{"concepts": [{"id", "domain", "batch": "A" or "B", "earlier": true if marked}]}` |
| `concepts.py` | `draw(id, rng)` and `draw_hidden(id, rng, n, exclude)`, as in LESSONS-2 |
| `witnesses.json` | `{"witnesses": {id: program}}`, with `use` |
| `tasks.json` | `{"tasks": [{"id", "domain", "kind", "concepts", "cases", "hidden"}]}` |

Ids and domain names must be opaque, for example `D07`, `D07-A2`, `D07-T5`: they appear in the committed rows.

Check with `python3 -I experiments/COMPOUND-1/compound.py count --material DIR`. It solves nothing. It fails a concept whose witness is not exact.

## Send to the builder: only this

After step 3:
- the printed counts of the screen;
- domains with 3 and with 2 batch A concepts, and domains dropped;
- how many concepts each rule removed (exactness, steps, already acquired, equal to another domain's);
- the hashes of the files that exist so far.

At the end:
- SHA-256 of the four files, and the output of `count`;
- first and second chapters authored, and domains dropped by each rule;
- how many 2-concept domains have 3 and how many have 2 batch B concepts that use A;
- how many domains have no comparison concept, split by 3 and 2 batch A concepts, and the domains dropped because no 3 concepts using A qualified;
- of the new second chapters: how many functions use a batch A concept, and in how many of those the author did not write a call;
- how many chosen concepts of each batch are marked `earlier`;
- pairs of equal functions found and removed.
