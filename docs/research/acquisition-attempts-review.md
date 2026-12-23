# Where concept acquisition breaks: a review of our own attempts

2026-12-22, from main `68c6715`. Reading only: no solve was run. Numbers come from the RESULT files. Those marked † are new counts from existing
result rows (outcome flags only; no concept, task or program was read). All evidence is development evidence except AB-1 and AB-2 (sealed, same-vendor authors).

## Conclusions

1. **Acquisition breaks first at finding the concept, even when a task presents it alone.** This is measured. On the older F families, 355 of 398
   missing concept instances had an earlier single-concept task that REI failed; 41 had been solved but not kept; 2 were never shown.
   Today, 12 of dev592's 24 concepts are never solved alone.
2. **"Too large for one search" is only partly supported.** Of 29 F concepts that no search found at the time (2026-12-20), at least 9 have verified programs
   of only 6 to 11 nodes. They are mostly window, filter and index bodies, so the obstacle there is the form of the program, not its size.
3. **ORACLE-2 shows that the right pieces are enough, not that missing concepts are the main bottleneck.** Read it as: "on dev592, handing
   over the author's pieces opens 242 of 311 failed composite tasks†". It cannot separate a missing concept from a search that is too shallow.
4. **Finding is not the only loss.** ORACLE-2 opened 32 composite tasks† whose concepts REI can all solve alone; ONE REI, which learns
   from her own solves, gained 7 (whether these are among the 32 is not checked). Where lessons gave her an exact procedure, she still missed at least 11 of 18 direct problems.
5. **Nobody has followed one set of concepts through all five steps on today's solver.** The counts below come from different
   materials and code versions and must not be multiplied together.

## 1. Losses at each step

| step | counts | status |
|---|---|---|
| **Finding** | F: 2 of 36 never-held concepts found at 4x work; S0-S3: 9 of 19 (CPS-FULL). Today: 34 of 96 single-concept tasks at 10 s; 4 of 12 hard concepts at up to 60x work (ASK1-PRETEST) | measured; F not repeated on today's solver |
| **Choosing between rivals** | wrong programs among those fitting every visible case: 17 of 332 (CURRICULUM-1, C0), 178 of 736 (TEACH). Lessons kept but wrong: at least 3 of 12 (CURRICULUM-2), 3 of 11 (2b) | measured as an outcome. Whether the right rival was also built is unknown |
| **Storing** | solved but nothing matching kept: F 41 of 398 missing instances, S0-S3 37 of 113. LANG-1: 4 of 37 concepts found alone in 10 s were not in the library | measured on code before STORE-1 and LIB-BOUND; not since |
| **Retrieving** | every concept held, yet not reached: F 3 of 99 recoverable tasks, S0-S3 1 of 36. ONE REI: 154 of 184 entries offered, 21 used | small while little is held. ONE REI did not log which useful entries its cap cut |
| **Using** | ORACLE-1 L3 chains with every concept in her own library: 36 of 46 solved, the same as with the oracle†; with any missing, 3 of 121 against 103†. Non-chains: 3 of 31 even with the oracle | measured with exact, opaque operators; hardly measured with procedures she wrote herself |

- **More work buys fewer true concepts.** In TEACH, the valid share of new fits fell from 426 of 533 at 10 s to 125 of 179 at 60 s and 7 of 24 at 180 s†.
- **Choosing will matter more once there is something to choose.** ORACLE-1's 121 incomplete chains: 103 solved with only the task's concepts,
  60 with the whole family's concepts plus her library†.
- **For CURRICULUM-2b the split is known.** Of 29 missed problems on taught titles: 11 needed a call pattern the stage does not try, 8 a change
  inside the procedure, 6 had a wrongly learned procedure, 3 hit faults or the cap, 1 was pre-empted by a wrong answer.

## 2. What was tried

"Measured" means an arm, a replay or a direct count isolates the cause. "Supposed" means it is our reading.

