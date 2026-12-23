# MBX-S0 cascade: life_REFLEX

LABELLED DIAGNOSTIC; hidden validity primary; exams use the identical FIXED solver in every arm. Work units: 1e11 = one reference second.

## Coverage

- FIXED S0-S3_WXYZ: sessions 8/8; learning solves logged 352 = expected 352
- FIXED S0-S3_WZYX: sessions 8/8; learning solves logged 352 = expected 352
- FIXED S0-S3_XWZY: sessions 8/8; learning solves logged 352 = expected 352
- FIXED S0-S3_XYZW: sessions 8/8; learning solves logged 352 = expected 352
- FIXED S0-S3_YXWZ: sessions 8/8; learning solves logged 352 = expected 352
- FIXED S0-S3_YZWX: sessions 8/8; learning solves logged 352 = expected 352
- FIXED S0-S3_ZWXY: sessions 8/8; learning solves logged 352 = expected 352
- FIXED S0-S3_ZYXW: sessions 8/8; learning solves logged 352 = expected 352

## Totals by arm

| arm | learn fit (hidden) | learn wrong gen. | cold L1-L3 | eval L3 | controls | exam wrong gen. | library acquired | memories acquired | max depth | successful reuse: direct / transitive / memory | unsuccessful reuse (visible fit, hidden wrong) | learn units realized | learn allowance (nominal) | learn CPU s | ORACLE: branch / rerun units | orchestration wall s | non-FIXED choices / all-failed / contaminated / rerun mismatches | induced solves (hidden-valid) / later hidden-valid reuse of induced knowledge |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| FIXED | 963 (915) | 48 | 145 | 33 | 231 | 17 | 342 | 607 | 2 | 29 / 2 / 407 | 10 | 19077 | 28160 | 4636 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |

## Per stream

| stream | arm | learn fit (hidden) | learn wrong gen. | cold L1-L3 | eval L3 | controls | exam wrong gen. | library acquired | memories acquired | max depth | successful reuse: direct / transitive / memory | unsuccessful reuse (visible fit, hidden wrong) | learn units realized | learn allowance (nominal) | learn CPU s | ORACLE: branch / rerun units | orchestration wall s | non-FIXED choices / all-failed / contaminated / rerun mismatches | induced solves (hidden-valid) / later hidden-valid reuse of induced knowledge |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S0-S3_WXYZ | FIXED | 128 (122) | 6 | 20 | 7 | 29 | 1 | 42 | 82 | 1 | 3 / 0 / 46 | 1 | 2338 | 3520 | 566 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| S0-S3_WZYX | FIXED | 120 (114) | 6 | 19 | 5 | 29 | 4 | 40 | 76 | 2 | 5 / 2 / 49 | 2 | 2383 | 3520 | 551 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| S0-S3_XWZY | FIXED | 124 (118) | 6 | 21 | 3 | 29 | 2 | 38 | 79 | 2 | 3 / 0 / 54 | 1 | 2358 | 3520 | 575 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| S0-S3_XYZW | FIXED | 116 (110) | 6 | 15 | 3 | 29 | 2 | 50 | 72 | 2 | 6 / 0 / 46 | 1 | 2423 | 3520 | 621 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| S0-S3_YXWZ | FIXED | 122 (116) | 6 | 19 | 2 | 28 | 1 | 47 | 78 | 2 | 3 / 0 / 51 | 1 | 2389 | 3520 | 584 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| S0-S3_YZWX | FIXED | 115 (109) | 6 | 15 | 5 | 29 | 2 | 45 | 71 | 1 | 2 / 0 / 47 | 1 | 2406 | 3520 | 598 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| S0-S3_ZWXY | FIXED | 122 (116) | 6 | 18 | 6 | 29 | 3 | 36 | 77 | 1 | 4 / 0 / 58 | 2 | 2370 | 3520 | 569 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| S0-S3_ZYXW | FIXED | 116 (110) | 6 | 18 | 2 | 29 | 2 | 44 | 72 | 2 | 3 / 0 / 56 | 1 | 2411 | 3520 | 572 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |

## Per family

| family | arm | learn fit (hidden) | learn wrong gen. | cold L1-L3 | eval L3 | controls | exam wrong gen. | library acquired | memories acquired | max depth | successful reuse: direct / transitive / memory | unsuccessful reuse (visible fit, hidden wrong) | learn units realized | learn allowance (nominal) | learn CPU s | ORACLE: branch / rerun units | orchestration wall s | non-FIXED choices / all-failed / contaminated / rerun mismatches | induced solves (hidden-valid) / later hidden-valid reuse of induced knowledge |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S0 | FIXED | 319 (303) | 16 | 73 | 27 | 16 | 1 | 139 | 231 | 2 | 7 / 2 / 130 | 0 | 4265 | 7040 | 1100 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| S1 | FIXED | 197 (181) | 16 | 18 | 0 | 63 | 0 | 86 | 122 | 2 | 7 / 0 / 86 | 0 | 5051 | 7040 | 1225 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| S2 | FIXED | 216 (208) | 8 | 30 | 1 | 80 | 16 | 56 | 114 | 2 | 6 / 0 / 95 | 10 | 4914 | 7040 | 1185 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| S3 | FIXED | 231 (223) | 8 | 24 | 5 | 72 | 0 | 61 | 140 | 2 | 9 / 0 / 96 | 0 | 4848 | 7040 | 1126 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |

DECOMPL - FIXED = what the strongest fixed schedule buys during learning; ORACLE - DECOMPL = what per-task schedule choice adds beyond it (the margin a learned S1 controller could at most capture, before its own costs).

Readings (S0 section 4.2): ORACLE - FIXED = total cascade headroom (choice + up to 7 allowances per learning task); ORACLE - FIXEDM = the part due to CHOOSING schedules at an equal ALLOWANCE (FIXEDM may spend less: compare realized units); ORACLE - FIXED7 = the same at the equal nominal maximum; FIXED7 - FIXED = what extra computation alone buys during learning. Only hidden-valid results count as capability; reuse by hidden-invalid programs is reported separately.
