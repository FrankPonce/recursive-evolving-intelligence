# MBX-S0 cascade: dev

LABELLED DIAGNOSTIC; hidden validity primary; exams use the identical FIXED solver in every arm. Work units: 1e11 = one reference second.

## Coverage

- FIXED S0-S3_WXYZ: sessions 8/8; learning solves logged 352 = expected 352
- FIXED S0-S3_XYZW: sessions 8/8; learning solves logged 352 = expected 352
- FIXED S0-S3_YZWX: sessions 8/8; learning solves logged 352 = expected 352
- FIXED S0-S3_ZWXY: sessions 8/8; learning solves logged 352 = expected 352
- B1 S0-S3_WXYZ: sessions 8/8; learning solves logged 352 = expected 352
- B1 S0-S3_XYZW: sessions 8/8; learning solves logged 352 = expected 352
- B1 S0-S3_YZWX: sessions 8/8; learning solves logged 352 = expected 352
- B1 S0-S3_ZWXY: sessions 8/8; learning solves logged 352 = expected 352
- K-A S0-S3_WXYZ: sessions 8/8; learning solves logged 352 = expected 352
- K-A S0-S3_XYZW: sessions 8/8; learning solves logged 352 = expected 352
- K-A S0-S3_YZWX: sessions 8/8; learning solves logged 352 = expected 352
- K-A S0-S3_ZWXY: sessions 8/8; learning solves logged 352 = expected 352
- K-SB S0-S3_WXYZ: sessions 8/8; learning solves logged 352 = expected 352
- K-SB S0-S3_XYZW: sessions 8/8; learning solves logged 352 = expected 352
- K-SB S0-S3_YZWX: sessions 8/8; learning solves logged 352 = expected 352
- K-SB S0-S3_ZWXY: sessions 8/8; learning solves logged 352 = expected 352
- K-SC S0-S3_WXYZ: sessions 8/8; learning solves logged 352 = expected 352
- K-SC S0-S3_XYZW: sessions 8/8; learning solves logged 352 = expected 352
- K-SC S0-S3_YZWX: sessions 8/8; learning solves logged 352 = expected 352
- K-SC S0-S3_ZWXY: sessions 8/8; learning solves logged 352 = expected 352
- K-SABC S0-S3_WXYZ: sessions 8/8; learning solves logged 352 = expected 352
- K-SABC S0-S3_XYZW: sessions 8/8; learning solves logged 352 = expected 352
- K-SABC S0-S3_YZWX: sessions 8/8; learning solves logged 352 = expected 352
- K-SABC S0-S3_ZWXY: sessions 8/8; learning solves logged 352 = expected 352
- B1+K-SABC S0-S3_WXYZ: sessions 8/8; learning solves logged 352 = expected 352
- B1+K-SABC S0-S3_XYZW: sessions 8/8; learning solves logged 352 = expected 352
- B1+K-SABC S0-S3_YZWX: sessions 8/8; learning solves logged 352 = expected 352
- B1+K-SABC S0-S3_ZWXY: sessions 8/8; learning solves logged 352 = expected 352

## Totals by arm

| arm | learn fit (hidden) | learn wrong gen. | cold L1-L3 | eval L3 | controls | exam wrong gen. | library acquired | memories acquired | max depth | successful reuse: direct / transitive / memory | unsuccessful reuse (visible fit, hidden wrong) | learn units realized | learn allowance (nominal) | learn CPU s | ORACLE: branch / rerun units | orchestration wall s | non-FIXED choices / all-failed / contaminated / rerun mismatches | induced solves (hidden-valid) / later hidden-valid reuse of induced knowledge |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| FIXED | 428 (400) | 28 | 31 | 4 | 99 | 18 | 179 | 251 | 3 | 29 / 0 / 89 | 14 | 10368 | 14080 | 2161 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| B1 | 455 (429) | 26 | 58 | 15 | 119 | 13 | 170 | 263 | 2 | 29 / 0 / 150 | 11 | 9113 | 14080 | 2951 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| K-A | 468 (440) | 28 | 43 | 14 | 99 | 13 | 196 | 280 | 3 | 36 / 3 / 106 | 13 | 10014 | 14080 | 2673 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| K-SB | 439 (406) | 33 | 44 | 6 | 97 | 15 | 219 | 273 | 3 | 38 / 3 / 99 | 9 | 10077 | 14080 | 2088 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| K-SC | 446 (441) | 5 | 39 | 6 | 99 | 17 | 205 | 271 | 3 | 20 / 0 / 97 | 10 | 9962 | 14080 | 2197 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| K-SABC | 474 (468) | 6 | 48 | 15 | 97 | 10 | 206 | 276 | 3 | 29 / 0 / 109 | 7 | 9728 | 14080 | 2423 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| B1+K-SABC | 479 (475) | 4 | 60 | 12 | 100 | 12 | 192 | 268 | 2 | 24 / 0 / 149 | 8 | 8935 | 14080 | 2664 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |

