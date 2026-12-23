# Backward map: the status of every node, checked against our records

2026-12-22. It checks the draft `backward-map.md` (kept outside the repository). Paths are under `experiments/` unless given. All of it is development evidence except AB-2.

HAVE: measured to work. WEAK: exists, measured shortfall. MISSING: REI has no such mechanism. UNKNOWN: never measured. "Tried" marks a
missing part we already attempted. † means counted from result rows, not printed in the RESULT file.

| node | draft | corrected | numbers | file |
|---|---|---|---|---|
| **1a** search reaches the concept | WEAK | **WEAK** | split the 15 of 410: single-concept tasks 10 of 62, L2 and L3 3 of 311, controls 2 of 37. Hard concepts 4 of 12, at 600 s with 8 cases | ASK-RETRY, ASK1-PRETEST |
| **1b** split a concept into parts | MISSING | **MISSING, tried** | self-made sub-goals solved: 10 of 133, all in one of three seeds (older engine). As a search stage, decompose gave the final answer on 5 of dev592's 184 solves | imported/exnihilo/RESULTS.md (M4A, under `docs/`), TRACE-LOOP |
| **1c** choose among rivals | WEAK | **WEAK** | 3 of 11 procedures wrong; 178 of 736 TEACH fits wrong; the scoreboard has 9 wrong beside 246 right | CURRICULUM-2b, TEACH, PEER-METER |
| 1c-i notice rivals | - | **WEAK** | 1.10 different behaviours per dev592 solve, 1.62 on dev83. Where a right rival existed, MH2V picked it: 4 of 4 | CANDIDATES-P1/RESULT2 |
| 1c-ii, 1c-iii separate them, get an answer | - | **UNKNOWN** | RULE-CHECK has no result yet; STUDY-1's disagreement check never fired (0 contested of 36) | STUDY-1 |
| **1d** learn from failed tasks | MISSING | **MISSING, tried twice** | recurring fragments of failed searches: 0 gains in 184 tasks (random ones 2). Restudying failures: 9 of 36 solved, concepts unchanged at 15 of 18, L3 -3 | FAIL-0, STUDY-1 |
| **2a** store without crowding | WEAK to HAVE | **WEAK** | exams 379 to 409, but it failed its frozen rule and is on by owner decision. No run compares today's lifelong REI with a fresh start; the last did: -8 | LIB-1/RESULT-CONFIRM, LIFE-2 |
| 2a, stored at all | - | **HAVE for one operator family** | 4 more programs kept, 23 later reuses, +4 exams | STORE-1 |
| **2b** retrieve what fits | harm repaired | **harm: likely HAVE; benefit: WEAK; recall: UNKNOWN** | 0 solves lost of 243, though the check failed on one crash. +4 of 48 mixes retrieval with use. Our earlier selector was no better than random (17 and 18). Nobody counted how often a needed entry was offered | CURRICULUM-2b, ADMIT-1 |
| **3a** steps around a procedure | WEAK | **WEAK** | 11 of 29 misses. One part works: changing one argument, 6 of 10 against 1 of 10 | CURRICULUM-2b, ARGCOMP-1 |
| **3b** change a procedure's body | WEAK or MISSING | **MISSING** | 8 of 29 misses; twisted problems solved: 0 of 11 | CURRICULUM-2b |
| **3c** learner with the strongest search | WEAK | **WEAK** | 129/7 against 184/2, each task alone. Already joined once: ONE REI, L2+L3 9 to 16 of 320, needed +20 | TRACE-LOOP, ONE-REI |
| **4a** predict her own success | MISSING | **MISSING; nearest attempt failed** | a predictor of "will more budget help" flagged 0 of 647 dev592 and SM55 tasks after training on generated ones | EFFORT-1 |
| **4b** estimate follows her knowledge | UNKNOWN | **UNKNOWN** | SELF-1 not run | SELF-1 plan (`claude/self-1`) |
| **4c** say what is missing | MISSING | **MISSING, tried** | gap descriptions matched the concept on 25 of 300; stop reasons kappa 0.00. The "8 signals" number is from a design note, not a RESULT file | ASK-SPEC, FAILURE-PROFILER, `docs/research/when-to-ask.md` |
| **4d** search on, study, ask or stop | MISSING | **MISSING; one narrow choice HAVE** | a learned policy decides when to look for alternatives: 244/9 against 243/9 at 0.9 % less work. No study, ask or stop choice exists | META-1/RESULT-DEFAULT |
| **4e** check that learning worked | MISSING | **WEAK: checks exist and mislead** | the fresh-input check passed 2 wrong procedures on 300 of 300. The progress signal moved in 3 of 21 topics once the first mechanical step is left out | CURRICULUM-2b, CURIOSITY |
| **5** unfamiliar problems | UNKNOWN | **WEAK for solving; learned transfer never shown** | dev83 25 of 77; F1-F4 32 of 248 (older solver); 31 against Qwen's 21 of 72, p = 0.099. What she learned adds little elsewhere: TEACH +0 and lessons +1 on dev83; a library learned on other families 16 against 21 without it | PEER-METER, AB-2, EXT-3/QWEN_PAIRED, TEACH, CURRICULUM-2b, ADMIT-1 |

## Corrections that change the map

1. **1b, 1d and 4c are not untouched ground.** Each has a failed attempt that a new method must differ from.
2. **1c-i comes before 1c-ii.** REI usually builds only one behaviour, so there is often no rival to separate. When a right one existed, she chose it.
3. **2a is not yet solved.** The losses behind it are LIFE-1 (-21) and LIFE-2 (-52 with named entries), not Stage B, which compared body
   induction with DECOMPOSE. The question "does lifelong REI beat a fresh REI?" is open on today's code.
4. **4e depends on more than 1c.** It also needs test inputs that reach beyond the lesson's own values.
5. **A link is missing: 2b needs 1a.** Retrieval can only matter once correct entries exist. When every concept was in her library, her
   ordinary solve did as well as the oracle on L3 chains: 36 and 36 of 46†.
