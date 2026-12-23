# GUIDE-2b: result (2026-12-22): VOID

**Run:** freeze 3 `1505f03` (Amendments 1 and 2), job rei-build/gd4, launched by the main session. Verda, AMD EPYC 9655,
8 workers, 265 minutes, exit 0.

**Material:** generated integer-list worlds (development). No sealed, concept or custodian material.

**Aggregates:** `results/run1/` (`choice.json` with the val table, `constants.json`, `overlap-val.json`,
`overlap-test.json`, `records.json` (info only), `tree_n.json`, logs). Records, models and replay rows are not committed.

## Verdict: VOID under the frozen rule

The test step stopped on the plan's own integrity rule, "overlap on test is not 0: the split is broken and the result
does not count". On test, `same_up_to_constants` = 0.0063 (4 of 632 targets equal a training target's program up to
constants); `same_program` and `same_family` were 0. The realism step and the summary did not run.

**No test number is reported.** The 4 targets are not dropped to rescore.

## Why val was 0 and test was not

**Chance, at the observed rate.** At 4 in 632, the 228 val targets would be expected to hold about 1.4 such matches;
none has a probability of about e^−1.44 ≈ 0.24. So the val check passing does not show that val was cleaner by design.

**A definitional puzzle that the local files cannot settle.**
- By `split.py`'s definitions, two programs with the same skeleton (constants replaced) have the same family (root kind
  plus sorted child kinds). Training targets all have family part `train` (1,312 of 1,312, checked here), and test
  targets have family part `test`.
- So a test target equal up to constants to a training target should be impossible. Yet the overlap check found 4.
- On the 1,312 training programs, no skeleton maps to two families (checked). The mismatch must therefore sit between
  how training and test programs are represented. One way it could happen [guess]: a child stored as a tuple in one
  record and as a list in the other, which `json.dumps` writes identically but `family()` skips.
- The records needed to check this stayed on the run machine.

## Descriptive only: the validation numbers (228 targets, 57 worlds)

**Bar:** M3 work at least 5x less than today's order, guide time charged.

**Charged factor (the plan's measure), chosen variant per candidate:**

| candidate or reference | chosen on val | factor | 95 % interval |
|---|---|---|---|
| PRE | level, ×2 | 2.52 | 2.07 – 3.07 |
| TREE | TREE1, level, ×4 | 0.48 | 0.35 – 0.66 |
| SOFT | level, ×16 | 0.46 | 0.35 – 0.61 |
| LIVE | level, ×1 | 0.22 | 0.19 – 0.27 |
| MB | random, level, ×8 | 0.02 | 0.02 – 0.03 |
| FREQ (reference) | level, ×1 | 3.14 | 2.62 – 3.75 |
| G2 (REI's old order) | – | 2.20 | 1.93 – 2.49 |
| uniform | – | 1.03 | 0.96 – 1.13 |

**On picks alone** (no charge; descriptive), the ranking is strong:

| variant | factor | 95 % interval |
|---|---|---|
| TREE1, level, ×1 | 34.3 | 23.4 – 50.6 |
| MB-random | 20.8 | |
| MLP | 20.4 | |
| PRE, level, ×2 | 16.2 | 11.8 – 22.9 |

So every candidate fails on cost, not on ranking:
- TREE1's charge is 88 to 93 % per-choice scoring: 6.05 µs per scored candidate, against 2.24 µs per executed native
  candidate.
- PRE's is 73 % picks and 22 % its per-target table, 23.5 ms per target, about 10,500 candidates of work.

**Constants** (measured with 8 processes at once): t_native 2.24 µs per executed candidate; kernel 0.08 µs per value
(bits) and 0.32 µs (all relations); Python 5.8 and 182 µs. g (reported only): base 16.65 (157 records), taught 41.7
(143).

## A charge fault found while writing this record

The frozen code computes `flag_share` per target (values the kernel cannot encode, charged at Python time), stores it
in each replay row, and never applies it.
- **Cause:** `charge()` reads `r.get('flag_share', 0.0)`, but it is called with `run_variant`'s record, which lacks the
  field, not with the row.
- **Effect:** the stored gate work equals the formula with the flagged share set to 0, recomputed here on PRE and
  TREE1 rows. Values the kernel could not encode were charged at kernel cost.
- **How much:** on val the mean flagged share was 0.33, and 48 of 228 targets had a target the kernel cannot encode
  (share 1.0).
- **Consequence:** the charged factors above are therefore overestimates for every arm that computes features. FREQ,
  RANDOM, G2 and uniform are not affected.

## Answer to the main session: did any val variant come near 5x?

**No.**
- The highest upper interval on val is 3.75 (FREQ, a reference). The best candidate's upper bound is 3.07 (PRE, factor
  2.52).
- Both overstate the frozen measure, because of the charge fault above.
- A rerun with the split and the charge repaired would not reach 5x with these guides. Their ranking would (34x and 16x
  on picks), but each scored choice or each target costs too much against one native candidate.
- A rerun is worth something only with a guide whose cost per choice is a small fraction of 2.24 µs and whose
  per-target cost is small, or with the guide moved into the native enumerator.

## Limits

- Development material. One run.
- The overlap cause is not verified.
- The charge fault means the val factors are upper bounds of the frozen measure.
- No test, realism or summary output exists.