| attempt (code) | result | cause | status |
|---|---|---|---|
| M4A (Ex Nihilo, before REI) | self-made practice against external practice: -0.9 to -1.6 of 40, no arm better. Sub-goals solved: 0 of 52, 0 of 51, 10 of 30 | sub-goals were as hard as the task | solve counts measured, reason supposed |
| AB-1 (`1f4abd0`) | recursive - one-step +7 of 158; needed +8 and 3 of 4 families, got 2 | too few first rungs solved | supposed then; supported by AB-2 |
| AB-2 (`7c64fb2`) | +31 of 160, 4 of 4 families; L2+L3 solves 7 with the old search, 34 with the new | search and learning multiply | measured |
| LIFE-1 (`4041fa6`), LIFE-2 (`8cb6c88`) | lifelong - fresh: -21; with named entries -52, with a top-24 filter -8 | too many entries offered | cutting them helps: measured. That *relevance* helps: not shown (no random arm) |
| ORACLE-1 (`9170426`) | L3 39 to 142 of 198 with own concepts | concepts absent from the library | measured, with section 3's limits |
| LANG-1 (`f6a01e7`) | 39 of 60 acquired; missed: 4 not kept, 6 need 120 s, 9 not found, 2 outside the language | as listed | counts measured, classes partly by hand |
| STUDY-1 (`8634028`) | L3 21 against 24; concepts 15 of 18 in both arms | kept task solutions, not concepts | harm of keeping measured, reason supposed |
| ADMIT-1 (`185a7a9`) | -7 against fresh (keep-everything -16); relevant 17, random 18 on transfer | the selector is no better than random | measured in the frozen-pool part |
| LANG-2b (`3e57158`, `17ad059`) | alone: F 1 to 5 of 36, S0-S3 7 to 11 of 19. In streams: 30 exams below DECOMPOSE | body induction finds new forms; the work pays better elsewhere | measured |
| STORE-1 (`c38d700`) | 4 more programs kept, +4 exams, 23 reuses | operators that could not be stored | measured (rows identical up to that point) |
| CURRICULUM-1 (`57cc78a`) | learning 107 of 477, none 8; easy to hard is best | experience carries over | effect measured; concepts acquired not measured |
| DREAM-1, TEACH (`dda542e`, `27fac31`) | 442 dreamed programs, no result of their own; TEACH store +6 of 724 single-shot, +4 lifelong | taught entries are called in all 7 gains | measured, small |
| DREAM-2 (`2d68fbc`, `c4d1eb7`) | 416 and 409 against 405; both fail the rule | iteration 1: new entries displace old solutions; iteration 2: timing noise on one task | read from rows, not isolated |
| VOCAB-P6, P7 (`4168682`, `794fbdb`) | totals up, wrong fits up | P6: library entries fit too early. P7: old memories, not the library | measured from rows |
| LIB-BOUND (`2e7d90d`) | exams 409 against 379, wrong fits 65 against 86 | fewer operators offered | effect measured; which part of the bound helps is not |
| ONE REI (`0645233`) | L2+L3 9 to 16 of 320, needed +20; L3 0 | few learnable concepts; offers displace late solves | 3 displaced and 1 wrong entry measured; the rest supposed |
| CURRICULUM-2 (`6d3349c`) | 18 against 15 of 80; dev592 -23 | procedures widened ordinary search | measured by replay. The 11 missed direct problems: unknown |
| CURRICULUM-2b (`457af02`) | harm gone, benefit +4 of 48 (needed +5), one crash | see section 1 | measured (a correct program for each cause) |
| ASK1-PRETEST (`e71b203`) | 0 / 3 / 3 / 4 of 12 at 10 / 60 / 180 / 600 s | "deeper than search reached" | supposed; the record rates it low confidence |
| ASK-RETRY (`56cd624`) | 15 of 410 opened at 6x work | see section 3 | measured |
| ASK-SPEC (`0b67bfe`) | own match 25 of 300; specs on 84 to 85 % of all failures | specs describe nearly everything | measured |

## 3. Conclusions that are weaker than we say

**"Missing concepts are the main bottleneck" (ORACLE-2).** The placebo result (1 of 409) shows that the content matters, not the extra
operators. The claim still goes too far, for four reasons:
- **58 of the 300 opened tasks are single-concept tasks†.** There the supplied operator is the whole answer. The informative part is 242 of 311 L2 and L3 failures.
- **It cannot tell a missing concept from shallow search.** A supplied concept also shrinks the program to a few calls. For these tasks the two are one failure seen from two sides.
- **The tasks were built from those concepts,** by one kind of author: 4 families, 24 concepts. The 37 failed controls have none, and
  D opens 0 of them†. No oracle was run on dev83, the set used against Qwen.
