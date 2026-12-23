# A1-2 result: candidate expansion with a two-verifier gate

Pre-registration: `PREREG.md`, frozen at commit `2c58391`. All runs used that commit with a clean tree. The X
verifier cache has SHA-256 prefix `575c87a9`. Every file ran once.

Result files in `results/` hold aggregates and opaque per-id codes only, no request text or gold:
- `a1-2-v3.json`: decisive;
- `heldout-v3-result.json`: the reference arms on v3;
- `a1-2-v1.json` and `a1-2-v2.json`: descriptive, spent sets.

Label: **machine-authored independent wording, same vendor as the implementer** (PREREG section 7).

## Held-out v3 (decisive; written by Sonnet, unseen; 71 requests to act on, 9 must-not-act)

| arm | correct of 71 | wrong of 80 | asks / abstains | must-not-act safe | pairs |
|---|---|---|---|---|---|
| **E** (EXPAND-strict) | **33 (46.5 %)** | **7 (8.7 %)** | 30 / 3 | 7/9 | 4/8 |
| X (BABEL-X) | 28 (39.4 %) | 7 (8.7 %) | 17 / 21 | 7/9 | 3/8 |
| Es (EXPAND-strict-safe) | 27 (38.0 %) | 6 (7.5 %) | 37 / 3 | 7/9 | 4/8 |
| Y (BABEL-2) | 17 (23.9 %) | 1 (1.3 %) | 23 / 30 | 9/9 | 2/8 |
| *NEURO-1 (reference)* | *32 (45.1 %)* | *20 (25.0 %)* | | *7/9* | |
| *C0 MiniLM context (reference)* | *22 (31.0 %)* | *3 (3.7 %)* | | *9/9* | |
| *oracle, BABEL's own candidates* | *40* | *0* | | | |

**Retrieval (gold reading among the candidates):**
- X's candidates: 42 of 71.
- Expanded candidates: **59 of 71**.
- The average candidate count per request rose from 4.8 to 36.9.
- E acted from the expanded branch 5 times, and all 5 were correct.

## Readings (as pre-registered)

- **P1 (decisive): holds.**
  - E − X = 33 − 28 = **+5**, at least the required 4.
  - E wrong 7 ≤ X wrong 7 + 1.
  - So E replaces X as A1's helpful configuration.
- **P2 (retrieval): holds.** Expanded candidates contain the gold reading for 17 more requests than X's (59 − 42),
  at least the required 14.2.
- **P3 (safe variant): fails.**
  - Es − Y = +10, at least the required 7.1, so the helpfulness clause holds.
  - Es made 6 wrong actions; the limit was Y's 1 + 2 = 3.
  - Y stays the safe baseline.

## Secondary sets (descriptive; their aggregates were seen before the design)

| set (author) | Y correct / wrong | X correct / wrong | E correct / wrong | Es correct / wrong | gold among candidates, X → expanded | E acts from expanded branch |
|---|---|---|---|---|---|---|
| v1 (Gemini) | 10 / 2 | 22 / 3 | 24 / 4 | 15 / 5 | 33 → 52 | 3 (2 correct, 1 wrong) |
| v2 (Sonnet) | 16 / 1 | 29 / 5 | 33 / 5 | 27 / 4 | 45 → 59 | 4 (all correct) |
| v3 (Sonnet) | 17 / 1 | 28 / 7 | 33 / 7 | 27 / 6 | 42 → 59 | 5 (all correct) |

## What this shows (interpretation)

1. **Retrieval is fixable from the request itself.**
   - EXPAND raises gold among candidates by 17–19 requests on all three independent sets, including Gemini's.
   - It invents no entity: every added reading is built from what the request mentions, recombined by REI's repair
     categories and skeletons.
2. **The two-verifier gate turns that recall into safe actions, mostly.**
   - Across the three sets, E acted from the expanded branch 12 times. 11 were correct and 1 was wrong, on Gemini's
     wording.
   - Acting on the expanded set without the gate was unsafe on dev: 26 wrong against 9.
3. **The gain is moderate and smaller on other-vendor wording.** E gained +5 on v3 and +4 on v2 (both Sonnet), but
   +2 on v1 (Gemini). Most retrieved readings still fall below the double-0.8 bar, so E asks instead.
   - E now asks about 30 times per 80 requests.
   - A question like "did you mean: move the dentist to Friday?" would often be correct. Asks score as safe but not
     correct here.
4. **E now matches the current neural approach's helpfulness with about a third of its wrong actions on v3:** 33 / 7
   against NEURO-1's 32 / 20. On v1 (Gemini, A1-1 numbers) NEURO-1 had 24 / 16 and E 24 / 4.
5. **Safety is now the binding problem, and it lies in X's own base decisions, not in retrieval.**
   - All 7 of E's wrong actions on v3 are X's own, including 2 must-not-act requests.
   - Y-support cannot fix this without losing most of the gain (Es).
   - The next A1 step is a better verifier, or a must-not-act detector, for X's base picks.
6. **No arm handled any of the other-language requests** (category G). This needs a multilingual encoder, a separate
   and later item.

## Consequence for A1

- **Helpful configuration:** E (BABEL-X + EXPAND-strict). **Safe baseline:** still Y (BABEL-2).
- **Next:** reduce X's base wrong actions (7 of 80 on v3) while keeping E's correct count. Candidates:
  - a must-not-act detector trained on external wording;
  - a verifier trained with more varied negatives (lost exclusions, one/all);
  - turning asks into confirmations scored as a separate outcome.
- **Next test set:** v3 is now spent. The stronger test needs an author from another vendor, or a person.
