# MBX-S0 cascade: cascade-DEV

LABELLED DIAGNOSTIC; hidden validity primary; exams use the identical FIXED solver in every arm. Work units: 1e11 = one reference second.

## Coverage

- FIXED S0-S3_XYZW: sessions 8/8; learning solves logged 352 = expected 352
- DECOMPL S0-S3_XYZW: sessions 8/8; learning solves logged 352 = expected 352
- ORACLE S0-S3_XYZW: sessions 8/8; learning solves logged 352 = expected 352
- FIXED7 S0-S3_XYZW: sessions 8/8; learning solves logged 352 = expected 352
- FIXEDM S0-S3_XYZW: sessions 8/8; learning solves logged 352 = expected 352

## Totals by arm

| arm | learn fit (hidden) | learn wrong gen. | cold L1-L3 | eval L3 | controls | exam wrong gen. | library acquired | memories acquired | max depth | successful reuse: direct / transitive / memory | unsuccessful reuse (visible fit, hidden wrong) | learn units realized | learn allowance (nominal) | learn CPU s | ORACLE: branch / rerun units | orchestration wall s | non-FIXED choices / all-failed / contaminated / rerun mismatches |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| FIXED | 108 (100) | 8 | 8 | 1 | 25 | 4 | 43 | 64 | 2 | 7 / 0 / 26 | 4 | 2586 | 3520 | 821 | 0 / 0 | 0 | 0 / 0 / 0 / 0 |
| DECOMPL | 113 (107) | 6 | 9 | 2 | 25 | 4 | 41 | 66 | 2 | 8 / 0 / 34 | 2 | 2298 | 3520 | 939 | 0 / 0 | 0 | 0 / 0 / 0 / 0 |
| ORACLE | 128 (119) | 9 | 9 | 4 | 25 | 3 | 63 | 81 | 2 | 12 / 0 / 35 | 5 | 16156 | 24640 | 5271 | 13682 / 2474 | 4 | 12 / 224 / 0 / 0 |
| FIXED7 | 142 (134) | 8 | 11 | 6 | 25 | 3 | 61 | 90 | 3 | 13 / 7 / 36 | 4 | 15998 | 24640 | 3634 | 0 / 0 | 0 | 0 / 0 / 0 / 0 |
| FIXEDM | 136 (128) | 8 | 11 | 5 | 25 | 3 | 55 | 83 | 3 | 9 / 8 / 43 | 4 | 15230 | 17041 | 3225 | 0 / 0 | 0 | 0 / 0 / 0 / 0 |

## Per stream

| stream | arm | learn fit (hidden) | learn wrong gen. | cold L1-L3 | eval L3 | controls | exam wrong gen. | library acquired | memories acquired | max depth | successful reuse: direct / transitive / memory | unsuccessful reuse (visible fit, hidden wrong) | learn units realized | learn allowance (nominal) | learn CPU s | ORACLE: branch / rerun units | orchestration wall s | non-FIXED choices / all-failed / contaminated / rerun mismatches |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S0-S3_XYZW | FIXED | 108 (100) | 8 | 8 | 1 | 25 | 4 | 43 | 64 | 2 | 7 / 0 / 26 | 4 | 2586 | 3520 | 821 | 0 / 0 | 0 | 0 / 0 / 0 / 0 |
| S0-S3_XYZW | DECOMPL | 113 (107) | 6 | 9 | 2 | 25 | 4 | 41 | 66 | 2 | 8 / 0 / 34 | 2 | 2298 | 3520 | 939 | 0 / 0 | 0 | 0 / 0 / 0 / 0 |
| S0-S3_XYZW | ORACLE | 128 (119) | 9 | 9 | 4 | 25 | 3 | 63 | 81 | 2 | 12 / 0 / 35 | 5 | 16156 | 24640 | 5271 | 13682 / 2474 | 4 | 12 / 224 / 0 / 0 |
| S0-S3_XYZW | FIXED7 | 142 (134) | 8 | 11 | 6 | 25 | 3 | 61 | 90 | 3 | 13 / 7 / 36 | 4 | 15998 | 24640 | 3634 | 0 / 0 | 0 | 0 / 0 / 0 / 0 |
| S0-S3_XYZW | FIXEDM | 136 (128) | 8 | 11 | 5 | 25 | 3 | 55 | 83 | 3 | 9 / 8 / 43 | 4 | 15230 | 17041 | 3225 | 0 / 0 | 0 | 0 / 0 / 0 / 0 |

## Per family

