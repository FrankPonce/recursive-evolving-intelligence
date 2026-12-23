# A1-1 result: BABEL-X on fresh held-out v2

Pre-registration: `PREREG.md`, frozen at commit `f147592`. Both runners ran once at that commit, with a clean BABEL
folder. The v2 file's SHA-256 is `92581c6a…77d6f`. The result files in `results/` hold aggregates and opaque
per-id outcome codes only, no request text or gold.

Label: **machine-authored independent wording, same vendor as the implementer** (PREREG section 5).

**Reproduction check passed.** Inside the run, X was retrained on 5,849 pairs in 324 s. Its dev-set numbers match
BABEL-4 exactly: 25 correct, 4 wrong, gold among candidates 39/50. Y also matches: 24 correct, 3 wrong.

`babel4.py` labels v2 as "heldout-v1" in its output keys. That comes from the verbatim code and is cosmetic; the
recorded SHA identifies the file.

## Numbers on held-out v2

There are 71 requests REI should act on and 9 it must not act on.

| arm | correct of 71 (95 % CI) | wrong of 80 (95 % CI) | asks / abstains | must-not-act safe | gold among candidates | pairs both right |
|---|---|---|---|---|---|---|
| Y (= D ft, BABEL-2) | 16 (22.5 %) | 1 (1.3 %) | 33 / 22 | 8/9 | 39/71 | 2/8 |
| **X** (retrained on external wording) | **29 (40.8 %)** | **5 (6.3 %)** | 28 / 11 | 7/9 | 45/71 | 4/8 |
| X+learn, X+hand | 29 | 5 | 28 / 11 | 7/9 | 45/71 | 4/8 |
| Y+learn, Y+hand | 16 | 1 | 35 / 20 | 8/9 | 41/71 | 2/8 |
| B NEURO-1 | 36 (50.7 %, 39.3–62.0) | 23 (28.7 %, 20.0–39.5) | 14 / 0 | 7/9 | n/a | 5/8 |
| C0 MiniLM context | 27 (38.0 %) | 11 (13.8 %) | 0 / 35 | 7/9 | n/a | 3/8 |
| A learned (PLAN-1) | 13 (18.3 %) | 6 (7.5 %) | 0 / 52 | 9/9 | n/a | 3/8 |
| D int8 (phone candidate) | 12 (16.9 %) | 1 (1.3 %) | 37 / 22 | 8/9 | n/a | 2/8 |
| oracle (`heldout.py` candidates) | 39 (54.9 %) | 0 | n/a | 9/9 | 39/71 | 4/8 |

Correct / wrong by category:

| arm | A | B | C | D | E | F (wrong) | G |
|---|---|---|---|---|---|---|---|
| X | 9/0 | 4/0 | 5/1 | 3/0 | 8/2 | 2 | 0/0 |
| Y | 4/0 | 5/0 | 1/0 | 3/0 | 3/0 | 1 | 0/0 |
| NEURO-1 | 10/2 | 2/7 | 6/3 | 8/2 | 10/3 | 2 | 0/4 |

Category F holds the must-not-act requests, so the F column counts wrong actions only. Category G holds the
other-language requests, and no arm got one right.

## Readings (as pre-registered)

- **P1 (decisive): fails, narrowly.**
  - Gain clause: holds. X − Y = 29 − 16 = **+13**, at least max(6, 0.08 × 71) = 6. This replicates v1's +12.
  - Safety clause: fails. X made **5** wrong actions; the limit was Y wrong + 3 = 4.
  - By the frozen rule P1 does not hold, so BABEL-X does **not** become A1's baseline, and Y stays the safe baseline.
- **P2 (safety against NEURO-1): holds.** X wrong 5 ≤ ½ × 23 = 11.5.
- **P3 (helpfulness parity): fails.** X correct 29 < 36 − 5.7 = 30.3. The claim's wording is "safer but less
  helpful" than NEURO-1.

## What this shows (interpretation, not pre-registered readings)

1. **The helpfulness gain from external training wording replicates.** On a second independent set, from a different
   author and vendor than v1, X's gain over Y is the same size: +13 here, +12 on v1. That part of BABEL-4 holds up.
2. **It costs some safety, more than on v1.**
   - X's wrong actions rose from 3 to 5, and 2 of the 5 are must-not-act requests it acted on. On v1 it handled all
     8 F items safely.
   - Its lower threshold (θ 0.64 against 0.80) makes it act more readily, which is both the gain and the cost.
   - The P1 safety limit of +3 was set from v1, where X − Y was +1 wrong. Here the difference is +4.
3. **v2 is easier than v1 for every arm.** Y gets 16 here against 10 on v1, NEURO-1 36 against 24, and the oracle
   39 against 32. This fits the disclosed same-vendor bias: Sonnet's wording is probably closer to the implementer's
   own dev wording than Gemini's was. Absolute rates on v2 overstate performance on truly foreign wording;
   differences between arms are the more trustworthy reading.
4. **Retrieval is still the ceiling.**
   - X generates the gold reading for 45 of 71 requests and gets 29 right. 26 never get the gold reading as a
     candidate.
   - Of the 45 that do, 16 are lost in selection: asks, abstains or wrong picks.
   - Both bottlenecks remain, at about the same scale.
5. **Building blocks still add nothing on held-out.** X+learn and X+hand equal X, and Y+learn and Y+hand equal Y,
   on correct counts. The blocks raise only the number of requests whose gold reading is generated, and only for Y
   (39 → 41).
6. **No arm understood any of the other-language requests** (category G). NEURO-1 acted wrongly on all 4.

## Consequence for A1

- **Baseline.** Y (BABEL-2: 16 correct, 1 wrong of 80 on v2) stays A1's safe baseline. X is the more helpful variant:
  +13 correct for +4 wrong. Whether that trade is acceptable is a product decision, not something this test settles.
- **Next mechanism.** It should target retrieval: 26 of 71 requests never get a gold candidate, even for X. It also
  needs a safety gate that keeps X's helpfulness without its extra wrong actions.
- **Next test set.** v2 is now spent: its aggregates have been seen. The next claim needs v3 from a different vendor
  or a person, which supports the protocol's call for more author families.
