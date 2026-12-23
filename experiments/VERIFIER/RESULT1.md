# P3 VERIFIER run 1: KEEP OFF (Verda Turin 32V, commit 8e91bd0, 2026-12-21)

Raw outputs: `results/run1/` (full) and `results/run1-smoke/`. Model: `rei/verifier_model_v1.json` (sha256
a0ca5a5a..., MLP 32-16, MARGIN 0.15, abstain on, TAU 0.1, trained on 7,500 generated tasks).

## Frozen rule (PREREG.md): rule 1 fails, rules 2-4 pass
| work 10 s | B hidden-valid / wrong | V | M (diagnostic) |
|---|---|---|---|
| dev592 | 175 / 2 | 166 / 2 | 174 / 2 |
| dev83 | 20 / 10 | 17 / 4 | 20 / 10 |
| SM55 | 12 / 0 | 12 / 0 | 12 / 0 |
| total wrong fits | 12 | 6 | 12 |

Wall 10 s on dev83 (reported only): B 30 / 12, V 23 / 5. The determinism replicate was identical, the unit gate passed,
and there were 0 errors.

## Diagnosis: counts from row fields only (no per-task inspection of hidden tests)
Each task where B had a visible fit is classified by V's row:
- abstention: V returned no program;
- reranking: V's route is `multihyp:*`.

| set | abstained, B correct | abstained, B wrong | reranked ok -> ok | reranked wrong -> wrong | reranked wrong -> ok |
|---|---|---|---|---|---|
| dev592 work | **9** | 0 | 10 | 0 | 0 |
| dev83 work | **3** | 8 | 2 | 1 | 0 |
| SM55 work | 0 | 0 | 0 | 0 | 0 |
| dev83 wall | 8 | 8 | 5 | 2 | 1 |

- **All hidden-valid losses at work 10 s come from abstention.** Reranking caused no loss and also no fix at work 10 s:
  every reranked task kept its outcome. These were behaviorally equivalent swaps, such as a literal program vs its
  digit form.
- **Abstention does not transfer.** On generated TEST, abstention removed 44 wrong fits and lost 0 correct. On dev it
  lost 12 correct fits for 8 wrong removed.
- **Why it does not transfer.** On generated TUNE/TEST, 51 of 56 and 37 of 44 abstentions were UNCONTESTED: no other
  fitting hypothesis behaved differently on REI's probes. The decision then rests on single-hypothesis features
  (size, constants, route, probe consistency), whose calibration belongs to the generated families. Contested
  abstentions (a competitor that disagrees on probes) were 5/5 and 7/7 wrong on generated TUNE/TEST.
- **Generated TEST, reranking only** (diagnostic): logistic +28 fixes / 3 breaks; MLP +22 / 3. Incumbent 599 / 748
  correct, Occam 606, verifier 618 to 624. The dev hypothesis sets offer far fewer real alternatives.

The next step, one more iteration, is RESULT1 -> PREREG2.md.