| family | arm | learn fit (hidden) | learn wrong gen. | cold L1-L3 | eval L3 | controls | exam wrong gen. | library acquired | memories acquired | max depth | successful reuse: direct / transitive / memory | unsuccessful reuse (visible fit, hidden wrong) | learn units realized | learn allowance (nominal) | learn CPU s | ORACLE: branch / rerun units | orchestration wall s | non-FIXED choices / all-failed / contaminated / rerun mismatches |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S0 | FIXED | 36 (34) | 2 | 6 | 1 | 1 | 2 | 21 | 34 | 2 | 2 / 0 / 9 | 0 | 583 | 880 | 188 | 0 / 0 | 0 | 0 / 0 / 0 / 0 |
| S1 | FIXED | 22 (20) | 2 | 1 | 0 | 8 | 0 | 14 | 16 | 2 | 1 / 0 / 8 | 0 | 690 | 880 | 236 | 0 / 0 | 0 | 0 / 0 / 0 / 0 |
| S2 | FIXED | 27 (24) | 3 | 1 | 0 | 8 | 2 | 3 | 7 | 2 | 1 / 0 / 4 | 4 | 653 | 880 | 218 | 0 / 0 | 0 | 0 / 0 / 0 / 0 |
| S3 | FIXED | 23 (22) | 1 | 0 | 0 | 8 | 0 | 5 | 7 | 2 | 3 / 0 / 5 | 0 | 660 | 880 | 180 | 0 / 0 | 0 | 0 / 0 / 0 / 0 |
| S0 | DECOMPL | 36 (34) | 2 | 6 | 1 | 1 | 2 | 20 | 34 | 2 | 1 / 0 / 9 | 0 | 522 | 880 | 215 | 0 / 0 | 0 | 0 / 0 / 0 / 0 |
| S1 | DECOMPL | 23 (21) | 2 | 1 | 0 | 8 | 0 | 14 | 15 | 2 | 1 / 0 / 9 | 0 | 611 | 880 | 258 | 0 / 0 | 0 | 0 / 0 / 0 / 0 |
| S2 | DECOMPL | 25 (24) | 1 | 1 | 0 | 8 | 2 | 2 | 5 | 2 | 2 / 0 / 5 | 2 | 601 | 880 | 240 | 0 / 0 | 0 | 0 / 0 / 0 / 0 |
| S3 | DECOMPL | 29 (28) | 1 | 1 | 1 | 8 | 0 | 5 | 12 | 2 | 4 / 0 / 11 | 0 | 564 | 880 | 226 | 0 / 0 | 0 | 0 / 0 / 0 / 0 |
| S0 | ORACLE | 39 (37) | 2 | 6 | 2 | 1 | 1 | 25 | 37 | 2 | 2 / 0 / 10 | 0 | 3545 | 6160 | 1134 | 2984 / 560 | 1 | 2 / 49 / 0 / 0 |
| S1 | ORACLE | 26 (23) | 3 | 1 | 0 | 8 | 0 | 15 | 18 | 2 | 1 / 0 / 10 | 1 | 4457 | 6160 | 1491 | 3785 / 671 | 1 | 3 / 62 / 0 / 0 |
| S2 | ORACLE | 30 (27) | 3 | 1 | 1 | 8 | 2 | 8 | 10 | 2 | 3 / 0 / 7 | 4 | 4186 | 6160 | 1321 | 3542 / 644 | 1 | 3 / 58 / 0 / 0 |
| S3 | ORACLE | 33 (32) | 1 | 1 | 1 | 8 | 0 | 15 | 16 | 2 | 6 / 0 / 8 | 0 | 3968 | 6160 | 1324 | 3370 / 598 | 1 | 4 / 55 / 0 / 0 |
| S0 | FIXED7 | 42 (40) | 2 | 6 | 2 | 1 | 1 | 26 | 40 | 2 | 2 / 0 / 10 | 0 | 3550 | 6160 | 782 | 0 / 0 | 0 | 0 / 0 / 0 / 0 |
| S1 | FIXED7 | 32 (29) | 3 | 2 | 1 | 8 | 0 | 21 | 21 | 3 | 3 / 0 / 11 | 1 | 4335 | 6160 | 1044 | 0 / 0 | 0 | 0 / 0 / 0 / 0 |
| S2 | FIXED7 | 30 (28) | 2 | 1 | 0 | 8 | 2 | 2 | 9 | 3 | 2 / 0 / 5 | 3 | 4341 | 6160 | 913 | 0 / 0 | 0 | 0 / 0 / 0 / 0 |
| S3 | FIXED7 | 38 (37) | 1 | 2 | 3 | 8 | 0 | 12 | 20 | 3 | 6 / 7 / 10 | 0 | 3772 | 6160 | 895 | 0 / 0 | 0 | 0 / 0 / 0 / 0 |
| S0 | FIXEDM | 42 (40) | 2 | 6 | 2 | 1 | 1 | 26 | 40 | 2 | 2 / 0 / 10 | 0 | 3306 | 3798 | 725 | 0 / 0 | 0 | 0 / 0 / 0 / 0 |
| S1 | FIXEDM | 30 (28) | 2 | 2 | 0 | 8 | 0 | 16 | 19 | 3 | 2 / 0 / 16 | 0 | 4227 | 4636 | 921 | 0 / 0 | 0 | 0 / 0 / 0 / 0 |
| S2 | FIXEDM | 29 (26) | 3 | 1 | 0 | 8 | 2 | 3 | 7 | 3 | 1 / 0 / 6 | 4 | 4147 | 4397 | 830 | 0 / 0 | 0 | 0 / 0 / 0 / 0 |
| S3 | FIXEDM | 35 (34) | 1 | 2 | 3 | 8 | 0 | 10 | 17 | 3 | 4 / 8 / 11 | 0 | 3549 | 4210 | 749 | 0 / 0 | 0 | 0 / 0 / 0 / 0 |

DECOMPL - FIXED = what the strongest fixed schedule buys during learning; ORACLE - DECOMPL = what per-task schedule choice adds beyond it (the margin a learned S1 controller could at most capture, before its own costs).

Readings (S0 section 4.2): ORACLE - FIXED = total cascade headroom (choice + up to 7 allowances per learning task); ORACLE - FIXEDM = the part due to CHOOSING schedules at an equal ALLOWANCE (FIXEDM may spend less: compare realized units); ORACLE - FIXED7 = the same at the equal nominal maximum; FIXED7 - FIXED = what extra computation alone buys during learning. Only hidden-valid results count as capability; reuse by hidden-invalid programs is reported separately.
