# Build log

One line per build in the build phase (`docs/methodology.md`, "Build phase first"). Development evidence: these numbers choose the
changes, so they overstate the gain. Score = right minus 2 x wrong, 10 s work budget, single shot. **Lists:** the 724 development problems.
**General:** 115 public coding problems (development split) and 160 blind problems on text, true/false, tuples and decimals.

| date | commit | what went in | lists: right / wrong | lists: score | general: right / wrong | general: score | time (lists) |
|---|---|---|---|---|---|---|---|
| 2026-12-23 | b6dd962 | start: memory (lifelong), piece-first lessons, library restore | 259 / 10 | 239 | 10 / 40 | -70 | 469 s |
| 2026-12-23 | 20f17064 | trial, not adopted: TYPES-1 alone (text, true/false, tuples, decimals) | not run | | 18 / 52 | -86 | |
| 2026-12-23 | 00533c90 | fault fixed: a constant left in the operator table broke the next solve in the same process | not run yet | | 11 / 46 | -81 | |
| 2026-12-23 | d1ae04f1 | trial, not adopted: the fix and TYPES-1 | not run | | 24 / 60 | -96 | |
| 2026-12-23 | 8ca0963d | trial, not adopted: textbook on by default in single shot, tried **first** (the first 50 of volume 1) | 302 / 13 | 276 | 11 / 48 | -85 | 1,019 s |
| 2026-12-23 | 8ca0963d with REI_TEXTBOOK=last | **build 1:** the same textbook, tried **last** | 295 / 10 | 275 | 11 / 46 | -81 | 570 s |
| 2026-12-23 | 955ec50d | trial, not adopted: all 100 functions of volume 1 instead of the first 50 | 293 / 10 | 273 | 12 / 46 | -80 | |
| 2026-12-23 | 955ec50d | trial, not adopted: volumes 1 to 4, 50 functions of each | 287 / 10 | 267 | 11 / 46 | -81 | |
| 2026-12-23 | 955ec50d | trial, not adopted: volumes 1 to 4, every function | 287 / 10 | 267 | 12 / 46 | -80 | |
| 2026-12-23 | 6b31d224 | trial: volume 1, new types off | 297 / 10 | 277 | 12 / 47 | -82 | |
| 2026-12-23 | 6b31d224 | trial: volume 1, new types on | 297 / 10 | 277 | 26 / 62 | -98 | |
| 2026-12-23 | 6b31d224 | trial: volume 1, probe picker | 291 / 10 | 271 | 13 / 47 | -81 | |
| 2026-12-23 | 6b31d224 | trial: volumes 1 to 4, probe picker | 289 / 11 | 267 | 21 / 48 | -75 | |
| 2026-12-23 | 6b31d224 | trial: volumes 1 to 4, probe picker, new types | 289 / 11 | 267 | 45 / 64 | -83 | |
| 2026-12-23 | 6b31d224 | trial: the same with 2 of 6 places for a second piece | 293 / 10 | 273 | 45 / 64 | -83 | |
| 2026-12-23 | 2f769a90 | trial, not adopted: combiner of offered pieces (REI_COMBINE; four sizes, same score) | 293 / 10 | 273 | 11 / 46 | -81 | |
| 2026-12-23 | 18964448 | trial, not alone (+3): the combiner repaired, only its narrow step under the textbook; goes into a later group | 298 / 10 | 278 | 11 / 46 | -81 | |
| 2026-12-23 | 34d15fc | trial: volumes 1 to 4, probe picker, new types, 2 places for a second piece, newer build | 293 / 10 | 273 | 45 / 63 | -81 | |
| 2026-12-23 | 34d15fc | the same with constants from the cases (REI_TEXTBOOK_CONSTS), not adopted | 293 / 10 | 273 | 44 / 63 | -82 | |
| 2026-12-23 | 34d15fc | the same with a preference for common functions (REI_TEXTBOOK_COMMON), not adopted | 292 / 10 | 272 | 45 / 63 | -81 | |
| 2026-12-23 | 34d15fc | the same with both, not adopted | 292 / 10 | 272 | 44 / 63 | -82 | |
| 2026-12-23 | cfc92cb1 | **build 2, adopted:** the same group, and the probe adds up to 2 functions instead of replacing the usual 6 | 300 / 10 | 280 | 44 / 63 | -82 | |
| 2026-12-23 | 7224d342 | build 2 as the default, no switches set | 300 / 10 | 280 | 44 / 63 | -82 | |
| 2026-12-23 | 296ed042 | trial: build 2 with the hold-back check (`REI_EVIDENCE=1`, up to 5 cases); meets the rule, waits for the version for any number of cases | 298 / 5 | 288 | 38 / 21 | -4 | |

**Starting line on general (job gs1, aef9cb1, 2026-12-23):** public 9 right, 36 wrong, 70 unanswered of 115 (39 of a kind REI cannot take); blind 1 right, 4 wrong, 155
unanswered of 160 (105 cannot take). 19 problems ended in an IndexError and count as unanswered; the cause is being looked at.

**TYPES-1 alone (job gs2):** problems REI cannot take fall from 144 to 18, 8 newly right and none lost, but 12 newly wrong, so the score falls by 16 and the rule is not met.
All 8 gains are on the blind problems (tuples 3, decimals 5); the public ones gain 9 wrong answers and no right one. 48 problems now end in the IndexError. It stays on the
build branch behind its switch and is checked again as a group with the books and the check on weak evidence.

