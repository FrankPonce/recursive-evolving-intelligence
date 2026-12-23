| arm | B hidden-valid | B 2nd half | B-frozen | units / B solve | controls | learning fits | retries | library end | wrong gen. |
|---|---|---|---|---|---|---|---|---|---|
| N | 8 / 477 | 2 | 5 | 57058381641176 | 59 | 271 | 0 | 32 | 8 |
| C0 | 107 / 477 | 43 | 85 | 3690557693718 | 54 | 332 | 0 | 449 | 14 |
| C0R | 112 / 477 | 44 | 93 | 3488997773485 | 53 | 332 | 186 | 471 | 17 |
| C1 | 86 / 477 | 30 | 63 | 4758352861072 | 58 | 272 | 0 | 357 | 17 |
| C2a | 94 / 477 | 32 | 70 | 4235800438036 | 55 | 283 | 0 | 374 | 18 |
| C2b | 88 / 477 | 31 | 65 | 4615789407479 | 54 | 304 | 0 | 386 | 17 |
| C2c | 108 / 477 | 42 | 80 | 3650072217372 | 53 | 299 | 0 | 418 | 16 |
| C3 | 83 / 477 | 30 | 60 | 4946125170391 | 56 | 284 | 0 | 369 | 16 |

```
{
 "decision rules": {
  "R0 (C0 - N >= +10 and family-level permutation p <= 0.05)": {
   "C0 - N": 99,
   "permutation p": 6e-05,
   "family level": {
    "families": 16,
    "per-family differences": [
     12,
     4,
     9,
     0,
     1,
     0,
     2,
     2,
     12,
     8,
     2,
     4,
     8,
     4,
     17,
     14
    ],
    "total": 99,
    "families + / 0 / -": [
     14,
     2,
     0
    ],
    "permutation p (primary, one-sided)": 6e-05,
    "family sign test p": 6e-05,
    "Wilcoxon p": 6e-05,
    "bootstrap 95% CI of total": [
     60,
     141
    ],
    "leave-one-family-out total min / max": [
     82,
     99
    ],
    "leave-one-family-out max p": 0.00012,
    "decision holds in every leave-one-out": true
   },
   "excluded families": [],
   "inconclusive": false,
   "pass": true,
   "B-frozen (secondary)": {
    "families": 16,
    "per-family differences": [
     11,
     4,
     8,
     0,
     1,
     0,
     2,
     2,
     9,
     7,
     2,
     3,
     6,
     3,
     11,
     11
    ],
    "total": 80,
    "families + / 0 / -": [
     14,
     2,
     0
    ],
    "permutation p (primary, one-sided)": 6e-05,
    "family sign test p": 6e-05,
    "Wilcoxon p": 6e-05,
    "bootstrap 95% CI of total": [
     50,
     111
    ],
    "leave-one-family-out total min / max": [
     69,
     80
    ],
    "leave-one-family-out max p": 0.00012,
    "decision holds in every leave-one-out": true
   }
  },
  "R1 order sensitivity": {
   "RS (C2 spread)": 20,
   "X - C0": {
    "C1": -21,
    "C3": -24,
    "C2a": -13,
    "C2b": -19,
    "C2c": 1
   },
   "C0R - C0": 5,
   "order-insensitive": false,
   "family-level permutation p (descriptive)": {
    "C1": 0.93671,
    "C3": 0.99121,
    "C2a": 0.90576,
    "C2b": 0.93262,
    "C2c": 0.5,
    "C0R": 0.5
   },
   "phase 2 (C4, C5)": "build and run"
  },
  "consolidation guard (<= 1.25 x C0)": {
   "C0": true,
   "C0R": true,
   "C1": true,
   "C2a": true,
   "C2b": true,
   "C2c": true,
   "C3": true
  }
 },
 "integrity": {
  "stream errors": 0,
  "exam state changes": 0,
  "solve errors": 0,
  "over-allowance accepts": 0,
  "learning work above W_L": 0,
  "native fallbacks (streams)": 0,
  "determinism pairs": 16,
  "differing determinism pairs": 0,
  "all zero": true
 }
}
```