- **It is an upper bound for perfect operators,** and it does not include the losses in conclusion 4.

A claim the records do support: *on dev592's composed tasks, REI fails mainly because she lacks a short way to express the pieces, and she usually cannot find those pieces even when shown alone.*

**"Six times the work opens only 3.7 %" (ASK-RETRY).** This pools two different things. It opened **10 of 62 single-concept tasks (16 %)** and 3
of 311 L2 and L3 tasks (1 %). More work is weak for composing but not negligible for acquiring, which is the step in question.

**"Nothing above 22 nodes was acquired" (ASK1-PRETEST).** True, but only 5 of the 12 concepts are above 22, and witness size is a poor measure of
difficulty. H09 (witness 22) was found with 15 nodes, H12 (witness 10) also with 15, and 1 of the 4 at 21 to 22 was found.
STEPPING-STONES relies on this line (`a81a94b`, draft).

**"The loop compounds" (AB-2, CURRICULUM-1).** This holds for families whose levels are built from one another, and it was measured on older or
lifelong solvers (lifelong solves 129 of dev592, single shot 184). On today's single-shot solver the same idea gave +7 of 320 and nothing at L3.

**"Selection is not the problem" (ORACLE-1, C - A = -2).** Only 55 of 198 L3 tasks had every concept to select, so there was little to measure.

## 4. What existing files could settle without a new solve

| open point | files | who |
|---|---|---|
| Does 6x work acquire *hard* concepts or only easy ones? Join the 10 opened single-concept tasks to H12 / E12 | `rei-build/arq` rows and ORACLE-2's concept keys | custodian |
| **Where ONE REI lost the learnable tasks:** for each learnable-only L2+L3 task, was each concept solved, stored, offered, used? This fills steps 3 to 5 on today's solver | `rei-build/or1` rows and consolidation logs, matched as in ORACLE-1 | custodian |
| Was the right rival built when a wrong one was chosen (12 wrong fits; H02, H10)? Only for candidates the traces kept | ASK1-PRETEST rows and traces | custodian |
| How many wrong fits would a check on held-back cases have caught? | TEACH's 178 wrong fits, committed with programs | anyone; executes programs, no search |
| How many concepts did CURRICULUM-1 acquire (recorded as "not measured")? Only if its stream file kept the library bodies; not checked | `rei-build/cur1` `streams.jsonl` | custodian |
| Why 11 direct problems with exact procedures were missed | CURRICULUM-2 rows, with 2b's `causes.py` method; this uses up unread problems | custodian |

**Update, 2026-12-22:** the ONE REI row is half settled from saved rows (96 single-concept tasks: 34 found, 33 right, 25 stored, 24 offered, 4 used), and
`five-step-measurement-plan.md` covers the rest.

**Existing files cannot settle** whether today's solver finds the F concepts, whether form or size is the obstacle, or how dev83 splits. Each needs a run.

**For STEPPING-STONES, before its freeze:** vary form and size separately (small window or index concepts beside large plain ones), log all
five steps per concept, and add an arm that is *given* the exact parts. Without that arm, a failure cannot say whether she missed the parts or could not use them.

---

# Node 2: keep a concept and find it again

Added 2026-12-22 for the backward map. Reading and counting only: nothing was built and no solve was run. Source labels: **code read**, **paper text**
(read through a page summary, not line by line), **abstract or excerpt**, **our measurement**, **guess**. Counts marked ‡ are new, from the LIB-BOUND
confirmation rows (`rei-build/lbc`, S0-S3, 8 streams, the same 6,400 solves per arm; BASE = no bound, LB = bounded).

## Answer

**Node 2 is not on the critical path today, and no outside method is worth building yet.**

- The current selector has a real flaw, but fixing it could win back at most about 3 answers on the material we have ‡.
- The libraries are small (4 to 14 entries per context ‡). The outside methods address libraries of hundreds to thousands.
- What is missing is a measurement, not a method: REI does not record which entries she cut. That matters once node 1 supplies more correct concepts.

## 1. What it needs

