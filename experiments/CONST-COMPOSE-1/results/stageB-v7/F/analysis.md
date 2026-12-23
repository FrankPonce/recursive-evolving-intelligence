# MBX-S0 cascade: F

LABELLED DIAGNOSTIC; hidden validity primary; exams use the identical FIXED solver in every arm. Work units: 1e11 = one reference second.

## Coverage

- FIXED F0-F3_XYZW: sessions 8/8; learning solves logged 352 = expected 352
- FIXED F4-F7_XYZW: sessions 8/8; learning solves logged 352 = expected 352
- B1 F0-F3_XYZW: sessions 8/8; learning solves logged 352 = expected 352
- B1 F4-F7_XYZW: sessions 8/8; learning solves logged 352 = expected 352
- K-A F0-F3_XYZW: sessions 8/8; learning solves logged 352 = expected 352
- K-A F4-F7_XYZW: sessions 8/8; learning solves logged 352 = expected 352
- K-SB F0-F3_XYZW: sessions 8/8; learning solves logged 352 = expected 352
- K-SB F4-F7_XYZW: sessions 8/8; learning solves logged 352 = expected 352
- K-SC F0-F3_XYZW: sessions 8/8; learning solves logged 352 = expected 352
- K-SC F4-F7_XYZW: sessions 8/8; learning solves logged 352 = expected 352
- K-SABC F0-F3_XYZW: sessions 8/8; learning solves logged 352 = expected 352
- K-SABC F4-F7_XYZW: sessions 8/8; learning solves logged 352 = expected 352
- B1+K-SABC F0-F3_XYZW: sessions 8/8; learning solves logged 352 = expected 352
- B1+K-SABC F4-F7_XYZW: sessions 8/8; learning solves logged 352 = expected 352

## Totals by arm

| arm | learn fit (hidden) | learn wrong gen. | cold L1-L3 | eval L3 | controls | exam wrong gen. | library acquired | memories acquired | max depth | successful reuse: direct / transitive / memory | unsuccessful reuse (visible fit, hidden wrong) | learn units realized | learn allowance (nominal) | learn CPU s | ORACLE: branch / rerun units | orchestration wall s | non-FIXED choices / all-failed / contaminated / rerun mismatches | induced solves (hidden-valid) / later hidden-valid reuse of induced knowledge |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| FIXED | 190 (176) | 14 | 13 | 1 | 72 | 8 | 105 | 124 | 2 | 7 / 0 / 44 | 7 | 5368 | 7040 | 1272 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| B1 | 193 (178) | 15 | 15 | 4 | 75 | 12 | 101 | 125 | 2 | 10 / 0 / 43 | 9 | 4814 | 7040 | 1434 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| K-A | 191 (177) | 14 | 14 | 1 | 72 | 8 | 106 | 125 | 2 | 7 / 0 / 44 | 7 | 5352 | 7040 | 1393 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| K-SB | 196 (182) | 14 | 17 | 1 | 73 | 7 | 117 | 130 | 3 | 12 / 2 / 44 | 3 | 5254 | 7040 | 1072 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| K-SC | 209 (199) | 10 | 17 | 1 | 76 | 7 | 120 | 143 | 3 | 10 / 2 / 52 | 6 | 5176 | 7040 | 1262 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| K-SABC | 208 (199) | 9 | 17 | 1 | 76 | 7 | 119 | 132 | 3 | 10 / 2 / 52 | 5 | 5179 | 7040 | 1197 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| B1+K-SABC | 206 (195) | 11 | 18 | 4 | 79 | 11 | 116 | 129 | 3 | 8 / 2 / 45 | 8 | 4664 | 7040 | 1278 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |

## Per stream

