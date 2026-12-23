# SM-1 Stage B (trajectories) and Stage C (blind confirmation): DRAFT, not frozen

Draft, 2026-12-20, for the decisions list. Nothing here is frozen or built. It follows `experiments/SM-1/STAGE-A-RESULT.md`
(M1 and M2 passed Stage A: 55 dev tasks, +4 on learn and +4 on predict over max(B0, B1)). Tonight, LANG-2b I1 and CONST-1
passed static screens and then failed in trajectories. Stage B is therefore the real test of SM-1, and Stage A's small
static margins carry no weight by themselves.

## 1. Question

With learning on, across sessions (the CARRY-1 / CTX-1b protocol), do M1 and M2 raise hidden-valid **exam** solves on
state-machine streams over the strongest equal-work baseline max(B0, B1)? Do the state-machine programs they build get
**stored and reused** by later solves, including solves in other formats of the same machine? And do they leave the
integer-list substrate unharmed in its own trajectories?

## 2. One design issue to decide first: I1 is inside M1 and M2

`SMInducer` runs I1's hypotheses first, so every M arm contains I1. In integer-list trajectories, I1 lost to B1 by 30
exams (256 vs 286, LANG-2b Stage B). In Stage A, all of the +15 on the regression came from I1's hypotheses, and 8 of
M2's 9 SM-dev gains came from the SM hypotheses.

On integer-list streams, M arms will therefore most likely reproduce I1's loss to B1, whatever the SM hypotheses do.

**Proposal (decision 1):** add **M2s**, the same SM2 hypotheses with I1's own hypotheses off (a flag in `SMInducer`;
`rei/induce.py` stays untouched). M2s has not passed Stage A, so it first needs a **Stage A′** rerun: SM dev plus the
592 regression, the Stage A gates unchanged, about 1.5 CPU-hours, about 5 min on Verda. It goes to Stage B only if it
passes. Without M2s, Stage B can still be read, but SM's effect on integer-list trajectories stays confounded with I1's.

## 3. Material (development; generated, open to implementers)

**SM streams** in the runner's layout (`{family}{A|B}-io.json`, levels 0-3 plus controls). A new stream builder is
needed (work item 1). It is generated from `machines.py` families with **new seeds and new machine instances**, so the
55 Stage A tasks are not reused as exam items.

| role | family pool (dev) | per session |
|---|---|---|
| X, Y, Z, W | parity/symparity; modk; reset/satreset/track; lock/random | A and B sessions = different machine instances of the same family (B: returning family, new machines) |

Session content, the same for each of 3 machines in the session:
- **L0:** T (learn);
- **L1:** C1 (horizon-1 plan);
- **L2:** P (24 visible cases);
- **L3 evaluation (exam):** O for the session's machines, plus P on 2 machines of the family that were not learned;
- **controls (exam):** 3 SM tasks from a held-out family (the same in every arm).

That gives 12 learning tasks and 6 evaluation tasks plus 3 controls per session. For a returning family, cold starts on
its L1-L3 come first, as in the protocol.

Why this layout: the exam asks predict-format questions about machines whose T (and C1, P) REI learned earlier in the
session. Exam gains can then come from **cross-ability transfer** (a stored state-register program reused as a structural
step, `d_single(d_last(T))`, or as `h_map(λ, T)`), not only from solving each exam task from scratch.

Streams: the 4 cyclic orders XYZW, ZWXY, YZWX, WXYZ (as LANG-2b Stage B; they share families, so they are not
independent samples), with 8 sessions each (PATTERN XA YA ZA XB WA YB ZB WB).

**Integer-list streams** (regression): LANG-2b Stage B's 4 development streams (S0-S3, the same rotations), unchanged.

## 4. Arms (whole trajectory; native2 or Python as LANG-2b Stage B, fixed at the freeze)

| arm | contents |
|---|---|
| B0 | FIXED |
| B1 | DECOMPOSE on every solve |
| M1, M2 | as frozen in Stage A |
| M2s | only if it passes Stage A′ (section 2) |
| B2X2, B2X4 | extra compute, descriptive only |

