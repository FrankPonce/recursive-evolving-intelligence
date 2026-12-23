# Carrying piece-first search to REI's default solver: plan (one page, nothing built)

**Why:** COMPONENT-1 gained +12 of 80 in lessons (development; `RESULT.md`). A teacher-free version could raise the
main score. Without a teacher, REI does not know which entries a task needs. This plan uses only what she already has
when a task arrives: the entries she is offered and the task's visible cases. Two numbers from PERFECT-OFFER
(`d77be4c`) support it:
- When she owned and was offered every entry a lifelong solve needed, today's solver was right in only 21 % of those
  solves (46 of 218), against 70 % under the perfect offer.
- The perfect offer misses still more because the open search does not compose offered entries into 3 or 4 operator
  programs in time. That gap is what piece-first search filled in the lessons.

**Which entries (no new picker; the stage takes whichever offer is in force):**
- Lifelong: ONE REI's offer, 8 places in today's order. MIXED order is a second arm only if it is adopted first; it
  reached +155 on spent material, 67 % of the ceiling.
- The 724 with the textbook on: the textbook picker's 6 (PICK6).
- With no entries offered, the stage does nothing and every row must stay identical.

**Where entries are required:** each candidate program must call **one or two** of the offered entries, never zero.
- One shared bottom-up pass serves all the choices. Terms are kept apart by their values on the visible cases and by
  which offered entries they use, and only terms using at most two entries are kept.
- That covers 6 + 15 = 21 choices for PICK6, or 8 + 28 = 36 for ONE REI, in one pass rather than 21 or 36 searches.
- Ranking: smallest first, then the offer's own rank. No new choice rule.
- Shapes, as in COMPONENT-1:
  - typed nodes over the live first-order table;
  - an entry counts as one node;
  - an entry may be the whole body of a higher-order operator;
  - digits 0 to 9 only.

**Budget and counts:**
- The stage gets 1.0 s of a 10 s solve's work, charged like enumerator candidates. Sizes up to 2 operator nodes run in
  full; size 3 runs only while under the cap.
- What COMPONENT-1 measured, with 1 or 2 required pieces:
  - size 3 in full took 0.2 to 2.3 s of work per step;
  - one size-4 search with one piece took 55,873 candidates and 4.7 s.
- With 6 to 8 entries and at most two used per term, the term bank grows by far less than 21 or 36 times, because most
  terms use no entry. How much less is unknown, and K1 measures it first.

**When its program is used (the no-harm rule):**
- The stage runs first and its find is held.
- The default solve runs unchanged with the remaining 9 s.
- The held program is returned only when the default solve returns nothing. It never replaces an answer.

**Estimate (a guess from the records, not a measurement):**
- **724 with PICK6:** +5 to +20, most likely +10. The base is PICK6 at 302 / 13. Perfect picks were worth +45 more on
  dev592, and ORACLE-2 shows that 300 failures open when the right concepts are handed over.
- **Lifelong, 8 streams on ONE REI:** +20 to +60 of 6,400. The gain is at levels 2 and 3, where today offers 22 % of
  the needed entries.
- **724 without offers:** 0, and identical rows.

**Kill conditions, fixed before any run:**
1. **K1, static, before any score, on Verda:** on the 724 with PICK6, the pass finishes size 3 within the cap on fewer
   than half of the tasks. This step reports only counts (candidates, terms, the level reached).
2. **K2, no-harm, the 724:**
   - without offers: any row differs;
   - with PICK6: the stage costs answers, i.e. more than 3 tasks that PICK6 alone answers right lose their answer, or
     wrong answers rise by more than 2.
3. **K3, score:**
   - net ≤ 0 against the same offer without the stage, with net = gained − lost − 2 × extra wrong, and a paired
     one-sided sign test over distinct tasks;
   - judged on the 724 with PICK6, and on the 8 lifelong streams against ONE REI.
   Then a fresh check on unused material before any default.

**Why it should not repeat CURRICULUM-2's loss (dev592 131 to 108):**
- In CURRICULUM-2, 24 of the 28 losses came from procedures widening ordinary search: the open enumerator's table grew
  and it no longer reached what it used to. The other 4 were wrong early answers.
- Here, ordinary search's table and offer stay as today. The stage is a separate pass with a fixed 1 s cap, so the only
  answers at risk are those today's solve gives in its last second. K2 counts exactly those.
- A stage program never replaces an answer the default solve gives, so a wrong early fit cannot displace a right one.
  New wrong answers can appear only on tasks left blank today, and the net rule counts each one twice.
- CURRICULUM-2b's integrity failure (a crash in a new stage) is covered by the "without offers, identical rows" check
  and by type tests before the freeze.

**Limit:** the lessons' gate (20 + 20 cases) checked every kept step; here only the visible cases check a find. The
lesson rate of wrong first fits (8 of 227) will not carry over unchanged. Holding the find back and the 2× penalty are
the protection, and K3 measures the result.

## Changes from the main session's review (2026-12-23)

- **Approved for its first, cheap part only**, under the owner's direction. That part is CARRY-0
  (`experiments/CARRY-0/PLAN.md`).
- **Place:** at the end of the solve, in reserved time, reusing TEXTBOOK-3 LAST's reservation (`last.py` on
  claude/textbook-1 c4f5f29). Not first: a held find is used only when the solve returns nothing, so running first
  would cost every solve its second for nothing.
- **Overlap:** LAST's stage already calls the picked functions in small programs, and PICK6's functions already reach
  COMPOSE-1. The +5 to +20 above must come on top of that, so CARRY-0 measures it before anything is built.
- **Name filter:** sm0 found that COMPONENT-1's `live_first_order` also leaves out d_last, d_tail and d_take. The fix
  sits behind `rei.lessons.KEPT_NAME_FIX` (off by default) and is measured beside the measured version.