| stream | arm | learn fit (hidden) | learn wrong gen. | cold L1-L3 | eval L3 | controls | exam wrong gen. | library acquired | memories acquired | max depth | successful reuse: direct / transitive / memory | unsuccessful reuse (visible fit, hidden wrong) | learn units realized | learn allowance (nominal) | learn CPU s | ORACLE: branch / rerun units | orchestration wall s | non-FIXED choices / all-failed / contaminated / rerun mismatches | induced solves (hidden-valid) / later hidden-valid reuse of induced knowledge |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| F0-F3_XYZW | FIXED | 101 (93) | 8 | 8 | 0 | 43 | 7 | 58 | 69 | 2 | 3 / 0 / 24 | 6 | 2647 | 3520 | 598 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| F4-F7_XYZW | FIXED | 89 (83) | 6 | 5 | 1 | 29 | 1 | 47 | 55 | 2 | 4 / 0 / 20 | 1 | 2721 | 3520 | 674 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| F0-F3_XYZW | B1 | 100 (93) | 7 | 7 | 0 | 43 | 6 | 54 | 68 | 2 | 5 / 0 / 20 | 4 | 2379 | 3520 | 695 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| F4-F7_XYZW | B1 | 93 (85) | 8 | 8 | 4 | 32 | 6 | 47 | 57 | 2 | 5 / 0 / 23 | 5 | 2435 | 3520 | 740 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| F0-F3_XYZW | K-A | 101 (93) | 8 | 8 | 0 | 43 | 7 | 58 | 69 | 2 | 3 / 0 / 24 | 6 | 2644 | 3520 | 684 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| F4-F7_XYZW | K-A | 90 (84) | 6 | 6 | 1 | 29 | 1 | 48 | 56 | 2 | 4 / 0 / 20 | 1 | 2708 | 3520 | 708 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| F0-F3_XYZW | K-SB | 108 (100) | 8 | 12 | 0 | 43 | 6 | 63 | 75 | 3 | 8 / 2 / 28 | 3 | 2543 | 3520 | 404 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| F4-F7_XYZW | K-SB | 88 (82) | 6 | 5 | 1 | 30 | 1 | 54 | 55 | 2 | 4 / 0 / 16 | 0 | 2711 | 3520 | 668 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| F0-F3_XYZW | K-SC | 115 (109) | 6 | 11 | 0 | 43 | 6 | 67 | 82 | 3 | 6 / 2 / 28 | 5 | 2496 | 3520 | 594 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| F4-F7_XYZW | K-SC | 94 (90) | 4 | 6 | 1 | 33 | 1 | 53 | 61 | 2 | 4 / 0 / 24 | 1 | 2679 | 3520 | 668 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| F0-F3_XYZW | K-SABC | 114 (109) | 5 | 11 | 0 | 43 | 6 | 66 | 73 | 3 | 6 / 2 / 28 | 4 | 2503 | 3520 | 634 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| F4-F7_XYZW | K-SABC | 94 (90) | 4 | 6 | 1 | 33 | 1 | 53 | 59 | 2 | 4 / 0 / 24 | 1 | 2676 | 3520 | 563 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| F0-F3_XYZW | B1+K-SABC | 110 (105) | 5 | 10 | 0 | 44 | 5 | 63 | 70 | 3 | 4 / 2 / 23 | 3 | 2265 | 3520 | 650 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| F4-F7_XYZW | B1+K-SABC | 96 (90) | 6 | 8 | 4 | 35 | 6 | 53 | 59 | 2 | 4 / 0 / 22 | 5 | 2399 | 3520 | 628 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |

## Per family