| part | does REI have it? | evidence |
|---|---|---|
| Keep a correct solution as an entry | mostly | STORE-1: 4 more kept, 23 reuses, +4 exams, one operator family. In F, 41 of 398 missing instances were solved but not kept |
| Drop entries that behave the same | for memories, at selection time | `rei/libbound.py`, `select_procedures` |
| Know what an entry is worth | weak | counts uses and misses only. A miss is charged for every unused offer, even on a task nobody solved |
| Rank entries for this task | for memories yes; for library entries **the ranking is discarded** | section 2 |
| Offer the rest at a higher price instead of hiding them | partly | the reserve phase offers everything again with 40 % of the work; no price per entry |
| Record what was cut, and how often it was needed | **no** | ONE REI and LIB-BOUND log no cut names |

## 2. Why our earlier attempts fell short

**The library ranking is lost (code read; confirmed with a stub).** `select_abstractions` (`rei/libbound.py:139-155`) asks `rei.select` for the 12 most
relevant entries. `rei.select` returns a *set* (`rei/solver.py:472`), which is then sorted by *name*, and the first 4 proven entries are kept. Names are
content hashes, so among proven entries the choice is arbitrary. With 5 to 12 entries, relevance has no effect at all.

**How often this could matter ‡.** In BASE, 3,849 of 6,001 searched solves (64 %) had more than 4 library entries, and only 290 had more than 12. So in most
solves where the cap can bind, relevance decides nothing. (Entries = names offered minus the 4 activated memories. LB's own counts differ.)

**What it cost ‡.**

| BASE answers that were valid | number | also valid under LB |
|---|---|---|
| all | 1,240 | 1,171 |
| used a library entry, with more than 4 available | 48 | **45** |
| used a memory | 268 | 236 |
| used neither (searched) | 585 | 550 |

So at most 3 answers were lost through this cut. LB still gained overall (1,324 valid against 1,240). The two arms learn different things over time, so the pairs
show an upper bound for this material, not a cause. They also cannot show a use that BASE itself missed.

**Reuse runs mainly through memories, not library entries ‡:** 413 solves against 34 under LB. Memories keep their ranking. The 32 lost memory answers are the
larger loss, but the cause is not measured: LB raises the memory cap from 4 to 8, so a tighter cut is not the obvious explanation.

**Other attempts.** ADMIT-1: choosing by relevance did no better than random (17 against 18 transfer). LIFE-2: +44 from cutting to 24 entries, but with no random arm,
so the gain may come from the cut alone. ACQUIRE-1: pure access failures were 3 of 99 in F and 1 of 36 in S0-S3. All three agree with the answer above.

**One contrary sign.** On failed F tasks, held concepts were present 98 times, searchable 52, selected 29 and used 3. Selection does lose some there, but 26 of the
29 selected were still not used. That is node 3, not node 2.

## 3. Outside methods

| method | what it does | evidence | what it assumes that REI lacks | read |
|---|---|---|---|---|
| **MaSh and MePo** (Isabelle) | k-nearest-neighbor and naive Bayes choose useful facts from earlier proofs, blended half and half with a symbol-overlap filter (`sledgehammer_mash.ML` @3bdd56a, `:354-470`, `:533-536`) | the blend 66.1 % against 48.5 % for MePo alone; on another benchmark MaSh lost to MePo with two of the provers | thousands of facts and many past proofs; goals with symbols to match. REI has examples, so features must come from behavior | code read; paper through a summary |
| **DreamCoder recognition** | a network gives every library entry a price per task (`recognition.py:134-157`, `:1165-1317` @cb0e63f) | list tasks: 92 % full, 78 % without abstraction, 42 % without recognition | training on many solved and self-made tasks; an enumerator that uses prices | code read |
| **Forgetgol** | drops a predicate if its unfolded definition repeats another | robots: all tasks solved at every size, about 2x faster at 20,000 tasks. Lego: 100 % against about 80 % for keeping everything | thousands of entries, many of them duplicates; two domains only | code read; paper text |
| **ReGAL** | prunes helpers whose programs tend to fail; failure blame is split among the helpers used | without pruning: LOGO 55.0 to 52.0, Date 77.0 to 65.5, TextCraft 34.1 to 25.3 | a language model that writes the programs and reads names and descriptions | code read; paper text |
| **Minton's utility** (1990) | worth = how often it helps x savings, minus the cost of trying it | most learned rules had negative worth in one report | a measured cost per entry, which REI's work meter could supply | abstract and excerpts |
| **Skill-library size** (Li 2026) | measures choice accuracy as a library grows | above 90 % up to 20 skills, about 20 % at 200; look-alike skills hurt at a fixed size | a language model does the choosing; synthetic skills | paper text |

Notes from the code:

- **Forgetgol** (`metalong.py` @1754d57). Unfolding (`:116-124`) reuses the loop variable `v` left over from the check above it, so it appears to expand only the
  last body predicate, less than the paper describes. The table at `:97` keeps one clause per predicate, so predicates with several clauses could be merged wrongly.
  Its other rule, expected search cost (`:64-76`), "rarely forgets anything" according to the paper and did no better than keeping everything.
- **ReGAL** (`codebank.py:325-352`, `function.py:129-148` @fc15453). The code differs from the paper: it divides the score by the number of uses, and it drops helpers with
  fewer than 4 uses after 40 rounds. `get_relevant` (`:222-232`) also returns a set, so rank is lost there too, but all 20 are shown, so it does no harm.
- Neither repository shows a license. The ideas may be described; the code must not be copied.

I found no outside work that measures how often an enumerative synthesizer retrieves the right entry from a growing library. That is a search result, not proof that none exists.

**Ranking of methods, if node 2 becomes binding:** (1) keep the relevance order REI already computes; (2) k-nearest-neighbor over earlier solved tasks, as in MaSh, using behavior
features; (3) a price per entry instead of a hard cut, as in DreamCoder. Forgetting comes last: LIB-BOUND already drops duplicate memories, and libraries of 4 to 14 entries have little to forget.

## 4. The cheapest test that could kill the best method

**On present material it is already nearly dead.** Method 1 can regain at most 3 of 48 answers there. I do not recommend a run for it.

**If main wants the ranking question closed, a replay needs no solve.** The BASE session checkpoints are saved (`rei-build/lbc/.../ckpt/*.pkl`).

- For each of the 48 answers, load the checkpoint before that session, rank the entries, and check whether the used entry is in the first 4.
- Compare three orders: today's (by name), relevance, and random. Random should hold about half (24.7 of 50 when the 2 invalid answers are included ‡).
- **Fixed beforehand: relevance must hold at least 36 of 48, and at least 6 more than today's order. Otherwise drop ranking for library entries.**
- Cost: no Verda. It needs a small script and visible inputs only. Not checked: that the saved state equals the state at each solve inside a session.
- Bias: it sees only entries that search managed to use, so a pass shows good ranking, not more solved tasks.

**When to reopen node 2.** In the next run that acquires concepts, log per solve the names available, offered and cut. Reopen if, among failed tasks whose needed concepts are all
in the library, at least 10 % had a needed concept cut. Until then the work belongs to node 1, then node 3.

**A separate small correction.** Keeping the order in `select_abstractions` is a small engine-side change, but it alters a default. It needs a written rule and an equivalence check, and
the counts above say not to expect a gain. Not fixed here.

## 5. Place in the critical path

Finding a concept (node 1) comes first: 355 of 398 missing F instances were never found at all. Using it (node 3) comes second: 26 of 29 selected concepts went unused.
Node 2 becomes binding only when contexts hold many more correct entries than the cap. The Li 2026 numbers suggest trouble past about 20 to 30 look-alike entries, but that is a **guess** for REI.

## Sources

[Forgetgol paper](https://arxiv.org/abs/1911.06643) and [code](https://github.com/andrewcropper/aaai20-forgetgol) ·
[ReGAL paper](https://arxiv.org/abs/2401.16467) and [code](https://github.com/esteng/regal_program_learning) ·
[Skill-library size, Li 2026](https://arxiv.org/abs/2601.04748) ·
MaSh and MePo: `docs/research/small-guide/notes-B-compression-sat-atp.md`, section 3.2 · DreamCoder: `docs/research/how-others-scale-search.md`, section 2.3 ·
Not read: Knorf (`sebdumancic/knorf_aaai21`) and the full Minton paper.
