# After CURRICULUM-2b: the next step (one page, 2026-12-22; nothing here is built)

**The question.** Can lessons get a second, wider pass only after ordinary search has failed, on the work that is left, so that direct use stays
cheap and nothing solved today can be lost?

**Short answer.** Yes, but only with extra work, and today it would gain about nothing. Between a second pass and a relevance rule for compositions I pick
the second pass. I would not build it before learned rules are checked harder.

## Where the work would come from (BASE, 724 tasks, from the run's rows)

467 solves end without an answer. What they leave of 10 reference s: median 0.39 s, at most 0.77 s; 175 leave 0.5 s or more, none 1 s.

| source | solves of 243 at risk | what it buys |
|---|---|---|
| what failures leave | 0 | at most 0.77 s, often nothing |
| reserve 0.5 s from every solve | 0 | 0.5 s |
| reserve 1.0 s | 2 | 1 s |
| reserve 2.0 s | 9 | 2 s |
| reserve 3.0 s | 14 | 3 s |
| extra work on failures only, 2 s each | 0 | 2 s; +934 s on 5,625 s (+17 %) |

"At risk" counts solves that end later than the reserve allows. So "nothing can be lost" and "same allowance" fit together only up to about 0.5 s, which the
present stage already takes. Beyond that the pass needs extra work, and a fair test must give BASE the same extra work.

## What it would find (the 36 taught problems, now seen, composition of calls alone)

| work | right | wrong |
|---|---|---|
| up to 0.5 s | 9 (6 direct, 3 compositions) | 1 (p-023) |
| 0.5 to 2 s | 2 (p-030, p-038) | 1 (p-044) |
| 2 to 6 s | 1 (p-027) | 1 (p-048) |

- On top of the fixed first stage, 2 s after failure would add **one** right answer (p-038) and **one** wrong one (p-044): score -1.
- BASE already solves p-030. It answers p-037, p-045 and p-048 wrongly, and a pass that waits for failure never sees those.
- Both wrong answers from 0.5 s up call floor-root, which was learned wrong.

## Compared with a relevance rule for compositions

| | second pass after failure | relevance rule for compositions |
|---|---|---|
| can it lose today's solves | no, on extra work | yes, if it opens a larger cap before the plan |
| evidence it needs | none | the outer procedure must be judged on the inner one's results, and computing those is the composition search itself |
| most it can reach | what calls alone can express | the same programs, sooner |
| cost | only on failures | on every unsolved task |

A rule saves work and adds no reach. The second pass is simpler and safe.

## What I would do first

Neither option touches most misses. Of the 29, only 3 are a matter of work (one of them only of the fixed types fault); 11 need steps around a call, 8 a changed
body, 6 a procedure that was learned right, and wrong rules are involved in 10.

1. **Learned rules must be checked harder.** When more than one rule fits the worked cases, REI should find an input where they differ and ask for that
   case before storing the procedure. Three of 11 procedures passed every worked case and were wrong. A fixed procedure also makes any wider pass less
   likely to give wrong answers. First measurement: how many of the lessons still leave two rules standing that differ on ordinary inputs, including
   negative and large ones.
2. **Then a second pass with more reach, not only more work:** small arithmetic after a call and a call on every item (11 of 29).
3. **Changing a stored body in one place** would reach 6 of the 8 twists that change the inside. It is a new mechanism and needs its own proposal.

Each needs its own plan, fresh problems and frozen bars.