Exams use each arm's own solver configuration, as in LANG-2b Stage B, where the arm switch was on for the whole
trajectory.

## 5. Draft gates (Stage B; per arm that passed Stage A)

1. **Net exam gain on SM streams:** arm − max(B0, B1) ≥ +3 hidden-valid exam solves (cold starts, L3 evaluation and
   controls, summed over the 4 streams). Positive in ≥ 3 of the 4 families, with no family negative by more than 1.
2. **Downstream reuse** (required before any acquisition claim): ≥ 4 later hidden-valid solves that call a stored
   SM-produced program (direct, transitive or memory reuse), in ≥ 2 families. **At least 2 of them must be
   cross-format**, for example T learned and then O or P solved through it. Otherwise any gain is reported as
   construction only.
3. **No regression:**
   - SM controls not lower than B0 by more than 1 per stream;
   - wrong generalizations not higher than max(B0, B1) by more than 1 per stream;
   - **on integer-list streams**: exams ≥ B0 − 2 and controls ≥ B0 − 1 per stream. That is the substrate gate. The
     difference from B1 is reported, and for M1 and M2 it is expected to repeat I1's loss (section 2).
4. **Integrity:** LANG-2b's §6 checks (contamination, exam state restore, over-allowance 0, errors 0), plus a
   determinism replicate of one stream per arm on a second machine.

Verdicts: pass, fail, or inconclusive (fewer than 4 SM streams completed).

## 6. Stage C: blind confirmation (after Stage B, if an arm passes)

- **Before authoring:**
  1. freeze the generator spec (v2 conversion, the stream layout of section 3);
  2. write `validate.py` (format, exact conversion from the machine data, non-isomorphism to every dev machine, plan
     reachability, deduplication). It prints counts and hashes only.
- **Authoring:** the blind author's brief from `sm-0-proposal.md` section 7, sent by the main session as custodian:
  - 6 families, at least 2 of them not variants of the dev families, 3-5 machines each, two-valued λ, minimal machines;
  - the author also supplies session groupings (which machines form A and B);
  - implementers never see the result.
- **Conversion and streams:** by the custodian, with seeds the implementers do not know.
- **Runs:**
  - static, as Stage A (all formats; gates with sign tests, ≥ +6 on the targeted ability, p ≤ 0.05, Holm across arms);
  - trajectories, as Stage B (the same gates).
  - One run each. The blind pool is used once.

## 7. Work items and cost (estimates)

**Work items:**
1. SM stream builder: about 150 lines in `experiments/SM-1/`, with tests (layout, determinism, no overlap with Stage A
   tasks).
2. Runner arms: add M1, M2 (and M2s) to the LANG-2b Stage B runner (`cascade.py` takes inducers as deduce patches, as
   it does for I1). MBX owns that file, so coordinate or wrap it.
3. Gate script for section 5, including cross-format reuse detection from the solver's reuse records.
4. Stage A′ for M2s (if decision 1 is accepted).

**Compute:**
- SM streams: 4 streams × 8 sessions × about 21 solves × (5 arms at 10 s + B2X2 + B2X4), about 60,000 reference
  seconds.
- Integer-list streams: 4 streams × 3-4 arms, about 100,000 reference seconds.
- Together, about 20 CPU-hours in Python, or about 5 with native2: under $5 at $0.40/h.

## 8. Decisions for the list

1. Add M2s (I1's hypotheses off) via a Stage A′ rerun before Stage B?
2. Accept the SM stream layout (machines learned in T/C1/P, exams in O and on unlearned machines of the same family)?
3. Backend for Stage B: native2 as LANG-2b Stage B (needs a native check of `induce_sm`'s Python-only path; it charges
   through the same counters), or Python reference (exact, slower)?
4. Is an I1 × 592 static add-on wanted, to turn Stage A's construction argument (I1 alone gets at least +15 on the
   regression) into an exact number?
