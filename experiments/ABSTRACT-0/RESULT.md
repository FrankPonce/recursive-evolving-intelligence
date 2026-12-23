# ABSTRACT-0 result: NO HEADROOM (archive mining stops; TRANSFER-0 continues)

**Rule:** `docs/research/abstract-0-headroom.md`. The go rule was committed before any number (0dbeabc) and amended
before any number to Astra's reachability definition (ac25d71).

**Material:** offline, development artifacts only.
- 4-rotation development trajectory checkpoints (session 7 pools) from LANG-2b Stage B, CONST-1 Stage B and STORE-1,
  plus the A0/S0 development trunk;
- the 592-task static screen (CONST-1 Stage A rows, every arm's fitting programs).

**Tools:**
- Script: `experiments/ABSTRACT-0/abstract0.py`.
- ABSTRACT-1's anti-unification, signatures and hole instantiation, used as a library only.
- Wall-time budget, uncharged; an upper bound.
- Counts: `results/abstract0.json`.

## Go rule: FAIL on both conditions

| condition | required | measured |
|---|---|---|
| failed dev tasks reachable via schemas (visible fit) and not covered by induce | ≥ 10 | **9** |
| signature precision (retrieved (task, schema) pairs whose instantiation fits) | ≥ 0.3 | **0.009** (24 of 2,739) |

## Answers

1. **Shared skeletons exist, mostly small.**
   - Sources: 669 distinct solved programs over 211 tasks.
   - Pairs:
     - within a family: 320 shared a skeleton with ≥ 1 hole, 1,882 did not;
     - across families: 1,199 shared one, 4,872 did not.
   - Schemas covering ≥ 2 tasks: 56 (7 within-family, 49 cross-family). Fixed nodes: median 3-4 (16 have only 2).
     Holes: 1 (34), 2 (17), 3 (5). Tasks covered per schema: median 4, max 34.
2. **Few failures are reachable.**
   - B1 failed 466 development tasks (not hidden-valid in the static screen).
   - Reachable via schemas, with an executable instance verified on the visible cases: 18 (17 hidden-valid).
   - Not covered by induce: 9, all hidden-valid; 5 controls, 3 L0, 1 L1.
   - Cross-family sources only: 17 reachable, 8 not covered by induce.
3. **Signatures are generic, not discriminative.** Precision is 0.009: almost every retrieval brings schemas that do
   not instantiate to a fit. That is FAIL-0's finding again: "length-preserving" and similar keys match nearly
   everything.
4. **Overlap.**
   - Induce: 9 of the 18 reachable tasks are already solved by deduce with LANG-2b I1 (maps and windows with
     arithmetic bodies).
   - COMPOSE-1b: of the 9 left, 5 are element-wise max / min / difference of two branches over neighbouring slices
     (`e_mapi(max|min|b−a, zip(init(x), tail(x)))`), the shapes COMPOSE-1b's partial lookup targets.
   - The rest:
     - S0-B-L0-11, S1-B-L0-09 and S2-B-L0-09: "last k" via reverse ∘ take ∘ reverse;
     - S3-B-L1-01: interleaved reversal.

## Reading

- Archive mining for schemas adds little that existing mechanisms (induce, COMPOSE-1b) do not already reach.
- The retrieval keys are too coarse to pay for themselves.
- Per the directive, archive mining stops here. ABSTRACT-1 is not pursued on this evidence, and TRANSFER-0
  (polymorphic exact reuse) continues.
- A future schema mechanism would need discriminative retrieval: for example, signatures that include behaviour on
  probe inputs, or learned retrieval. That needs its own headroom check first.