**After the fix (job gs3):** no problem ends in an error any more (19 before, 48 with TYPES-1). The new starting line is 11 right and 46 wrong: the freed problems gave 1 right
and 6 wrong answers. TYPES-1 on top gives 13 newly right, none lost, 14 newly wrong. All 13 are on the blind problems; text is still 0 of 30 and the public problems gain
only wrong answers (10). So the next need on this board is holding back on weak evidence.

**Build 1 (jobs bd1 and bd2):** tried first, the textbook gains 37 points on lists but loses 4 on general (1 newly right, 1 lost, 2 newly wrong), and the rule allows 2, so
it is not adopted. Tried last, it gains 36 on lists (36 newly right, none lost, none newly wrong) and changes no general score, in about half the time, so it is the default.
The general difference of 4 points may be luck; the rule was applied as written. `first` was on in main between 8ca0963d and the commit that adds this line.

**More books, today's picker (jobs bv1 to bv3):** four volumes solve 3 list problems that volume 1 does not and lose 11 that it does. On all 11 the picker ran out of its own work
limit, having looked at about 11 to 26 functions of each volume, and gave places among the 6 to rarely useful functions. So the limit is choosing, not knowing. The build tested here has
neither the probe shortlist (claude/textbook-kind, 5c2f330) nor the new data types.

**Books, probe picker and types together (jobs be1 to be6, all tried last):** right answers on general rise from 11 to 45 of 275 and none is lost, but wrong ones rise from 46 to 64, so the
score falls by 2 and the new-ability rule (that board's score must not fall) is missed by 2 points. On the 160 blind problems it goes from 1 right / 5 wrong to 33 / 10; on the 115 public ones only
from 10 / 41 to 12 / 54. On lists it is 2 points below the default. Not adopted yet; next with the check that holds back on weak evidence. One unit test of the old picker order fails in this build.

**Combiner, first version (jobs cn1 to cn4 and cbn1):** 4 list problems newly right, 6 lost, general unchanged. On broken problems with every piece held that REI fails even at 4x, the size chosen on
one half solves 10 (1 wrong) of 99 bare chains of the other half and 0 of 124 with small connecting steps. On the 33 COMPOUND-1 failures with every piece held it gets 0 right with her own choice of
pieces and 11 with the right pieces handed over (8 without the combiner).

**Build 2 (jobs bg1, bg2):** against the default (295 / 10; 11 / 46) lists gain 5 points (7 newly right, 2 lost) and general loses 1 (33 newly right, none lost, 17 newly wrong), so the rule's clear gain
is met, exactly at its limit of 5 and after about 20 trials that day, so the list gain may be partly luck. With 1 added function instead of 2 the counts are the same.
On the 115 public problems it has 11 right and 54 wrong; the gain on general is on the blind problems (1 to 33 right).

**Choosing and combining (job cbn2):** on problems whose pieces REI holds and which it fails even at 4x: bare chains (205) 15 solved with 24 pieces offered, 96 with the right ones among 6, 136 with only the right ones;
with small connecting steps (252) 3, 15 and 36 (combiner on; without it 14 and 2 with the right ones among 6). So choosing and combining both limit it.

**Lost jobs:** at 12:05 the watchdog deleted four working machines after one empty process listing (PICK-L's training, a scoreboard run, the evidence check, the lesson exam). It now needs five readings of zero in a row.

**Combiner on build 2 (job bh1, 782365bd, `REI_COMBINE=S6`):** against build 2 (300 / 10; 44 / 63) lists are 298 / 10 (6 newly right, 8 lost) and general 44 / 64 (1 newly right, 1 lost, 1 newly wrong): 2 points less on each. Not adopted; it stays off.

**Build 2 as the default (job bd3):** with no switches set, the general scoreboard gives the same result on every problem as the measured build, and lists the same 300 / 10. Full checks (job bk1): with the old settings all 724
list results are the same as in the main version before it, the determinism gate passed, and one unit test failed because it still expected the old choice of functions; it now sets that choice itself.

**Hold-back check (jobs ev1 to ev4):** she answers only when a small model finds the evidence good enough. Fitted on made-up problems only, on build 2: general 44 / 63 to 38 / 21 (the 115 public problems
11 / 54 to 5 / 12; the 160 blind ones unchanged at 33 / 9), lists 300 / 10 to 298 / 5. That is 78 points more on general and 8 on lists. An earlier version was fitted partly on scoreboard problems, so
its result does not count. The chance she states is not yet honest on general: on 64 answers she says 0.40 on average and is right on 0.19. It lowers the number of right answers, so on a benchmark that counts only
right answers it is switched off, and that is said. ev4 (any number of cases) stopped in its smoke test; no result.

**Choosing pieces with a small network (jobs ch2, ch3, cbn5):** on made-up problems from textbook functions, choosing among 24, its places hold every needed piece on 0.85 of problems
(today's picker 0.29, chance 0.14), and on 0.36 when chains run to 4 pieces (0.18, 0.03). On the real bench of 457 problems its best 6 solve 9 of 205 bare chains and 3 (1 wrong) of 252 with connecting steps, against 15 and 3 with all 24 offered. Not adopted.

**Building step by step with a small network (jobs st1, cbn6):** on 600 made-up problems from textbook functions it solves 109 (11 wrong), against 5 (3 wrong) with random choices. On the real bench it solves
0 of 457, the same as random choices. There the needed pieces are her own programs, and it ranks them hardly better than chance (0.295 of them in its top 6 of 24, chance 0.25). A fault is not ruled out and is being
looked for. Not adopted.

**Combiner, searching from both ends (job cbn4):** worse than the plain one with only the right pieces offered (bare chains 136 to 105 right, with connecting steps 36 to 35). Stays off.
