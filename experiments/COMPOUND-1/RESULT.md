# COMPOUND-1: result

**Verdict under the frozen rule: learning YES, solving YES.** When later material builds on earlier material, what REI learned earlier helps her learn more of it and answer more tasks. The four statements below belong to that verdict.

1. **Not shown to be more than teaching.** Teaching the earlier part again inside the later lesson works nearly as well: 34 concepts against 39, 5 domains up, 1 down, p 0.109.
2. **The use was arranged.** In 25 of the 26 wins the earlier piece was used only where the lesson asked for it. The full lesson alone also gets 20 of the 26.
3. **The overlap was requested.** In ordinary material by the same vendor, 36 % of later functions called an earlier one (70 of 192). Here it is 75 of 95 by request.
4. **Her answers are not yet reliable.** On the tasks SAME has 40 right and 20 wrong: a score of 40 - 2 x 20 = **0**. Against holding nothing at all (3 right, 9 wrong) the gain is not significant (p 0.105).

Freeze ca26dce, job cp1, 2026-12-23, 8 vCPU (AMD EPYC 9655). 2,448 of 2,448 jobs, 0 errors, 0 step errors, the native backend and all three switches in every job, material hashes as frozen. One run. Development evidence. Files: [`results/cp1/`](results/cp1/); her stored programs are not committed. Why tasks went wrong or unanswered: [`DIAGNOSIS.md`](DIAGNOSIS.md).

## Learning batch B (95 concepts, 25 domains)

| arm | she holds | acquired | kept wrong | work (s) |
|---|---|---|---|---|
| **SAME** | her batch A pieces | **39** | 1 | 2,777 |
| NONE | nothing | 14 | 2 | 3,112 |
| OTHER | another domain's pieces | 12 | 1 | 3,283 |
| HANDED | the A concepts, given exactly | 58 | 1 | 2,387 |
| SAME-FULL | as SAME, A taught again | 39 | 1 | 3,695 |
| NONE-FULL | nothing, A taught again | 34 | 2 | 3,742 |

| comparison | net | domains up / down | p |
|---|---|---|---|
| **SAME against NONE** (rule) | +27 | 15 / 0 | 0.00003 |
| **SAME against OTHER** (rule) | +27 | 16 / 0 | 0.00002 |
| SAME against NONE-FULL (reading 1) | +7 | 5 / 1 | 0.109 |
| SAME-FULL against NONE-FULL | +7 | 5 / 1 | 0.109 |
| HANDED against NONE | +46 | 23 / 0 | < 0.00001 |
| OTHER against NONE | 0 | 1 / 1 | 0.75 |

- **Batch A:** 35 of 64 acquired, 0 kept wrong, in 19 domains (12 needed).
- **Concepts that use no A concept show no gain:** 9 of 20 for SAME, 10 for NONE, 9 for OTHER, 9 for HANDED. As planned, the help is specific, and it does not make her a better learner in general.
- **Work:** SAME needs 26 % less than NONE-FULL for batch B. Batch A's own lessons cost 1,188 s. With them, SAME used 3,965 s, slightly **more** than NONE-FULL's 3,742. The saving pays off only if earlier lessons serve more later ones than here.
- **Her pieces fall short of perfect ones:** 39 against 58 with A given exactly.

## Solving the tasks (250, of which 50 are controls)

| arm | right | wrong | score |
|---|---|---|---|
| **SAME** | **40** | **20** | **0** |
| NONE | 4 | 11 | -18 |
| OTHER | 3 | 12 | -21 |
| JOINED (A kept, B learned without it) | 21 | 19 | -17 |
| PERFECT (SAME, needed pieces offered first) | 48 | 22 | +4 |
| HANDED | 78 | 35 | +8 |
| NOTHING | 3 | 9 | -15 |

| comparison | net | domains up / down | p |
|---|---|---|---|
| **SAME against NONE** (rule) | +18 | 12 / 4 | 0.038 |
| **SAME against OTHER** (rule) | +21 | 12 / 4 | 0.038 |
| SAME against NOTHING | +15 | 11 / 5 | 0.105 |
| SAME against JOINED | +17 | 12 / 3 | 0.018 |
| JOINED against NONE | +1 | 8 / 7 | 0.5 |
| PERFECT against SAME | +4 | 4 / 2 | 0.34 |

- **Solving passes narrowly:** Holm asks for p below 0.05 on the second question, and it is 0.038.
- **Nearly all right answers need every concept.** Tasks with all concepts acquired: 38 right, 11 wrong, 22 unanswered of 71. With some: 0 right of 57. With none: 1 right of 72.
- **Holding only A is not enough** (JOINED). The worth lies in having learned B after A.

## The same rule on other sets of domains

| set | learning | solving |
|---|---|---|
| 20 domains with a comparison concept (version 4 of the brief) | YES, 13 / 0 and 14 / 0 | YES, 10 / 3, p 0.046 |
| 24 domains, without D29 | YES, 15 / 0 and 16 / 0 | YES, 12 / 4, p 0.038 |
| without concepts known from earlier sets | 14 / 0 and 15 / 0 | 13 / 4, p 0.025 |

Neither material decision changed the verdict. Domains with 3 and with 2 A concepts both gain in learning (8 / 0 and 7 / 0 against NONE).

## Limits

- **Same vendor:** author, witnesses and tasks come from one vendor's models. **The material is spent.**
- One round only, A then B. Whether the gain grows over many rounds is open.
- A teacher holding the author's program chose every step.
- Batch A left out what REI already finds alone, and some tasks are hardly writable without pieces. Both favor arms that hold pieces.
- It ran with SEEDED+H. The later default, SEEDED+H+PIECES, was not used here.
- The library fix under test in LIB-RESTORE was on in every arm.
