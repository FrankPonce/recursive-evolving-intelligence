# MBX-S0 cascade: life_P7LB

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
| FIXED | 962 (914) | 48 | 148 | 30 | 234 | 12 | 522 | 606 | 1 | 4 / 0 / 411 | 7 | 18659 | 28160 | 3400 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |

## Per stream

| stream | arm | learn fit (hidden) | learn wrong gen. | cold L1-L3 | eval L3 | controls | exam wrong gen. | library acquired | memories acquired | max depth | successful reuse: direct / transitive / memory | unsuccessful reuse (visible fit, hidden wrong) | learn units realized | learn allowance (nominal) | learn CPU s | ORACLE: branch / rerun units | orchestration wall s | non-FIXED choices / all-failed / contaminated / rerun mismatches | induced solves (hidden-valid) / later hidden-valid reuse of induced knowledge |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S0-S3_WXYZ | FIXED | 126 (120) | 6 | 20 | 5 | 29 | 1 | 65 | 80 | 1 | 0 / 0 / 43 | 1 | 2299 | 3520 | 407 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| S0-S3_WZYX | FIXED | 118 (112) | 6 | 18 | 5 | 30 | 1 | 66 | 74 | 1 | 0 / 0 / 48 | 1 | 2336 | 3520 | 417 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| S0-S3_XWZY | FIXED | 122 (116) | 6 | 21 | 4 | 29 | 2 | 66 | 77 | 1 | 0 / 0 / 55 | 1 | 2323 | 3520 | 418 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| S0-S3_XYZW | FIXED | 118 (112) | 6 | 17 | 2 | 29 | 1 | 66 | 74 | 1 | 2 / 0 / 48 | 1 | 2356 | 3520 | 443 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| S0-S3_YXWZ | FIXED | 121 (115) | 6 | 19 | 3 | 29 | 1 | 64 | 77 | 1 | 0 / 0 / 54 | 0 | 2334 | 3520 | 447 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| S0-S3_YZWX | FIXED | 121 (115) | 6 | 17 | 3 | 29 | 2 | 65 | 77 | 1 | 2 / 0 / 48 | 1 | 2322 | 3520 | 433 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| S0-S3_ZWXY | FIXED | 121 (115) | 6 | 18 | 5 | 29 | 3 | 65 | 76 | 1 | 0 / 0 / 57 | 2 | 2325 | 3520 | 408 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| S0-S3_ZYXW | FIXED | 115 (109) | 6 | 18 | 3 | 30 | 1 | 65 | 71 | 1 | 0 / 0 / 58 | 0 | 2363 | 3520 | 427 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |

## Per family

| family | arm | learn fit (hidden) | learn wrong gen. | cold L1-L3 | eval L3 | controls | exam wrong gen. | library acquired | memories acquired | max depth | successful reuse: direct / transitive / memory | unsuccessful reuse (visible fit, hidden wrong) | learn units realized | learn allowance (nominal) | learn CPU s | ORACLE: branch / rerun units | orchestration wall s | non-FIXED choices / all-failed / contaminated / rerun mismatches | induced solves (hidden-valid) / later hidden-valid reuse of induced knowledge |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S0 | FIXED | 312 (296) | 16 | 72 | 25 | 16 | 0 | 138 | 224 | 1 | 0 / 0 / 131 | 0 | 4207 | 7040 | 830 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| S1 | FIXED | 196 (180) | 16 | 18 | 0 | 63 | 0 | 128 | 121 | 1 | 0 / 0 / 86 | 0 | 4941 | 7040 | 878 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| S2 | FIXED | 211 (203) | 8 | 30 | 1 | 83 | 12 | 128 | 109 | 1 | 0 / 0 / 92 | 7 | 4839 | 7040 | 854 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| S3 | FIXED | 243 (235) | 8 | 28 | 4 | 72 | 0 | 128 | 152 | 1 | 4 / 0 / 102 | 0 | 4673 | 7040 | 838 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |

DECOMPL - FIXED = what the strongest fixed schedule buys during learning; ORACLE - DECOMPL = what per-task schedule choice adds beyond it (the margin a learned S1 controller could at most capture, before its own costs).

Readings (S0 section 4.2): ORACLE - FIXED = total cascade headroom (choice + up to 7 allowances per learning task); ORACLE - FIXEDM = the part due to CHOOSING schedules at an equal ALLOWANCE (FIXEDM may spend less: compare realized units); ORACLE - FIXED7 = the same at the equal nominal maximum; FIXED7 - FIXED = what extra computation alone buys during learning. Only hidden-valid results count as capability; reuse by hidden-invalid programs is reported separately.
