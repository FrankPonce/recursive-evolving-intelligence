# CURRICULUM-2: one repair, proposed (2026-12-22)

Nothing here is built. It answers `RESULT.md`: carrying procedures that a task does not need cost 28 of 131 dev592 solves.

## The repair

**(a) A procedure is offered only when it is relevant, and carrying the rest has a hard cap.**

1. **Order.** deduce and bidir run first, with today's vocabulary. The procedure stage comes next, then REI-best's plan. The 4 wrong answers
   all came before a correct program that deduce or bidir finds.
2. **Relevance test.** Run each procedure whose types fit once on the visible cases (small digits for missing whole-number arguments).
   Keep at most 2, and only if the target follows from the procedure's result by at most one simple list operation on every visible case, or
   shares clearly more with that result than with the task's input. A composition of two procedures needs the second kind of evidence,
   so that part must be measured, not assumed.
3. **Ordinary search is not widened.** A relevant procedure may enter one bounded search of its own; no procedure enters the
   ordinary stages. That removes the cause behind 24 of the 28 losses.
4. **Hard cap in charged work.** The test and everything after it cost at most 0.5 reference s when nothing is relevant, and at most
   1.0 s when something is. A meter enforces it, not a share of the solve.

What a cap can displace, from existing rows (solves whose cost leaves less than the cap):

| work taken from every solve | single-shot, of 182 | lifelong, of 131 |
|---|---|---|
| 0.5 s | 0 | 1 |
| 1.0 s | 1 | 2 |
| 2.0 s | 7 | 6 |
| 2.5 s (today's most) | 12 | 12 |

These count displacement only, at the end of the allowance. The single-shot profile may react inside its stages too.

**(b) The single-shot profile is the base**, named explicitly (`Rei(mode='single-shot')`) and written into every row. That profile solves a
task more than once to compare candidates, so the procedure stage must run once per task, not once per inner solve. Learned procedures
have not been run under this profile.

## The risk

At least 8 of TAUGHT's 13 solves that call a procedure on the 80 problems came by ordinary search, not by the composition stage (5). Some of
the lessons' benefit may therefore sit in the widening this removes. Item 3's bounded search is meant to keep it; dev592 has too few tasks
that need a procedure to show whether it does.

## The check (dev592 only, frozen before it runs)

Four arms, single-shot, work 10 reference s, using the procedures already learned (nothing is relearned):

| arm | passes if |
|---|---|
| BASE | equals the scoreboard of record, 182 right and 2 wrong |
| BASE with the stage installed and nothing learned | equals BASE on 592 of 592 |
| the 16 lessons' procedures (12 acquired) | at most 3 of BASE's solves lost, and a score against BASE of at least -2 |
| the 16 placebo lessons' procedures (11 acquired) | the same |

"Lost" counts tasks BASE solves and the arm does not; gains do not offset them. The score is the owner's for new plans
(`docs/methodology.md`, 2026-12-22): extra right answers minus twice the extra wrong ones, with no set below -2. The lifelong run just
recorded would score -27 on dev592 (23 fewer right, 2 more wrong). A later test on fresh problems should state its minimum in the same score. Also reported: carrying cost per task (largest and median),
how often the relevance test fires in each arm, wall time.

If any line fails, stop. No test set is commissioned.

**Before a fresh test set.** The check shows only that the harm is gone. The 80 problems gained 7 over BASE, so a harmless version of today's
lessons still points to a miss of the +10 line, and the stronger single-shot base may leave less to gain. I would first want evidence of more
benefit on invented problems: the four lessons not acquired, and direct problems with a twist.

## Cost

| | |
|---|---|
| building and unit tests | about 30 to 45 min of my time, most of it test runs |
| Verda smoke | about 10 min |
| Verda check | about 10 to 25 min on 8 cores, including the gate |

Basis: the scoreboard's dev592 run took 1,031 worker seconds. The native arms should cost about that each. The two arms with procedures
are the uncertain part: today's take ten times the lifelong base's wall time, and most of that should go when ordinary search stays native.
The upper figure allows them four times the base. If they stay at ten times, the check takes about 50 min.
