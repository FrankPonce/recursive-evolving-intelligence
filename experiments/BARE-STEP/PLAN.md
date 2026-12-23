# BARE-STEP: does she fail the concept, or the step around it?

**Status:** frozen by the commit that adds this file with its generator, scorer and Verda script (2026-12-22). Development diagnostic; no solver change.
Asked for by the main session after WHY-MISSED (`claude/why-missed` 2af60a4): 84 of dev592's 96 "single-concept" tasks apply the concept and then one more step.

**Question.** At the same budget and with the same examples, does REI acquire a concept more often when it is shown bare than when one more step follows it? If so, is
the cause the longer program, the hidden output, or that her right answer does not contain the concept as a usable part?

## Material

The 24 dev592 concepts. The custodian (mbx) runs `generate.py`, stages `data/bare-step/tasks.jsonl` and keeps the key. dream1 and the main session see totals only.

- 3 new input sets per concept, 8 visible and 32 hidden cases each, inputs drawn as in ASK1-PRETEST. **The bare and the wrapped tasks of a set use the same inputs.**
- **B, bare:** the output is the concept's own.
- **Wrapped:** one more step is applied to the concept's output. Every step is **one operator node** of her language. The list is fixed here:
  - **I, nothing hidden:** `reverse`, running sum. The concept's output can be recovered exactly.
  - **N, something hidden:** numeric sort, unique, drop first, drop last, every second, differences. Three per concept, in a fixed hash order.
- A step is used for a concept only if, on the visible cases of every set, it changes at least half of the concept's outputs, the concept still matters under it on at least half, and at
  least 3 outputs differ. A concept needs at least 3 steps with both kinds present; otherwise it is dropped and counted.
- At most 24 x 3 x (1 + 5) = 432 tasks.

## Run

Today's default single-shot REI through `bench_mode.py` (arm `NEW+ALL+M2r+W2`), 10 reference seconds of work, native3, each task in its own exam. She sees only the visible cases.

## Measures

- **Right:** her answer gives the task's outputs on all 32 hidden cases. A **wrong answer** fits the visible cases and fails a hidden one; it is reported per arm.
- **Acquired:** right, **and** her program or one of its pieces, run by itself on the hidden inputs, gives the bare concept's outputs on all 32. This is the same test in both arms. A piece is a
  subprogram, as it is or with one inner subprogram cut out, and library calls are also unfolded. So a concept still counts when she put the step inside or in the middle of it. For wrapped tasks the scorer picks the piece, using the reference outputs. REI could not do that, so this is an upper bound on what she could separate.
- **Per concept,** each measure is a share of its tasks: 3 bare, up to 15 wrapped. A concept counts when its share is at least one half. Concepts are paired.

## The length control

A wrapped program needs one more node, so a loss could be depth again. The I steps cost exactly the same node as the N steps but hide nothing.

| difference in concepts | reads as |
|---|---|
| bare acquired minus wrapped solved on I steps | **length**: one more node, nothing hidden |
| solved on I steps minus solved on N steps | **hiding**: the same length, but the output no longer shows the concept |
| wrapped solved minus wrapped acquired | **no usable part**: she solved the task, but the concept is not a part of her program |

Also reported, not in the rule: wrapped success for concepts whose bare program is at or below the median size against above it, and the extra nodes in her wrapped programs.
One limit: a reversed or summed output can also mislead stages that look at the target, so "length" means "one more node and a different-looking target".

## Rule (frozen)

D = bare acquired minus wrapped acquired, in concepts.

| verdict | condition | what follows |
|---|---|---|
| **INVALID** | a missing row or a row error; fewer than 20 concepts; bare acquired under 8 (the pre-test had 12); or the scorer's re-run disagrees with the solver's hidden check on more than 2 % of programs | no conclusion |
| **FINDING** | D under 6 | finding the concept stays the obstacle; do not build separation |
| **SEPARATE THE PART** | D at least 6, and more concepts are lost after solving (no usable part) than before it (not solved) | work on getting the concept out of a right answer |
| **UNDO THE STEP** | D at least 6, otherwise, and hiding is larger than length | work on guessing the last step and searching for what comes before it |
| **LENGTH** | D at least 6, otherwise | depth again: finding stays the obstacle |

The main session's threshold of 6 is unchanged. The last three rows split its "at least 6" case, because it asked for length to be ruled out before work on separation starts.

## Known beforehand

- **The hard half is nearly decided.** In ASK1-PRETEST at 10 s and 8 cases, she acquired 12 of 12 easy concepts and **0 of 12 hard ones, though they were shown bare.** The hard ones are, by
  definition, those whose four dev592 tasks the default failed. So about 12 bare concepts are expected, and presentation does not explain the hard 12 at this budget. This run can only move the easy 12.
- dream1's earlier contrast (16 of 24 bare, against 5 in the learning run) mixed budgets: 16 needed up to 600 s.
- D is therefore at most about 12, and 6 means half of the easy concepts. FINDING would also cover a real effect on up to 5 concepts; the shares are reported for that reason.

## Cost and output

At most 432 tasks x 10 s on 8 workers: about 10 minutes, plus build. Committed: `summary.json` (totals only), `data_sha256.txt`, `env.txt`, `run.log`. Never: tasks, rows, programs, the key.

## Check before the freeze

A dry run on 5 made-up concepts (laptop, 1 s, no dev592 material) went through all steps. It showed that the first scorer missed concepts when REI had moved the step inside or
into the middle of the program, or had called a taught entry that contains the concept. The definition of a piece above is the correction. No dev592 result was seen.

## Limits

- One development set, 24 concepts by same-vendor authors, and steps chosen by dream1. dev592's own extra steps may be of other kinds.
- A result here says what she acquires in one solve. It does not show that she would store or reuse it.
