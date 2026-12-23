# PHASE-ACCOUNTING: result (2026-12-22, development)

**Verdict under the frozen rule: both switches stay off.** Holding LIB-BOUND's first phase to its 60 % share costs solves.

Code 9fdf7e7, rule `RULE.md` (frozen in that commit), run once on Verda, 97 minutes, accounting v8, work 10 s, 8 dev592 streams.

| arm | hidden-valid | wrong fits | adoption |
|---|---|---|---|
| BASE (today) | **1,324** | 65 | |
| METER | 1,227 | 61 | fail: fewer hidden-valid |
| BOTH | 1,227 | 61 | fail: fewer hidden-valid |

BASE is ahead in all 8 streams (by 2 to 21). All gates pass: single-shot rows are identical to main with the switches off and on
(dev592, dev83, SM55), one lifelong stream is identical with them off, and the unit tests pass on the machine, including the
recovered VOCAB-P7 loss and the save, restart and continue check.

## Descriptive, checked after the verdict (`spend_check.py`)
- **BASE does not win by overspending.** Over 6,400 solves no arm passes its allowance by more than 0.01 %. Total work is 50,048
  reference s in BASE and 50,498 in METER.
- METER loses 98 solves and gains 1. The 98 come from 30 distinct tasks, repeated across streams.
- In METER 1,574 first phases were stopped at their share. The second phase solved 110 instead of 98; the first 793 instead of 897.
- The rule's premise did not hold here: in BASE the second phase started after every unsolved first phase (never missed in 6,006).
  The loss that motivated this item came from SM55.
- The eligibility check found only 34 solves that needed no split, and changed no total.

## Reading
Work given to the narrow first phase is worth more than the same work kept for the fallback. That suggests, but does not show, that
a share above 60 % would help. It was not tested, and this item is closed.

## Merged anyway
Both switches (off), and two restart fixes that are now on: META1V2's saved time and TEACH's record of which entries it installed
survive a save and restart. Checkpoints written before load as they did.

## Limits
Development tasks; the 8 streams reorder the same tasks, so they are not independent. Raw rows are outside git (103 MB,
`rei-build/pha1`).
