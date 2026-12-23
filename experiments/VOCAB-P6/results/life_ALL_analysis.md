# MBX-S0 cascade: life_ALL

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
| FIXED | 946 (897) | 49 | 148 | 33 | 226 | 17 | 546 | 590 | 3 | 26 / 43 / 404 | 13 | 19262 | 28160 | 9656 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |

## Per stream

| stream | arm | learn fit (hidden) | learn wrong gen. | cold L1-L3 | eval L3 | controls | exam wrong gen. | library acquired | memories acquired | max depth | successful reuse: direct / transitive / memory | unsuccessful reuse (visible fit, hidden wrong) | learn units realized | learn allowance (nominal) | learn CPU s | ORACLE: branch / rerun units | orchestration wall s | non-FIXED choices / all-failed / contaminated / rerun mismatches | induced solves (hidden-valid) / later hidden-valid reuse of induced knowledge |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S0-S3_WXYZ | FIXED | 127 (121) | 6 | 20 | 7 | 28 | 1 | 76 | 81 | 2 | 3 / 10 / 44 | 1 | 2355 | 3520 | 1227 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| S0-S3_WZYX | FIXED | 122 (116) | 6 | 23 | 5 | 29 | 2 | 67 | 77 | 2 | 3 / 0 / 54 | 1 | 2371 | 3520 | 1177 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| S0-S3_XWZY | FIXED | 113 (107) | 6 | 19 | 3 | 29 | 2 | 64 | 68 | 2 | 3 / 7 / 48 | 2 | 2424 | 3520 | 1234 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| S0-S3_XYZW | FIXED | 112 (105) | 7 | 16 | 3 | 28 | 2 | 70 | 68 | 2 | 4 / 7 / 46 | 3 | 2450 | 3520 | 1287 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| S0-S3_YXWZ | FIXED | 117 (111) | 6 | 16 | 3 | 28 | 1 | 72 | 73 | 3 | 4 / 10 / 48 | 1 | 2427 | 3520 | 1265 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| S0-S3_YZWX | FIXED | 116 (110) | 6 | 16 | 4 | 29 | 2 | 67 | 72 | 2 | 4 / 9 / 49 | 1 | 2425 | 3520 | 1191 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| S0-S3_ZWXY | FIXED | 122 (116) | 6 | 20 | 5 | 28 | 3 | 65 | 77 | 2 | 2 / 0 / 60 | 2 | 2386 | 3520 | 1136 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| S0-S3_ZYXW | FIXED | 117 (111) | 6 | 18 | 3 | 27 | 4 | 65 | 74 | 2 | 3 / 0 / 55 | 2 | 2423 | 3520 | 1140 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |

## Per family

| family | arm | learn fit (hidden) | learn wrong gen. | cold L1-L3 | eval L3 | controls | exam wrong gen. | library acquired | memories acquired | max depth | successful reuse: direct / transitive / memory | unsuccessful reuse (visible fit, hidden wrong) | learn units realized | learn allowance (nominal) | learn CPU s | ORACLE: branch / rerun units | orchestration wall s | non-FIXED choices / all-failed / contaminated / rerun mismatches | induced solves (hidden-valid) / later hidden-valid reuse of induced knowledge |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S0 | FIXED | 317 (301) | 16 | 76 | 27 | 16 | 4 | 196 | 229 | 3 | 6 / 8 / 132 | 0 | 4240 | 7040 | 2272 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| S1 | FIXED | 191 (175) | 16 | 20 | 0 | 63 | 0 | 130 | 116 | 2 | 4 / 4 / 89 | 0 | 5119 | 7040 | 2595 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| S2 | FIXED | 218 (209) | 9 | 30 | 2 | 79 | 13 | 101 | 116 | 3 | 7 / 31 / 94 | 13 | 4964 | 7040 | 2454 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| S3 | FIXED | 220 (212) | 8 | 22 | 4 | 68 | 0 | 119 | 129 | 3 | 9 / 0 / 89 | 0 | 4939 | 7040 | 2335 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |

DECOMPL - FIXED = what the strongest fixed schedule buys during learning; ORACLE - DECOMPL = what per-task schedule choice adds beyond it (the margin a learned S1 controller could at most capture, before its own costs).

Readings (S0 section 4.2): ORACLE - FIXED = total cascade headroom (choice + up to 7 allowances per learning task); ORACLE - FIXEDM = the part due to CHOOSING schedules at an equal ALLOWANCE (FIXEDM may spend less: compare realized units); ORACLE - FIXED7 = the same at the equal nominal maximum; FIXED7 - FIXED = what extra computation alone buys during learning. Only hidden-valid results count as capability; reuse by hidden-invalid programs is reported separately.
