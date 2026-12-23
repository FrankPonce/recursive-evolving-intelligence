# TEXTBOOK-2: taught knowledge, development evidence (F0-F7 are spent)

| arm | right / wrong | score | newly right | lost | p, one-sided sign test | families above 0 | F0 | F1 | F2 | F3 | F4 | F5 | F6 | F7 | uses a function | wall s | median wall s | units |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| BASE | 312 / 16 |   |   |   |   |   |   |   |   |   |   |   |   |   | 0 | 1315 | 1.13 | 9192 |
| PICK6 | 355 / 29 | +17 | 51 | 8 | 0.0000 | 6 of 8 | +5 | +1 | +1 | -1 | +1 | +10 | +2 | -2 | 184 | 3338 | 2.99 | 9603 |
| PLACEBO | 317 / 26 | -15 | 19 | 14 | 0.2434 | 2 of 8 | -2 | -5 | -1 | -3 | +1 | +3 | -4 | -4 | 76 | 3040 | 2.69 | 9741 |

PICK6 by halves: F0-F3 +6, F4-F7 +11. Families as units, exact sign-flip test, descriptive: p = 0.0977.

| PICK6 outside dev592 | newly right | lost | score | p that it does harm |
|---|---|---|---|---|
| dev83 | 5 | 2 | +1 | 0.9375 |
| sm55 | 0 | 1 | -1 | 0.5000 |
| F0-F7 | 51 | 8 | +17 | 1.0000 |
| together | 56 | 11 | +17 | 1.0000 |

| check | |
|---|---|
| BASE: a row for every task, no error | PASS |
| PICK6: a row for every task, no error | PASS |
| PLACEBO: a row for every task, no error | PASS |
| PICK6 repeated on a quarter of the tasks, reverse order, another hash seed: every row equal | PASS |
| BASE offered nothing, the other arms did | PASS |

**Verdict: PICK6: CONFIRMED. Score +17, p = 0.0000, PLACEBO -15. Candidate for the default; the sm55 note from TEXTBOOK-1 no longer blocks it.**
