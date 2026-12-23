# COVER-3: COVER with strict acceptance on top of the single-shot default; frozen default-on rule

Written and committed **before** any result (2026-12-21), after COVER-2 (`experiments/COVER-2/results/cover2`): no arm
qualified there; rule 3 (wrong fits) failed for every arm. One iteration, then a decision. Development material only.

## What COVER-2's new wrong fits look like (row fields only: programs and outcomes, no hidden tests)

COVER added 25 hidden-valid solves (207 → 232) and 6 new wrong fits, all on tasks the base left unsolved:

| task | predicates | literals in predicates / constant leaves |
|---|---|---|
| dev592 S1B-L1-12 | 2 | 95 / 95 |
| dev592 S1B-L2-05 | 3 | 75, 66 / none |
| dev592 S2A-L1-03 | 2 | 80, 16 / 80, 20 |
| dev592 S2A-L1-04 | 2 | 73, 18 / 81, 21 |
| dev83 list_functions/c019 | 3 (one a residue on a window sum) | 7 / 3 |
| SM55 track6-T | 3 | 1 / none (the known evidence limit: the visible traces never show the right-wall move) |

COVER's 27 gains:
- every gain whose tree has 2 or more predicates uses only literals of at most 4, and no residue;
- the only larger literal among the gains (69) is in a single-predicate tree.

## Mechanism (`rei/cover.py`, `STRICT = True`; single-shot extra `COVERs`)

A tree with 2 or more predicates may use only literals with |c| ≤ 10, in its predicates and in its constant leaves, and
no residue predicate. A violating tree is relearned from the allowed predicates and labels; if that yields no tree, the
tree is rejected and synthesis returns nothing. Single-predicate trees are unrestricted. The per-piece support stays at
2 distinct rows: 3 was checked locally on SM55 and cost 15 of 39 solves.

**Local check** (SM55, real time 3 s, not work mode): strict keeps 36 of COVER's 39 SM solves; it loses reset5-T,
reset5-O and random4x2s13-C1, which used residues. track6-T's wrong fit remains.

**Projection, stated before the run:**
- strict acceptance should remove the 4 dev592 wrong fits and likely c019, by construction, if the relearned trees are
  not wrong elsewhere;
- track6-T is expected to remain;
- rule 3 may therefore still fail, by one wrong fit.

## Arms (bench_mode PROFILE arms on `B` = NEW+ALL+M2r+W2)

- **B**;
- **+COVERs**;
- **+COVERs+M** (with MULTIHYP);
- **+COVER**, a reference, not a candidate (it failed COVER-2). It is also a cross-run determinism check: its rows
  (fit, hidden validity, program, units) must equal COVER-2's.

**Sets:** dev592, dev83, SM55. Work 10 reference seconds (v8, seq-8192), native3, a single shot from a fresh state.

## Frozen default-on rule (the same five conditions as COVER-2)

A candidate X in {+COVERs, +COVERs+M} qualifies if ALL of these hold:
1. hidden-valid(X) ≥ hidden-valid(B) on every set;
2. total hidden-valid(X) > total hidden-valid(B);
3. total wrong fits(X) ≤ total wrong fits(B);
4. the unit gate passed;
5. integrity: compiled disagreements 0 and errors 0 (X and B), and the +COVER reference identical to COVER-2's rows on
   every task present in both.

The best qualifying arm (most hidden-valid, then fewer wrong fits, then fewer extras) goes into the single-shot default;
`REI_LEGACY_DEFAULTS=1` keeps the old path. If none qualifies, the default stays, the result is recorded as a negative,
and the decision is the main session's (no further iteration is planned here).

## Separate note: why COND, CONDs and CV lose 2 on dev592

From the rows: the lost tasks are solved by the base through deduce in about 1.5-2 reference seconds. With a conditional
synthesizer installed, I1's hypotheses spend deduce's share on longer syntheses (a plain attempt, then guard splits),
and the solve ends without a fit. For example, S2A-L1-02 ends at 8.58 reference seconds, not exhausted, against the
base's 2.03. This is time displacement inside deduce, not a wrong program.
