# PRIORITY 0 combined screen: single-shot RESULT (2026-12-20)

**Run:** archive `claude/rei-integrated` at `4e81f72`, launched by the main session on Verda (AMD EPYC 9655, 32 cores),
9.4 min, `P0_LIFELONG=0 bash experiments/EXT-3/verda_p0_screen.sh`. Output (outside git):
`D:\Repos\rei-build\p0b\out\p0\` (`P0_SUMMARY.json`, per-set `summary.json`).

**Gates and integrity:**
- unit gate 45 tests OK;
- import-order test OK;
- every arm: 0 errors, 0 kernel/compiled disagreements.

## Single shot, v7 10 s, fresh state (hidden-valid / wrong fits)

| set (tasks) | NEW+ALL | profile (NEW+ALL+M2r+W2) | profile + COND + MULTIHYP | profile + COVER + MULTIHYP |
|---|---|---|---|---|
| integer dev (598) | 170 / 2 | **181 / 2** | 178 / 2 | 181 / 5 |
| EXT-3 dev (83) | 21 / 12 | 21 / 13 | 21 / 13 | 21 / 14 |
| SM dev (61) | 7 / 0 | 14 / 0 | 28 / 1 | 29 / 0 |
| **combined (742)** | 198 / 14 | **216 / 15** | 227 / 16 | 231 / 19 |

## Wall 10 s on the EXT-3 dev set (83 tasks)

| arm | hidden-valid / wrong fits |
|---|---|
| profile | 30 / 14 |
| profile + COND + MULTIHYP | 32 / 12 |
| profile + COVER + MULTIHYP | 31 / 14 |

## Verdict (`p0_summary.py`, rule frozen in the script)

**Profile: KEEP.** The integrated single-shot profile is the single-shot default.
- Rule: hidden-valid at least NEW+ALL's, and wrong fits at most NEW+ALL's + 2.
- Result: +18 solves, +1 wrong fit. Applied on `claude/rei-integrated`: `Rei(mode='single-shot')` and
  `REI_PROFILE=single-shot` run it.

**Extras (COND, COVER, MULTIHYP): stay OFF by the strict rule.** An extra must add solves without adding wrong fits
over the profile, and both combinations add wrong fits (16 and 19 vs 15).

**Known open item (recorded in `rei/defaults.py`):**
- **Where the extras help:** the conditional extras double state-machine solves (14 to 28/29). Under the wall budget,
  profile + COND + MULTIHYP is the best arm, with fewer wrong fits.
- **Where they lose:** only on integer dev. COND + MULTIHYP is -3. COVER + MULTIHYP is level but +3 wrong fits, and
  MULTIHYP did not remove COVER's extra wrong fits there.
- **Next step:** a targeted fix of those integer-dev wrong fits (or a gate that activates conditional bodies only where
  they are needed), then re-screen.

**Lifelong part:** not run yet (`P0_SINGLESHOT=0 bash experiments/EXT-3/verda_p0_screen.sh`). The lifelong default
(DECOMPOSE + STORE-1) is unchanged until it runs.