| family | arm | learn fit (hidden) | learn wrong gen. | cold L1-L3 | eval L3 | controls | exam wrong gen. | library acquired | memories acquired | max depth | successful reuse: direct / transitive / memory | unsuccessful reuse (visible fit, hidden wrong) | learn units realized | learn allowance (nominal) | learn CPU s | ORACLE: branch / rerun units | orchestration wall s | non-FIXED choices / all-failed / contaminated / rerun mismatches | induced solves (hidden-valid) / later hidden-valid reuse of induced knowledge |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| F0 | FIXED | 28 (26) | 2 | 2 | 0 | 10 | 1 | 22 | 25 | 2 | 0 / 0 / 3 | 2 | 656 | 880 | 150 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| F1 | FIXED | 24 (23) | 1 | 3 | 0 | 14 | 1 | 8 | 14 | 2 | 2 / 0 / 9 | 1 | 671 | 880 | 172 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| F2 | FIXED | 22 (19) | 3 | 2 | 0 | 8 | 2 | 12 | 12 | 2 | 1 / 0 / 5 | 3 | 677 | 880 | 136 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| F3 | FIXED | 27 (25) | 2 | 1 | 0 | 11 | 3 | 16 | 18 | 2 | 0 / 0 / 7 | 0 | 643 | 880 | 140 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| F4 | FIXED | 20 (19) | 1 | 1 | 0 | 7 | 0 | 11 | 19 | 2 | 0 / 0 / 3 | 0 | 696 | 880 | 157 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| F5 | FIXED | 18 (17) | 1 | 0 | 0 | 4 | 0 | 12 | 10 | 2 | 0 / 0 / 3 | 0 | 718 | 880 | 191 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| F6 | FIXED | 21 (21) | 0 | 1 | 0 | 9 | 0 | 7 | 8 | 2 | 2 / 0 / 6 | 0 | 687 | 880 | 177 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| F7 | FIXED | 30 (26) | 4 | 3 | 1 | 9 | 1 | 17 | 18 | 2 | 2 / 0 / 8 | 1 | 620 | 880 | 151 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| F0 | B1 | 28 (26) | 2 | 3 | 0 | 9 | 1 | 20 | 25 | 2 | 0 / 0 / 5 | 2 | 591 | 880 | 184 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| F1 | B1 | 22 (21) | 1 | 3 | 0 | 13 | 1 | 6 | 12 | 2 | 2 / 0 / 6 | 1 | 619 | 880 | 198 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| F2 | B1 | 22 (20) | 2 | 0 | 0 | 10 | 1 | 11 | 12 | 2 | 3 / 0 / 4 | 1 | 605 | 880 | 159 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| F3 | B1 | 28 (26) | 2 | 1 | 0 | 11 | 3 | 17 | 19 | 2 | 0 / 0 / 5 | 0 | 565 | 880 | 154 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| F4 | B1 | 21 (20) | 1 | 2 | 0 | 8 | 0 | 10 | 20 | 2 | 0 / 0 / 5 | 0 | 592 | 880 | 165 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| F5 | B1 | 18 (17) | 1 | 0 | 0 | 4 | 1 | 11 | 10 | 2 | 0 / 0 / 4 | 0 | 654 | 880 | 212 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| F6 | B1 | 23 (21) | 2 | 1 | 0 | 11 | 1 | 7 | 8 | 2 | 2 / 0 / 6 | 2 | 625 | 880 | 199 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| F7 | B1 | 31 (27) | 4 | 5 | 4 | 9 | 4 | 19 | 19 | 2 | 3 / 0 / 8 | 3 | 563 | 880 | 164 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| F0 | K-A | 28 (26) | 2 | 2 | 0 | 10 | 1 | 22 | 25 | 2 | 0 / 0 / 3 | 2 | 653 | 880 | 162 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| F1 | K-A | 24 (23) | 1 | 3 | 0 | 14 | 1 | 8 | 14 | 2 | 2 / 0 / 9 | 1 | 671 | 880 | 185 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| F2 | K-A | 22 (19) | 3 | 2 | 0 | 8 | 2 | 12 | 12 | 2 | 1 / 0 / 5 | 3 | 677 | 880 | 188 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| F3 | K-A | 27 (25) | 2 | 1 | 0 | 11 | 3 | 16 | 18 | 2 | 0 / 0 / 7 | 0 | 643 | 880 | 149 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| F4 | K-A | 21 (20) | 1 | 2 | 0 | 7 | 0 | 12 | 20 | 2 | 0 / 0 / 3 | 0 | 685 | 880 | 166 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| F5 | K-A | 18 (17) | 1 | 0 | 0 | 4 | 0 | 12 | 10 | 2 | 0 / 0 / 3 | 0 | 717 | 880 | 198 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| F6 | K-A | 21 (21) | 0 | 1 | 0 | 9 | 0 | 7 | 8 | 2 | 2 / 0 / 6 | 0 | 687 | 880 | 191 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| F7 | K-A | 30 (26) | 4 | 3 | 1 | 9 | 1 | 17 | 18 | 2 | 2 / 0 / 8 | 1 | 619 | 880 | 153 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| F0 | K-SB | 27 (26) | 1 | 3 | 0 | 10 | 0 | 24 | 24 | 3 | 2 / 0 / 5 | 0 | 644 | 880 | 99 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| F1 | K-SB | 30 (28) | 2 | 5 | 0 | 16 | 0 | 11 | 20 | 3 | 3 / 2 / 12 | 0 | 608 | 880 | 95 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| F2 | K-SB | 23 (21) | 2 | 2 | 0 | 7 | 3 | 11 | 12 | 3 | 1 / 0 / 5 | 2 | 667 | 880 | 102 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| F3 | K-SB | 28 (25) | 3 | 2 | 0 | 10 | 3 | 17 | 19 | 3 | 2 / 0 / 6 | 1 | 623 | 880 | 109 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| F4 | K-SB | 18 (18) | 0 | 1 | 0 | 8 | 0 | 15 | 17 | 2 | 0 / 0 / 3 | 0 | 710 | 880 | 171 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| F5 | K-SB | 19 (18) | 1 | 0 | 0 | 5 | 0 | 12 | 11 | 2 | 0 / 0 / 4 | 0 | 708 | 880 | 194 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| F6 | K-SB | 22 (22) | 0 | 1 | 0 | 9 | 0 | 8 | 9 | 2 | 3 / 0 / 5 | 0 | 683 | 880 | 147 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| F7 | K-SB | 29 (24) | 5 | 3 | 1 | 8 | 1 | 19 | 18 | 2 | 1 / 0 / 4 | 0 | 610 | 880 | 155 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| F0 | K-SC | 29 (27) | 2 | 3 | 0 | 10 | 1 | 23 | 26 | 3 | 0 / 0 / 4 | 2 | 642 | 880 | 153 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| F1 | K-SC | 32 (32) | 0 | 4 | 0 | 14 | 0 | 12 | 21 | 3 | 4 / 2 / 10 | 0 | 600 | 880 | 133 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| F2 | K-SC | 25 (23) | 2 | 2 | 0 | 8 | 2 | 12 | 14 | 3 | 1 / 0 / 8 | 3 | 642 | 880 | 143 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| F3 | K-SC | 29 (27) | 2 | 2 | 0 | 11 | 3 | 20 | 21 | 3 | 1 / 0 / 6 | 0 | 611 | 880 | 166 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| F4 | K-SC | 21 (21) | 0 | 2 | 0 | 7 | 0 | 11 | 20 | 2 | 0 / 0 / 5 | 0 | 684 | 880 | 158 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| F5 | K-SC | 20 (20) | 0 | 0 | 0 | 5 | 0 | 14 | 13 | 2 | 0 / 0 / 4 | 0 | 704 | 880 | 186 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| F6 | K-SC | 23 (23) | 0 | 1 | 0 | 11 | 0 | 10 | 10 | 2 | 2 / 0 / 8 | 0 | 674 | 880 | 174 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| F7 | K-SC | 30 (26) | 4 | 3 | 1 | 10 | 1 | 18 | 18 | 2 | 2 / 0 / 7 | 1 | 617 | 880 | 151 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| F0 | K-SABC | 29 (27) | 2 | 3 | 0 | 10 | 1 | 23 | 25 | 3 | 0 / 0 / 4 | 2 | 640 | 880 | 161 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| F1 | K-SABC | 32 (32) | 0 | 4 | 0 | 14 | 0 | 12 | 19 | 3 | 4 / 2 / 10 | 0 | 600 | 880 | 145 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| F2 | K-SABC | 24 (23) | 1 | 2 | 0 | 8 | 2 | 12 | 11 | 3 | 1 / 0 / 8 | 2 | 652 | 880 | 155 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| F3 | K-SABC | 29 (27) | 2 | 2 | 0 | 11 | 3 | 19 | 18 | 3 | 1 / 0 / 6 | 0 | 611 | 880 | 173 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| F4 | K-SABC | 21 (21) | 0 | 2 | 0 | 7 | 0 | 11 | 18 | 2 | 0 / 0 / 5 | 0 | 681 | 880 | 139 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| F5 | K-SABC | 20 (20) | 0 | 0 | 0 | 5 | 0 | 14 | 13 | 2 | 0 / 0 / 4 | 0 | 704 | 880 | 155 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| F6 | K-SABC | 23 (23) | 0 | 1 | 0 | 11 | 0 | 10 | 10 | 2 | 2 / 0 / 8 | 0 | 674 | 880 | 148 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| F7 | K-SABC | 30 (26) | 4 | 3 | 1 | 10 | 1 | 18 | 18 | 2 | 2 / 0 / 7 | 1 | 617 | 880 | 122 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| F0 | B1+K-SABC | 29 (27) | 2 | 3 | 0 | 9 | 1 | 21 | 24 | 3 | 0 / 0 / 5 | 2 | 568 | 880 | 186 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| F1 | B1+K-SABC | 30 (30) | 0 | 5 | 0 | 13 | 0 | 10 | 17 | 3 | 2 / 2 / 9 | 0 | 554 | 880 | 143 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| F2 | B1+K-SABC | 22 (21) | 1 | 0 | 0 | 10 | 1 | 12 | 11 | 3 | 1 / 0 / 4 | 1 | 599 | 880 | 160 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| F3 | B1+K-SABC | 29 (27) | 2 | 2 | 0 | 12 | 3 | 20 | 18 | 3 | 1 / 0 / 5 | 0 | 543 | 880 | 161 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| F4 | B1+K-SABC | 21 (21) | 0 | 2 | 0 | 8 | 0 | 10 | 18 | 2 | 0 / 0 / 5 | 0 | 583 | 880 | 108 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| F5 | B1+K-SABC | 19 (19) | 0 | 0 | 0 | 5 | 1 | 13 | 12 | 2 | 0 / 0 / 4 | 0 | 641 | 880 | 180 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| F6 | B1+K-SABC | 25 (23) | 2 | 1 | 0 | 12 | 1 | 10 | 10 | 2 | 2 / 0 / 7 | 2 | 615 | 880 | 169 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| F7 | B1+K-SABC | 31 (27) | 4 | 5 | 4 | 10 | 4 | 20 | 19 | 2 | 2 / 0 / 6 | 3 | 561 | 880 | 171 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |

DECOMPL - FIXED = what the strongest fixed schedule buys during learning; ORACLE - DECOMPL = what per-task schedule choice adds beyond it (the margin a learned S1 controller could at most capture, before its own costs).

Readings (S0 section 4.2): ORACLE - FIXED = total cascade headroom (choice + up to 7 allowances per learning task); ORACLE - FIXEDM = the part due to CHOOSING schedules at an equal ALLOWANCE (FIXEDM may spend less: compare realized units); ORACLE - FIXED7 = the same at the equal nominal maximum; FIXED7 - FIXED = what extra computation alone buys during learning. Only hidden-valid results count as capability; reuse by hidden-invalid programs is reported separately.
