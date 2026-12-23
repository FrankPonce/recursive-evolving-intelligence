# Piece-first search for lesson steps: the 33 again, from the rows (proposal, not built)

**Status:** descriptive and a proposal, 2026-12-23. Nothing is built. The numbers come from diagnosis 6
(`results/diag6/`, dg7), from enumeration counts measured locally on REI's own operator table (work units, so the same
on any machine), and from typed-grammar counts of that table.

## The rows

**1. Pieces.** Of the 33:
- 25 hold at least one kept piece: 17 one piece, 8 two.
- 8 hold none: 2 not-found steps, and 6 of the gate-rejected steps (2 of them element steps on rows).
- The step's witness uses every kept child, so every step with pieces must use all of them.
- **These are two problems.** Steps with pieces are kept apart from steps without.

**3. Steps without pieces (8).**
- All 8 need 3 operators with constants as one node. 4 of them hold a constant of 10 or more, which pushes them to 5
  to 8 kernel operators.
- A full level 3 measured on REI's table: 13,443 candidates and 1.71 s of work for a list input; 3,494 candidates and
  0.42 s for a number input. **Run first, level 3 fits in 10 s.** Today the forward pass gets FORWARD × BIDIR = 0.4 s of
  a 10 s step and stops inside level 3.
- The 4 steps with a large constant would need level 5 to 8, about 20 to 50 times more. That does not fit.

**4. The 155 built steps of 3 operators: which stage built them, and why not these?**
- The rows do not record the stage that built a step. The lesson runner keeps no `via` field, which is the smallest
  counter that would answer it.
- **What the rows do show:**
  - **Constants:** 8 of the 24 three-operator misses hold a constant of 10 or more, against 10 of the 155 built.
  - **Outputs:** 4 of the 24 output a list of lists, against 3 of the 155.
  - **Pieces and seeds:** they look alike (kept children 0, 1 or 2 in both, seeded about half in both).
- So large constants explain part of the gap and nothing else shows. Since none of them lies within the forward pass's
  level 2, the built ones came from DEDUCE, REI-best or the procedure stage, and those did not reach these 33.

## 2. The mechanism: search from the step's own pieces

On a lesson step with pieces, first enumerate only programs that call **every** one of the step's own pieces, smallest
first. The input and the pieces are the leaves, REI's first-order operators the nodes, and each candidate is checked on
the visible cases. Then run today's solver on the rest of the step's work. The gate is unchanged. The lesson already gives
the pieces, so this uses no new knowledge.

**This is component-based synthesis.**
- **[Jha et al., ICSE 2010](https://people.eecs.berkeley.edu/~sseshia/pubdir/synth-icse10.pdf)** (read earlier) builds
  programs from a given component set.
- **SyPet** ([Feng, Martins, Wang, Dillig, Reps, POPL 2017](https://www.cs.utexas.edu/~isil/sypet-popl17.pdf); code at
  [github.com/utopia-group/sypet](https://github.com/utopia-group/sypet), Java, a simplified version without the paper's
  pruning):
  - It models components as a Petri net whose places are types and whose transitions are methods.
  - Reachability finds sequences of calls that produce the output type by consuming the input types.
  - A path is a program sketch, which is then completed and tested.
  - The idea REI can use: restrict search to programs built around the given components, typed, before any open
    enumeration.

**Count at 10 s, typed grammar on REI's table, before removing equivalent programs** (so these are upper bounds):

| step | 3 operators | 4 operators |
|---|---|---|
| 1 piece (list → list or list → number) | 466 to 1,466 | 26,541 to 67,651 |
| 2 pieces (list → list and list → number) | 20 to 49 | 1,850 to 2,958 |
| no piece (open level 3, for comparison) | 3,819 to 15,863 | — |

**Measured throughput:** about 8,000 candidates per second of work.
- 3 operators with a piece: under 0.2 s.
- 4 operators with 2 pieces: under 0.4 s.
- 4 operators with 1 piece: 3.5 to 8.5 s, which fits only if it runs first with most of the step's work.

**Reach by count:** a step is reachable if it has pieces, no constant of 10 or more, and at most 4 operators. **That is 17
of the 33:** 12 not-found and 5 element steps on rows.
- 8 have two pieces and 3 operators;
- 4 have one piece and 3 operators;
- 5 have one piece and 4 operators.

The 8 steps without pieces and the 8 with large constants are out of reach for this mechanism.

**Why this is not lesson search A again:**
- A ran an open forward search over the full table for 5 s, with the pieces seeded.
- It found programs for 121 steps, but its first fits on 8 narrow cases were often wrong, and it lost 3 concepts net.
- Requiring every piece shrinks the space by a factor of 10 to 700 at 3 operators, and so shrinks the set of wrong fits.
  That is the point to test.

**Estimate in concepts:**
- **The 12 not-found:** each, once found, still has later steps at about 85 % each in the trace (about 0.6 per concept
  over its remaining steps). I put the chance the found program passes the gate at about 0.6. That gives about 4.
- **The 5 gate-rejected element steps on rows:** about 1.
- **Estimate: +3 to +6 concepts on the spent 80.** Development evidence only.

**Kill conditions, fixed before any run:**
1. **Static, on Verda with diagnosis 6's guards:** fewer than 12 of the 17 reachable steps have their assembled program
   in the enumerated space within the counted budget. That means the space misses them, for example through operand
   kinds the grammar does not cover.
2. **Development run on the spent 80**, SEEDED+H against SEEDED+H plus piece-first search, same tree:
   - fewer than 6 of the 17 steps kept and exact; or
   - wrong first fits (gate-rejected) in more than half of the steps where the search found a program; or
   - net per concept ≤ 0.

   Any one of these kills it.

## What would carry over to REI's default solver

- **When it applies:** once REI offers a library entry or a taught entry to an ordinary solve, the same search applies:
  programs that call at least one offered entry, typed, smallest first, as a short stage before the open enumeration.
- **Today:** the procedure stage does a narrow version of this. It allows one call on the input, then nothing, a unary
  list operator, or DEDUCE on the call's values. The open enumerator sees the entries only as ordinary operators, at
  level 1 like everything else.
- **What carries over:** a typed, entry-first enumeration with every entry required (or at least one), capped at 3 to 4
  operators, costing well under a second when one or two entries are offered.
- **Before any default:** it would need its own no-harm check on the 724, because offering entries more eagerly is what
  CURRICULUM-2 lost answers to.
