# Correction to EDEN-0's RESULT.md (added 2026-12-22)

`RESULT.md` stays as written. Source: `docs/audit/2026-12-22-full-audit.md`, D15.

- **RULE-1, ACTIVE's median interactions to identify: 33, not 31.** `results/compare_rule1/compare.json` holds 33.0, and
  the median of its 12 values (14, 18, 22, 27, 29, 32, 34, 41, 49, 61, 61, 61) is 33. RANDOM's 61 is right.
- **The verdict does not change:** RULE-1 still passes.
- **The freeze order cannot be shown.** Rule, runner and results arrived in one commit (`21d269c`), so "frozen before
  results" rests on the author's statement alone. The same holds for EDEN-1's concept transfer (`d0b0464`) and EDEN-3D
  lesson 1 (`216dae3`).