## Per stream

| stream | arm | learn fit (hidden) | learn wrong gen. | cold L1-L3 | eval L3 | controls | exam wrong gen. | library acquired | memories acquired | max depth | successful reuse: direct / transitive / memory | unsuccessful reuse (visible fit, hidden wrong) | learn units realized | learn allowance (nominal) | learn CPU s | ORACLE: branch / rerun units | orchestration wall s | non-FIXED choices / all-failed / contaminated / rerun mismatches | induced solves (hidden-valid) / later hidden-valid reuse of induced knowledge |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S0-S3_WXYZ | FIXED | 110 (103) | 7 | 8 | 1 | 25 | 4 | 47 | 65 | 3 | 6 / 0 / 22 | 3 | 2574 | 3520 | 651 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| S0-S3_XYZW | FIXED | 108 (100) | 8 | 8 | 1 | 25 | 4 | 43 | 64 | 2 | 7 / 0 / 26 | 4 | 2586 | 3520 | 436 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| S0-S3_YZWX | FIXED | 104 (97) | 7 | 7 | 1 | 24 | 7 | 44 | 61 | 2 | 10 / 0 / 18 | 6 | 2612 | 3520 | 631 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| S0-S3_ZWXY | FIXED | 106 (100) | 6 | 8 | 1 | 25 | 3 | 45 | 61 | 3 | 6 / 0 / 23 | 1 | 2597 | 3520 | 443 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| S0-S3_WXYZ | B1 | 115 (109) | 6 | 16 | 4 | 30 | 3 | 43 | 66 | 2 | 5 / 0 / 39 | 2 | 2270 | 3520 | 740 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| S0-S3_XYZW | B1 | 113 (107) | 6 | 14 | 3 | 30 | 3 | 41 | 66 | 2 | 8 / 0 / 40 | 2 | 2298 | 3520 | 723 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| S0-S3_YZWX | B1 | 111 (103) | 8 | 12 | 4 | 29 | 5 | 42 | 64 | 2 | 11 / 0 / 30 | 6 | 2278 | 3520 | 742 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| S0-S3_ZWXY | B1 | 116 (110) | 6 | 16 | 4 | 30 | 2 | 44 | 67 | 2 | 5 / 0 / 41 | 1 | 2267 | 3520 | 745 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| S0-S3_WXYZ | K-A | 118 (111) | 7 | 11 | 4 | 25 | 3 | 49 | 70 | 2 | 7 / 1 / 27 | 3 | 2493 | 3520 | 663 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| S0-S3_XYZW | K-A | 116 (108) | 8 | 11 | 2 | 25 | 3 | 48 | 70 | 2 | 8 / 0 / 27 | 4 | 2516 | 3520 | 697 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| S0-S3_YZWX | K-A | 116 (109) | 7 | 10 | 4 | 24 | 5 | 49 | 70 | 2 | 14 / 1 / 24 | 5 | 2510 | 3520 | 679 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| S0-S3_ZWXY | K-A | 118 (112) | 6 | 11 | 4 | 25 | 2 | 50 | 70 | 3 | 7 / 1 / 28 | 1 | 2495 | 3520 | 633 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| S0-S3_WXYZ | K-SB | 112 (106) | 6 | 11 | 2 | 25 | 4 | 55 | 70 | 3 | 11 / 0 / 25 | 2 | 2508 | 3520 | 471 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| S0-S3_XYZW | K-SB | 110 (102) | 8 | 11 | 2 | 24 | 4 | 51 | 67 | 3 | 9 / 3 / 30 | 3 | 2517 | 3520 | 619 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| S0-S3_YZWX | K-SB | 108 (99) | 9 | 11 | 1 | 24 | 4 | 56 | 67 | 3 | 10 / 0 / 21 | 2 | 2527 | 3520 | 399 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| S0-S3_ZWXY | K-SB | 109 (99) | 10 | 11 | 1 | 24 | 3 | 57 | 69 | 3 | 8 / 0 / 23 | 2 | 2525 | 3520 | 599 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| S0-S3_WXYZ | K-SC | 115 (114) | 1 | 11 | 2 | 25 | 4 | 53 | 71 | 3 | 4 / 0 / 25 | 2 | 2461 | 3520 | 555 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| S0-S3_XYZW | K-SC | 110 (109) | 1 | 9 | 1 | 25 | 4 | 48 | 66 | 2 | 5 / 0 / 28 | 2 | 2508 | 3520 | 589 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| S0-S3_YZWX | K-SC | 106 (104) | 2 | 8 | 1 | 24 | 6 | 49 | 63 | 2 | 7 / 0 / 19 | 5 | 2530 | 3520 | 535 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| S0-S3_ZWXY | K-SC | 115 (114) | 1 | 11 | 2 | 25 | 3 | 55 | 71 | 3 | 4 / 0 / 25 | 1 | 2463 | 3520 | 518 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| S0-S3_WXYZ | K-SABC | 120 (117) | 3 | 12 | 4 | 24 | 3 | 51 | 70 | 2 | 5 / 0 / 27 | 3 | 2422 | 3520 | 605 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| S0-S3_XYZW | K-SABC | 117 (116) | 1 | 12 | 3 | 24 | 3 | 50 | 69 | 2 | 8 / 0 / 29 | 2 | 2447 | 3520 | 617 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| S0-S3_YZWX | K-SABC | 116 (115) | 1 | 12 | 4 | 24 | 2 | 51 | 66 | 2 | 11 / 0 / 26 | 1 | 2445 | 3520 | 603 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| S0-S3_ZWXY | K-SABC | 121 (120) | 1 | 12 | 4 | 25 | 2 | 54 | 71 | 3 | 5 / 0 / 27 | 1 | 2415 | 3520 | 597 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| S0-S3_WXYZ | B1+K-SABC | 121 (120) | 1 | 15 | 3 | 26 | 4 | 48 | 67 | 2 | 4 / 0 / 37 | 3 | 2214 | 3520 | 711 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| S0-S3_XYZW | B1+K-SABC | 118 (117) | 1 | 17 | 3 | 24 | 4 | 47 | 67 | 2 | 6 / 0 / 41 | 3 | 2264 | 3520 | 701 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| S0-S3_YZWX | B1+K-SABC | 118 (117) | 1 | 13 | 3 | 24 | 2 | 48 | 65 | 2 | 10 / 0 / 33 | 1 | 2230 | 3520 | 647 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| S0-S3_ZWXY | B1+K-SABC | 122 (121) | 1 | 15 | 3 | 26 | 2 | 49 | 69 | 2 | 4 / 0 / 38 | 1 | 2227 | 3520 | 604 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |

## Per family

| family | arm | learn fit (hidden) | learn wrong gen. | cold L1-L3 | eval L3 | controls | exam wrong gen. | library acquired | memories acquired | max depth | successful reuse: direct / transitive / memory | unsuccessful reuse (visible fit, hidden wrong) | learn units realized | learn allowance (nominal) | learn CPU s | ORACLE: branch / rerun units | orchestration wall s | non-FIXED choices / all-failed / contaminated / rerun mismatches | induced solves (hidden-valid) / later hidden-valid reuse of induced knowledge |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S0 | FIXED | 144 (135) | 9 | 23 | 4 | 4 | 9 | 69 | 103 | 3 | 12 / 0 / 41 | 2 | 2285 | 3520 | 491 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| S1 | FIXED | 86 (78) | 8 | 4 | 0 | 31 | 3 | 47 | 51 | 3 | 4 / 0 / 22 | 3 | 2761 | 3520 | 651 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| S2 | FIXED | 108 (101) | 7 | 4 | 0 | 32 | 6 | 25 | 49 | 3 | 7 / 0 / 15 | 9 | 2639 | 3520 | 555 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| S3 | FIXED | 90 (86) | 4 | 0 | 0 | 32 | 0 | 38 | 48 | 3 | 6 / 0 / 11 | 0 | 2683 | 3520 | 464 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| S0 | B1 | 161 (152) | 9 | 29 | 14 | 8 | 5 | 65 | 117 | 2 | 11 / 0 / 67 | 2 | 1918 | 3520 | 669 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| S1 | B1 | 90 (82) | 8 | 7 | 0 | 31 | 2 | 51 | 47 | 2 | 4 / 0 / 27 | 2 | 2440 | 3520 | 815 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| S2 | B1 | 101 (96) | 5 | 16 | 0 | 40 | 6 | 19 | 42 | 2 | 7 / 0 / 27 | 7 | 2418 | 3520 | 741 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| S3 | B1 | 103 (99) | 4 | 6 | 1 | 40 | 0 | 35 | 57 | 2 | 7 / 0 / 29 | 0 | 2338 | 3520 | 726 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| S0 | K-A | 171 (162) | 9 | 31 | 14 | 4 | 5 | 79 | 127 | 3 | 18 / 3 / 53 | 2 | 2073 | 3520 | 632 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| S1 | K-A | 90 (82) | 8 | 4 | 0 | 31 | 2 | 51 | 51 | 3 | 4 / 0 / 19 | 2 | 2715 | 3520 | 754 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| S2 | K-A | 108 (101) | 7 | 4 | 0 | 32 | 6 | 25 | 49 | 3 | 7 / 0 / 15 | 9 | 2635 | 3520 | 733 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| S3 | K-A | 99 (95) | 4 | 4 | 0 | 32 | 0 | 41 | 53 | 3 | 7 / 0 / 19 | 0 | 2591 | 3520 | 554 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| S0 | K-SB | 135 (127) | 8 | 24 | 2 | 4 | 8 | 64 | 95 | 3 | 11 / 0 / 40 | 0 | 2318 | 3520 | 485 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| S1 | K-SB | 86 (76) | 10 | 4 | 0 | 28 | 5 | 58 | 57 | 3 | 5 / 0 / 20 | 7 | 2722 | 3520 | 631 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| S2 | K-SB | 106 (96) | 10 | 8 | 0 | 36 | 2 | 40 | 49 | 3 | 12 / 0 / 19 | 2 | 2534 | 3520 | 517 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| S3 | K-SB | 112 (107) | 5 | 8 | 4 | 29 | 0 | 57 | 72 | 3 | 10 / 3 / 20 | 0 | 2502 | 3520 | 454 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| S0 | K-SC | 144 (139) | 5 | 23 | 4 | 4 | 9 | 61 | 99 | 3 | 8 / 0 / 37 | 2 | 2246 | 3520 | 534 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| S1 | K-SC | 90 (90) | 0 | 4 | 0 | 31 | 2 | 63 | 61 | 3 | 1 / 0 / 23 | 2 | 2669 | 3520 | 685 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| S2 | K-SC | 108 (108) | 0 | 8 | 0 | 32 | 6 | 34 | 49 | 3 | 3 / 0 / 20 | 6 | 2499 | 3520 | 452 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| S3 | K-SC | 104 (104) | 0 | 4 | 2 | 32 | 0 | 47 | 62 | 3 | 8 / 0 / 17 | 0 | 2549 | 3520 | 526 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| S0 | K-SABC | 172 (168) | 4 | 32 | 14 | 4 | 4 | 67 | 117 | 3 | 15 / 0 / 52 | 0 | 2027 | 3520 | 572 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| S1 | K-SABC | 94 (94) | 0 | 4 | 0 | 29 | 0 | 63 | 61 | 3 | 1 / 0 / 21 | 0 | 2627 | 3520 | 736 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| S2 | K-SABC | 105 (103) | 2 | 8 | 0 | 32 | 6 | 31 | 41 | 3 | 2 / 0 / 20 | 7 | 2529 | 3520 | 525 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| S3 | K-SABC | 103 (103) | 0 | 4 | 1 | 32 | 0 | 45 | 57 | 3 | 11 / 0 / 16 | 0 | 2545 | 3520 | 589 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| S0 | B1+K-SABC | 165 (161) | 4 | 31 | 11 | 8 | 4 | 61 | 108 | 2 | 11 / 0 / 67 | 0 | 1885 | 3520 | 623 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| S1 | B1+K-SABC | 102 (102) | 0 | 7 | 0 | 29 | 2 | 63 | 61 | 2 | 1 / 0 / 28 | 2 | 2357 | 3520 | 748 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| S2 | B1+K-SABC | 109 (109) | 0 | 16 | 0 | 32 | 6 | 29 | 42 | 2 | 6 / 0 / 32 | 6 | 2358 | 3520 | 614 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| S3 | B1+K-SABC | 103 (103) | 0 | 6 | 1 | 31 | 0 | 39 | 57 | 2 | 6 / 0 / 22 | 0 | 2335 | 3520 | 679 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |

DECOMPL - FIXED = what the strongest fixed schedule buys during learning; ORACLE - DECOMPL = what per-task schedule choice adds beyond it (the margin a learned S1 controller could at most capture, before its own costs).

Readings (S0 section 4.2): ORACLE - FIXED = total cascade headroom (choice + up to 7 allowances per learning task); ORACLE - FIXEDM = the part due to CHOOSING schedules at an equal ALLOWANCE (FIXEDM may spend less: compare realized units); ORACLE - FIXED7 = the same at the equal nominal maximum; FIXED7 - FIXED = what extra computation alone buys during learning. Only hidden-valid results count as capability; reuse by hidden-invalid programs is reported separately.
