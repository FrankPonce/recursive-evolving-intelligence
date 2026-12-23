# TEXTBOOK-3: taught knowledge, development evidence

## 724 development tasks

| arm | right / wrong | uses a function: right / wrong | median wall s | wall s | units, s |
|---|---|---|---|---|---|
| BASE | 259 / 10 | 0 / 0 | 0.62 | 482 | 5218 |
| PICK6 | 302 / 13 | 137 / 6 | 1.59 | 1118 | 5434 |
| LAST | 282 / 10 | 23 / 0 | 0.91 | 608 | 5577 |

| comparison | score | newly right | no longer right | more wrong | p, one-sided sign test |
|---|---|---|---|---|---|
| PICK6 against BASE | +37 | 52 | 9 | +3 | 0.0000 |
| LAST against BASE | +23 | 23 | 0 | +0 | 0.0000 |
| LAST against PICK6 | -14 | 9 | 29 | -3 | 0.9998 |

BASE answers LAST lost: 0.

Answers with a textbook function where BASE has none, right / wrong. Exploratory: no guard is chosen here.

| property | PICK6 | LAST |
|---|---|---|
| behaviors among the fits: not checked | 5 / 0 | 23 / 0 |
| behaviors among the fits: one | 43 / 1 | - |
| behaviors among the fits: several | 4 / 0 | - |
| cases above 7 | 52 / 0 | 23 / 0 |
| cases up to 3 | 0 / 1 | - |
| distinct_outputs above 5 | 52 / 0 | 23 / 0 |
| distinct_outputs up to 3 | 0 / 1 | - |
| fixed k: no | 21 / 1 | 11 / 0 |
| fixed k: yes | 31 / 0 | 12 / 0 |
| functions above 1 | 19 / 1 | 8 / 0 |
| functions up to 1 | 33 / 0 | 15 / 0 |
| picker rank 1 | 42 / 0 | 19 / 0 |
| picker rank 2 to 6 | 10 / 1 | 4 / 0 |
| size above 6 | 15 / 1 | - |
| size up to 4 | 27 / 0 | 23 / 0 |
| size up to 6 | 10 / 0 | - |
| stage: bidir | 0 / 1 | - |
| stage: compose1 | 38 / 0 | - |
| stage: conceptgraph-v1 | 1 / 0 | - |
| stage: const1 | 6 / 0 | - |
| stage: decompose-v1 | 1 / 0 | - |
| stage: deduce | 2 / 0 | - |
| stage: macfac-v1 | 4 / 0 | - |
| stage: textbook | - | 23 / 0 |
| values shown per program node: 3 to 8 | 21 / 0 | 3 / 0 |
| values shown per program node: 8 or more | 26 / 0 | 20 / 0 |
| values shown per program node: under 3 | 5 / 1 | - |
| work used: more | 52 / 0 | 23 / 0 |
| work used: up to 4 s | 0 / 1 | - |

## F0-F7, reused

| arm | right / wrong | uses a function: right / wrong | median wall s | wall s | units, s |
|---|---|---|---|---|---|
| BASE | 312 / 16 | 0 / 0 | 0.64 | 845 | 9192 |
| PICK6 | 355 / 29 | 184 / 20 | 1.70 | 1956 | 9603 |
| LAST | 340 / 17 | 27 / 1 | 0.97 | 1064 | 9827 |

| comparison | score | newly right | no longer right | more wrong | p, one-sided sign test |
|---|---|---|---|---|---|
| PICK6 against BASE | +17 | 51 | 8 | +13 | 0.0000 |
| LAST against BASE | +26 | 28 | 0 | +1 | 0.0000 |
| LAST against PICK6 | +9 | 10 | 25 | -12 | 0.9970 |

BASE answers LAST lost: 0.

Answers with a textbook function where BASE has none, right / wrong. Exploratory: no guard is chosen here.

| property | PICK6 | LAST |
|---|---|---|
| behaviors among the fits: not checked | 4 / 0 | 27 / 1 |
| behaviors among the fits: one | 39 / 7 | - |
| behaviors among the fits: several | 8 / 4 | - |
| cases above 7 | 51 / 11 | 27 / 1 |
| distinct_outputs above 5 | 47 / 10 | 26 / 1 |
| distinct_outputs up to 5 | 4 / 1 | 1 / 0 |
| fixed k: no | 20 / 4 | 12 / 0 |
| fixed k: yes | 31 / 7 | 15 / 1 |
| functions above 1 | 15 / 8 | 6 / 1 |
| functions up to 1 | 36 / 3 | 21 / 0 |
| picker rank 1 | 47 / 9 | 23 / 1 |
| picker rank 2 to 6 | 4 / 2 | 4 / 0 |
| size above 6 | 16 / 9 | - |
| size up to 4 | 31 / 2 | 27 / 1 |
| size up to 6 | 4 / 0 | - |
| stage: bidir | 2 / 0 | - |
| stage: check of alternatives, bidir | 1 / 0 | - |
| stage: check of alternatives, decompose-v1 | 1 / 0 | - |
| stage: check of alternatives, deduce | 2 / 1 | - |
| stage: compose1 | 38 / 9 | - |
| stage: const1 | 5 / 1 | - |
| stage: decompose-v1 | 2 / 0 | - |
| stage: textbook | - | 27 / 1 |
| values shown per program node: 3 to 8 | 16 / 6 | 2 / 1 |
| values shown per program node: 8 or more | 30 / 1 | 25 / 0 |
| values shown per program node: under 3 | 5 / 4 | - |
| work used: more | 49 / 11 | 27 / 1 |
| work used: up to 4 s | 2 / 0 | - |

## Where the time goes: 121 of the 724 tasks, one run at a time, clocks inside

One call into Python and back: at most 1.18 microseconds.

| arm | wall s | over BASE | picker | functions | calls | hand-over, at most | everything else | functions and hand-over, share of the extra time |
|---|---|---|---|---|---|---|---|---|
| BASE | 52.8 | | | | | | | |
| PICK6 | 118.7 | +65.9 | 14.6 | 13.3 | 5567605 | 6.5 | 31.4 | 30% |
| LAST | 64.3 | +11.5 | 9.0 | 0.5 | 230841 | 0.3 | 1.7 | 7% |

| check | |
|---|---|
| 724 development tasks, BASE: a row for every task, no error | PASS |
| 724 development tasks, PICK6: a row for every task, no error | PASS |
| 724 development tasks, LAST: a row for every task, no error | PASS |
| 724 development tasks: where the textbook had no turn, every row of LAST equals BASE's; where it had one, BASE has no answer or a late one | PASS |
| 724 development tasks: LAST repeated on part of the tasks, reverse order, another hash seed: every row equal | PASS |
| F0-F7, reused, BASE: a row for every task, no error | PASS |
| F0-F7, reused, PICK6: a row for every task, no error | PASS |
| F0-F7, reused, LAST: a row for every task, no error | PASS |
| F0-F7, reused: where the textbook had no turn, every row of LAST equals BASE's; where it had one, BASE has no answer or a late one | PASS |
| F0-F7, reused: LAST repeated on part of the tasks, reverse order, another hash seed: every row equal | PASS |

**Verdict: PICK6 STAYS THE CANDIDATE: LAST is above BASE, not above PICK6: kept as the faster option. no warning from F. Operators in Rust: no, they and the hand-over are 7% of the extra time of LAST.**
