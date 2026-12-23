# A1-3 result: more external training wording (X2) under EXPAND-strict

Pre-registration: `PREREG.md`, frozen at commit `e154441`. Every run used that commit with a clean tree, and each
file ran once. Result files in `results/` hold aggregates and opaque per-id codes only:
- `a1-3-v4.json`: decisive;
- `a1-3-v1.json`: the pre-registered other-vendor check;
- `heldout-v4-result.json`: the reference arms.

Label: **machine-authored independent wording, same vendor as the implementer** (v4), and **other-vendor but spent**
(v1).

## Numbers

| arm | v4 (fresh, Sonnet; 70 to act on) correct / wrong | v1 (Gemini, spent; 71 to act on) correct / wrong |
|---|---|---|
| **E2** (EXPAND-strict on X2) | 28 / 4 | **28 / 1** |
| E (A1-2) | 27 / 3 | 24 / 4 |
| X2 | 25 / 4 | 26 / 1 |
| X | 20 / 2 | 22 / 3 |
| Y (BABEL-2) | 15 / 2 | 10 / 2 |
| *NEURO-1 (reference)* | *28 / 18* | *24 / 16 (A1-1)* |
| *C0 (reference)* | *21 / 9* | |
| *oracle, BABEL's own candidates* | *33* | |

- Every arm handled every must-not-act request safely: v4 10/10, v1 9/9.
- **Gold among candidates on v4:**
  - X 32 → expanded 51;
  - X2 35 → expanded 52.
- **Gold among candidates on v1:**
  - X 33 → expanded 52;
  - X2 39 → expanded 52.

## Readings (as pre-registered)

- **P1 (decisive, v4): fails.**
  - E2 − E = **+1**, below the required 3.
  - The wrong-action clause holds: 4 ≤ 3 + 1.
- **P2 (other vendor, v1): holds.** E2 has 28 correct (at least 24 − 1 required) and 1 wrong (at most 4 + 1).
- **Decision as written:** the dev gain did not transfer to fresh v4. **E stays A1's helpful configuration.**
  Cutting X's own wrong actions remains open and needs a new verifier objective.

## What this shows (interpretation)

1. **The Sonnet training wording did not help on fresh Sonnet wording, but did help on Gemini's.**
   - On v4, E2 gains +1 with +1 wrong.
   - On v1, E2 has +4 correct and **3 fewer** wrong, and X2 has +4 correct and 2 fewer wrong.

   That is the opposite of the vendor-style confound the PREREG worried about. v1 is spent, though, and differences of
   3-4 on about 70 requests are within noise: the Wilson intervals overlap widely. The honest reading: **no
   demonstrated effect of the extra wording; a possible safety benefit on other-vendor wording that needs a fresh
   other-vendor set to test.**
2. **A1-2's EXPAND-strict replicates on a second fresh set.** This is descriptive: v4 was not A1-2's decisive set.
   - On v4, E beats X by +7 correct (27 against 20) with +1 wrong action. A1-2's own P1 thresholds would hold:
     at least +4 correct, at most +1 wrong.
   - Retrieval rises from 32 to 51.
   - Across v1-v4, E's gain over X is +2, +4, +5 and +7, and E adds at most 1 wrong action on each set.
3. **E is as helpful as NEURO-1 on v4 with a sixth of its wrong actions:** 27 / 3 against 28 / 18. On v3 it was
   33 / 7 against 32 / 20.
4. **v4 was harder for every arm than v2 and v3.** Y and X got fewer correct, and the oracle reached 33 against 40 on
   v3. Wording difficulty varies a lot between sets by the same author. That is one more reason to read differences
   of a few requests as noise.
5. **Gates and verifier scores cannot separate X's remaining wrong actions from its correct ones** (development
   record in PREREG section 5). Safety improvements need a different verifier objective, for example training on
   near-miss negatives, or a separate must-not-act model, and a larger independent set to measure them.

## Where A1 stands after three experiments

- **Grounding configuration:** E (BABEL-X + EXPAND-strict).
- **E against X on four independent sets:** +2 to +7 correct with at most +1 wrong action.
- **E against NEURO-1:** about as helpful, with a third to a sixth of its wrong actions.
- **The safe baseline** remains Y (BABEL-2), with 1-2 wrong actions per 80.
- **Open:**
  1. X's own wrong actions, 3-7 per 80;
  2. other-language requests (0 understood);
  3. test sets from other vendors or people, because three of the four are Sonnet-written.
