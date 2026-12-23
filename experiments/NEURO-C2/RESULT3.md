# NEURO-C2 run 3 (scorer v3, DREAM-2 and TEACH training sources): result

**Verdict under PREREG3:** OFFLINE GATE FAILED. v3 is recorded (`rei/neuro_c2_model_v3.json`, nc2-b6a59c527b20,
extra `NC2V3`) and is **not run on Verda**. NC2 keeps scorer v2 and stays opt-in.

## Training

`train_log_v3.txt`: 6 on-policy iterations, seed 2. Each iteration takes 250 generated tasks plus 1/6 of each new
source:
- DREAM-2: 2,102 training tasks, sha256 b9d59b71…5746ab, 510 held out by a fixed id split;
- TEACH: 433 traced tasks REI solved hidden-valid (127 of them solved only after the first, 10 s, try).

16,160 samples in total.

| iteration | missed actions on the DREAM-2 slice | generated held-out (80) | DREAM-2 held-out (first 150) |
|---|---|---|---|
| 0 (untrained) | – | 1 | – |
| 1 | 85% (1162 / 1374) | 29 | 6 |
| 2 | 81% | 34 | 6 |
| 3 | 78% | 35 | 6 |
| 4 | 64% | 34 | 6 |
| 5 | 65% | 44 | 5 |
| 6 | 61% (947 / 1540) | 35 | 5 |

The scorer learned to rank the ground-truth tuples of REI's missed steps higher: actions missed from the beam fell
from 85% to 61%. On the training-time held-out sample, that did not turn into more DREAM-2 tasks solved.

## Offline gate (`offline_gate.py`, both models in the same run; `offline_gate_v3.json`)

| held-out set | v2 (nc2-c8dcb7aceab8) | v3 (nc2-b6a59c527b20) | condition |
|---|---|---|---|
| DREAM-2, all 510 | 13 | **23** | strictly higher: **holds** |
| generated, 80 tasks, seed 10002 | 38 | 33 | not lower: **fails** |

## Reading

- On the class it was trained for, REI's own missed and slow exercises, v3's search solves 23 of 510 against v2's 13.
  That is a large relative gain, but on a small absolute base (4.5% of held-out tasks).
- On v2's own generated distribution, v3 is 5 tasks lower.
  - Part of that is noise in the measurement. The evaluation gives each task 1 s of real time on the laptop, and the
    same model scores differently across runs: v2 scored 35 at the end of its training log and 38 here; v3 scored 35
    at the end of training and 33 here.
  - So the generated difference is near the run-to-run spread. The DREAM-2 difference (+10 of 510) is larger.
- The gate is frozen, so it decides: no Verda run from PREREG3.

## Possible next steps (each needs a new frozen rule)

1. **Deterministic offline evaluation.** Give each task a fixed proposal or work budget instead of 1 s of real time,
   so the gate is not judged on timing noise. Then re-gate v3 against v2 under a new rule.
2. **The Verda screen PREREG3 specified**, frozen unchanged as PREREG4, without the offline gate. The work-budget
   Verda run is the measurement that decides adoption anyway, and PREREG3's Verda rule only judges the NC2-route
   count.
3. **Different weighting of the sources.** For example, mix the generated stream with DREAM-2 so the generated
   distribution is not diluted.
