# MBX-S0 cascade: life_P6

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
| FIXED | 974 (916) | 58 | 139 | 24 | 215 | 30 | 906 | 618 | 3 | 183 / 21 / 310 | 28 | 18067 | 28160 | 3720 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |

## Per stream

| stream | arm | learn fit (hidden) | learn wrong gen. | cold L1-L3 | eval L3 | controls | exam wrong gen. | library acquired | memories acquired | max depth | successful reuse: direct / transitive / memory | unsuccessful reuse (visible fit, hidden wrong) | learn units realized | learn allowance (nominal) | learn CPU s | ORACLE: branch / rerun units | orchestration wall s | non-FIXED choices / all-failed / contaminated / rerun mismatches | induced solves (hidden-valid) / later hidden-valid reuse of induced knowledge |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S0-S3_WXYZ | FIXED | 127 (120) | 7 | 19 | 4 | 27 | 5 | 117 | 81 | 3 | 27 / 2 / 40 | 4 | 2224 | 3520 | 464 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| S0-S3_WZYX | FIXED | 122 (116) | 6 | 19 | 4 | 27 | 3 | 109 | 77 | 3 | 16 / 3 / 42 | 1 | 2250 | 3520 | 449 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| S0-S3_XWZY | FIXED | 118 (109) | 9 | 14 | 2 | 28 | 5 | 113 | 75 | 3 | 17 / 1 / 34 | 6 | 2297 | 3520 | 501 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| S0-S3_XYZW | FIXED | 121 (114) | 7 | 17 | 2 | 27 | 4 | 114 | 77 | 3 | 28 / 3 / 40 | 4 | 2282 | 3520 | 464 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| S0-S3_YXWZ | FIXED | 120 (111) | 9 | 15 | 2 | 26 | 4 | 114 | 76 | 3 | 26 / 2 / 34 | 6 | 2255 | 3520 | 471 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| S0-S3_YZWX | FIXED | 122 (114) | 8 | 16 | 4 | 26 | 5 | 116 | 78 | 3 | 33 / 3 / 33 | 5 | 2252 | 3520 | 453 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| S0-S3_ZWXY | FIXED | 125 (119) | 6 | 19 | 4 | 27 | 2 | 112 | 79 | 3 | 19 / 4 / 44 | 1 | 2235 | 3520 | 460 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| S0-S3_ZYXW | FIXED | 119 (113) | 6 | 20 | 2 | 27 | 2 | 111 | 75 | 3 | 17 / 3 / 43 | 1 | 2273 | 3520 | 458 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |

## Per family

| family | arm | learn fit (hidden) | learn wrong gen. | cold L1-L3 | eval L3 | controls | exam wrong gen. | library acquired | memories acquired | max depth | successful reuse: direct / transitive / memory | unsuccessful reuse (visible fit, hidden wrong) | learn units realized | learn allowance (nominal) | learn CPU s | ORACLE: branch / rerun units | orchestration wall s | non-FIXED choices / all-failed / contaminated / rerun mismatches | induced solves (hidden-valid) / later hidden-valid reuse of induced knowledge |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S0 | FIXED | 312 (294) | 18 | 65 | 24 | 16 | 11 | 259 | 222 | 3 | 62 / 6 / 125 | 5 | 3989 | 7040 | 866 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| S1 | FIXED | 190 (174) | 16 | 20 | 0 | 62 | 1 | 231 | 116 | 3 | 23 / 2 / 73 | 1 | 4841 | 7040 | 1020 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| S2 | FIXED | 219 (203) | 16 | 25 | 0 | 79 | 18 | 187 | 118 | 3 | 44 / 6 / 60 | 22 | 4678 | 7040 | 943 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| S3 | FIXED | 253 (245) | 8 | 29 | 0 | 58 | 0 | 229 | 162 | 3 | 54 / 7 / 52 | 0 | 4560 | 7040 | 889 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |

DECOMPL - FIXED = what the strongest fixed schedule buys during learning; ORACLE - DECOMPL = what per-task schedule choice adds beyond it (the margin a learned S1 controller could at most capture, before its own costs).

Readings (S0 section 4.2): ORACLE - FIXED = total cascade headroom (choice + up to 7 allowances per learning task); ORACLE - FIXEDM = the part due to CHOOSING schedules at an equal ALLOWANCE (FIXEDM may spend less: compare realized units); ORACLE - FIXED7 = the same at the equal nominal maximum; FIXED7 - FIXED = what extra computation alone buys during learning. Only hidden-valid results count as capability; reuse by hidden-invalid programs is reported separately.
