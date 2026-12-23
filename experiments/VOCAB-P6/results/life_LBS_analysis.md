# MBX-S0 cascade: life_LBS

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
| FIXED | 948 (899) | 49 | 144 | 34 | 228 | 16 | 307 | 592 | 2 | 29 / 1 / 404 | 12 | 19158 | 28160 | 8548 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |

## Per stream

| stream | arm | learn fit (hidden) | learn wrong gen. | cold L1-L3 | eval L3 | controls | exam wrong gen. | library acquired | memories acquired | max depth | successful reuse: direct / transitive / memory | unsuccessful reuse (visible fit, hidden wrong) | learn units realized | learn allowance (nominal) | learn CPU s | ORACLE: branch / rerun units | orchestration wall s | non-FIXED choices / all-failed / contaminated / rerun mismatches | induced solves (hidden-valid) / later hidden-valid reuse of induced knowledge |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S0-S3_WXYZ | FIXED | 128 (122) | 6 | 20 | 7 | 29 | 1 | 42 | 82 | 1 | 3 / 0 / 46 | 1 | 2336 | 3520 | 1073 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| S0-S3_WZYX | FIXED | 123 (117) | 6 | 21 | 6 | 29 | 2 | 34 | 78 | 1 | 3 / 0 / 54 | 1 | 2362 | 3520 | 1035 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| S0-S3_XWZY | FIXED | 116 (110) | 6 | 18 | 2 | 29 | 2 | 33 | 71 | 2 | 4 / 0 / 50 | 1 | 2399 | 3520 | 1065 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| S0-S3_XYZW | FIXED | 112 (105) | 7 | 16 | 2 | 29 | 2 | 39 | 68 | 2 | 4 / 0 / 44 | 3 | 2440 | 3520 | 1122 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| S0-S3_YXWZ | FIXED | 115 (109) | 6 | 16 | 2 | 28 | 1 | 44 | 71 | 2 | 4 / 0 / 47 | 1 | 2425 | 3520 | 1115 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| S0-S3_YZWX | FIXED | 115 (109) | 6 | 16 | 6 | 28 | 2 | 48 | 71 | 2 | 4 / 1 / 49 | 1 | 2413 | 3520 | 1085 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| S0-S3_ZWXY | FIXED | 122 (116) | 6 | 19 | 6 | 28 | 3 | 32 | 77 | 1 | 4 / 0 / 59 | 2 | 2379 | 3520 | 1010 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| S0-S3_ZYXW | FIXED | 117 (111) | 6 | 18 | 3 | 28 | 3 | 35 | 74 | 2 | 3 / 0 / 55 | 2 | 2404 | 3520 | 1043 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |

## Per family

| family | arm | learn fit (hidden) | learn wrong gen. | cold L1-L3 | eval L3 | controls | exam wrong gen. | library acquired | memories acquired | max depth | successful reuse: direct / transitive / memory | unsuccessful reuse (visible fit, hidden wrong) | learn units realized | learn allowance (nominal) | learn CPU s | ORACLE: branch / rerun units | orchestration wall s | non-FIXED choices / all-failed / contaminated / rerun mismatches | induced solves (hidden-valid) / later hidden-valid reuse of induced knowledge |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S0 | FIXED | 315 (299) | 16 | 73 | 30 | 16 | 0 | 120 | 227 | 2 | 6 / 1 / 130 | 0 | 4268 | 7040 | 2021 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| S1 | FIXED | 199 (183) | 16 | 20 | 0 | 63 | 0 | 73 | 124 | 2 | 8 / 0 / 96 | 0 | 5042 | 7040 | 2242 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| S2 | FIXED | 214 (205) | 9 | 29 | 1 | 80 | 16 | 56 | 112 | 2 | 6 / 0 / 90 | 12 | 4943 | 7040 | 2198 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |
| S3 | FIXED | 220 (212) | 8 | 22 | 3 | 69 | 0 | 58 | 129 | 2 | 9 / 0 / 88 | 0 | 4906 | 7040 | 2088 | 0 / 0 | 0 | 0 / 0 / 0 / 0 | 0 (0) / 0 |

DECOMPL - FIXED = what the strongest fixed schedule buys during learning; ORACLE - DECOMPL = what per-task schedule choice adds beyond it (the margin a learned S1 controller could at most capture, before its own costs).

Readings (S0 section 4.2): ORACLE - FIXED = total cascade headroom (choice + up to 7 allowances per learning task); ORACLE - FIXEDM = the part due to CHOOSING schedules at an equal ALLOWANCE (FIXEDM may spend less: compare realized units); ORACLE - FIXED7 = the same at the equal nominal maximum; FIXED7 - FIXED = what extra computation alone buys during learning. Only hidden-valid results count as capability; reuse by hidden-invalid programs is reported separately.
