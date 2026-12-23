# ONE REI: today's single-shot search inside the lifelong learning loop (frozen plan, one iteration)

**Status:** FROZEN 2026-12-22 by the commit that adds this line, on main ee8d0e9 (audit fixes merged: exam-mode task
independence, run stamps, pool start-up). Plan, runner (`run.py`), summary, unit tests and `verda_one_rei.sh` are frozen
together; nothing has been run except the smoke run of the unfrozen draft e425213 (identity true on 40 tasks; it says nothing
about the rule).

**The OFF arm is today's default:** `Rei(mode='single-shot')` with D_COVER4, MH2V, NC2 and META1V2. Its scoreboard of
record at main ee8d0e9 is dev592 182 / 2, and 243 / 9 over dev592, dev83 and SM55. The summary reports OFF's count on all
592 dev592 tasks next to 182 / 2, and the identity gate compares OFF's rows with a bench_mode run of the same default in the
same job.

Audit O3 (`docs/audit/2026-12-22-full-audit.md`); brief `rei-build/briefs/one-rei.md`.

## Question

Can one REI search as well as today's single-shot default and still learn?

Today the best search (the single-shot profile) never runs inside the learning loop. The only route with a shown large
effect is AB-2's loop: on fresh families its recursive library took levels 2–3 from 3 to 34 of 160. On dev592 L2 and
L3, today's default solves 9 of 320 (audit).

## Design (`rei/onerei.py`, existing pieces connected)

- **Solver:** today's single-shot profile, unchanged (`Rei(mode='single-shot')`: DECOMPOSE_R, SM2 induction, CONST-1,
  COMPOSE-1b, W2, LANG-STR, COVER-4, MH2V, NC2, META1V2, TEACH). Every solve runs in its own `Rei.exam()` in both
  arms, so witness statistics, LIB-BOUND state and META1V2's bank never carry across tasks. Only the knowledge below
  does.
- **Stream:** one REI per dev592 family (S0–S3). Levels in order 0 → 1 → 2 → 3, then controls; within a level, session
  A, then B, in file order.
- **Storage (learning ON):**
  - after each solve whose program fits the visible cases, the program is added to her solutions, first through
    STORE-1's exact translation (`rei/translate.py`) where one exists;
  - after each level, `Rei.consolidate(12)`: AB-2's recursive library rule (subtrees of her solutions ranked by
    recurrence × (size − 1); new entries may call earlier ones);
  - **after levels 0 and 1, every verified whole solution** that types as list → list also becomes a named entry.
    ORACLE-2's gain came from having the concept itself as one callable, and recurrence × size need not keep a whole
    solution;
  - no hidden case, witness or answer reaches storage;
  - semantic memories are not written, so the offer below governs everything she acquires.
- **The offer: one phase, the whole allowance.** The protection is in which entries a solve sees, not in a split:
  - **eligible:** the entry runs without error on at least one visible input;
  - **ranked by evidence on this task first:** how many of four hold on the visible inputs (runs on every input,
    output kind equals the task's, output not constant across inputs, output differs from the input), then prior use,
    then size;
  - **grouped by behaviour on this task:** eligible entries with identical outputs on every visible input (failures
    included) are one group, and only the group's best (prior use, then smallest, then name) is offered, so copies of
    one function cannot fill the cap. Offers and demotions count only the entry offered;
  - **capped at 8 groups;**
  - **demoted** after 3 offers without a use, and offered again only when too few others are eligible (LIB-BOUND's
    rule). Offers and uses are kept in the runner's learner, outside `Rei.exam()` (which restores LIB-BOUND's own
    counts), and updated only from what she can know: offered, used, visible fit. A unit test checks that three unused
    offers in three separate exams demote an entry;
  - offering goes through `Rei.archived`; the base vocabulary and TEACH's entries are untouched;
  - **with no eligible entry the solve is exactly the learning-off solve.**
- **Why, and from what evidence.** Points "one phase" and "cap 8, evidence first" were chosen from dev592 aggregates
  (PHASE-ACCOUNTING and ORACLE-2 rows), **so a pass is development evidence.**
  - PHASE-ACCOUNTING: holding a first phase to 60 % lost 98 solves and gained 1, and an eligibility gate exempted only
    34 of 6,400 solves.
  - ORACLE-2 on L2+L3: 9 of 320 unaided against 223 with family concepts, 85 of which used more than 60 % of the
    budget (an upper bound, since units include second looks).
  - Useful entries barely diluted L0 (96 with and without) or the controls (44 vs 43). So interference comes from junk
    entries, which the ranking and cap address.
  - About 6 concepts per family, and L3 needs several at once: hence 8, not 4.
  - LANG-2b Stage B and CONST-1 Stage B lost when acquired items entered every solve unfiltered.
- **Work:** each solve is charged as bench_mode charges it (`units`). The eligibility and evidence check runs learned
  entries on the visible inputs and is charged too, recorded apart (`units_outside_solves`).

## Arms and run (`verda_one_rei.sh`, SMOKE=1 first)

- **OFF:** the runner with learning off.
- **ON:** the runner with learning on.
- **Reference:** bench_mode's default single-shot arm (`NEW+ALL+M2r+W2`) on exactly the runner's tasks (`tasks.jsonl`),
  for the identity gate.

Work 10 reference s, native3, 4 families × 2 arms in parallel.

## Frozen rule

1. **Identity gate:** learning OFF reproduces bench_mode's rows exactly on every task (found, fit, hidden-valid,
   program, units). Without exam-mode independence (audit D6) task order would decide this, hence the rebase on
   `claude/audit-fixes` before freezing.
2. On dev592 L2+L3 (320 tasks): ON − OFF ≥ **+20** hidden-valid.
3. On the same 320 tasks: ON's wrong fits − OFF's ≤ **+5**.

**PASS** only if 1–3 all hold. A sealed confirmation (four G families) is then a separate decision. **FAIL:** the
traces say why the knowledge did not compound.

**Reported beside the rule, not deciding:**
- L0, L1 and controls, ON against OFF: this is where interference would show;
- entries stored per level and kind (subtree or whole);
- entries offered against used;
- eligible entries, distinct behaviour groups, and how often the cap cut groups off (if the result misses and the cap
  cuts often, that is the first thing to look at);
- per family; every gain and loss with what was offered and used;
- solves that used a stored entry, and the level it was born at;
- work, including the eligibility checks.

## Expected cost

About 0.5 machine hours on Turin 16V:
- 4 families × 148 tasks × 2 arms at up to 10 s of work each, about 1 s of wall time per task on that machine;
- plus the 592-task reference.

## Expected result (stated before the run)

AB-2 compounded where the first rungs were reachable. Today's default solves dev592 L0 and L1 well, so ON should find
entries to keep. I expect a gain, but whether it reaches +20 is open: the offer's cap could hide a needed entry, and dev592's families may need concepts that its lower levels never show (ORACLE-2: 24 concepts, 12 never solved
alone).
