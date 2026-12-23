# RELATIVE-1: how far the frozen order reaches (builder's note, before any run; decides nothing)

Made-up tasks only (`reach.py`). The build follows `RULE.md`. This note is for the rule's author.

**Finding.** Deduce has 2 of a task's 10 reference seconds. Before relative candidates are tried at a chain state, that state's element-alone candidates (and induction) must have
failed, and on made-up tasks this takes about 0.3 to 1 s per state, mostly in the filter and map body scans. So deduce gets through only about three or four chain states. On the input itself
relative cores are reached. Behind one structural step most are not.

| 33 made-up tasks behind one step (sort, tail, init, every second, first 5, without the first 2), 8 visible and 32 hidden cases, deduce alone, 2 s | right | wrong | no answer |
|---|---|---|---|
| the build, in the frozen order | **6** | 3 | 24 |
| prototype: once the input state has failed, one relative pass over all one-step states | **28** | 3 | 2 |

The relative candidates themselves are cheap: about 0.01 s per chain state, and 0.004 and 0.016 s for the whole pass on the two tasks where it found nothing.

**Why it matters.** About half of the 30 tasks that need the form sit behind one step, and line 5 asks for 12 of 30.

**Limits.** The builder made these tasks up knowing the form, with equal shares of the six steps. Only deduce ran; later stages could solve some of them, or lose work. The prototype answers
before the one-step states' element-alone candidates have been tried, so an answer found there today could be replaced by a relative one: the trap half and the 724 would have to show whether
that costs anything. The prototype is not in `rei/`.

## After AMENDMENT-1 (`dea2601`), before any run

The numbers above are from build `7881acd`, whose order no longer exists in the code. The same 33 made-up tasks with the amended order (`reach.py`, deduce alone, 2 s):

| | right | wrong | no answer |
|---|---|---|---|
| switch off | 4 | 3 | 26 |
| **build, amended order** (the relative fit is a fallback) | **29** | 3 | 1 |
| prototype, answers at once | 28 | 3 | 2 |

So returning the relative fit only as a fallback costs nothing here. Relative work per task: median 0.006, largest 0.059 reference seconds. A fallback answer uses up deduce's whole share, because deduce
first goes on looking for its own answer.

**What stays open** (`AMENDMENT-1.md`, last section, `82a2cbe`; accepted by the main session). The guarantee is narrow: a relative fit found behind a step never replaces an ordinary
answer that deduce still reaches within its share. A relative fit on the input can come before an ordinary answer behind a step; the passes spend work inside deduce's share, so a late
answer can be cut off; and a fallback fit is returned instead of whatever the stages after deduce would have found.
