| stream | exams BASE / LB | controls | learning hidden-valid | wrong fits | median offered |
|---|---|---|---|---|---|
| S0-S3_WXYZ | 48 / 56 | 29 / 29 | 110 / 122 | 11 / 7 | 11.0 / 10.0 |
| S0-S3_WZYX | 50 / 53 | 30 / 29 | 109 / 114 | 9 / 10 | 11.0 / 9.0 |
| S0-S3_XWZY | 45 / 53 | 30 / 29 | 104 / 118 | 14 / 8 | 11.0 / 9.0 |
| S0-S3_XYZW | 46 / 47 | 30 / 29 | 108 / 110 | 11 / 8 | 11.0 / 10.0 |
| S0-S3_YXWZ | 44 / 49 | 29 / 28 | 105 / 116 | 13 / 7 | 11.0 / 10.5 |
| S0-S3_YZWX | 45 / 49 | 29 / 29 | 104 / 109 | 12 / 8 | 11.0 / 11.0 |
| S0-S3_ZWXY | 50 / 53 | 30 / 29 | 112 / 116 | 8 / 9 | 11.0 / 9.0 |
| S0-S3_ZYXW | 51 / 49 | 30 / 29 | 109 / 110 | 8 / 8 | 11.0 / 9.0 |
| total | 379 / 409 | 237 / 231 | 861 / 915 | 86 / 65 | |

| single shot | BASE | LB |
|---|---|---|
| dev592 | 181 / 2 | 181 / 2 |
| dev83 | 24 / 6 | 24 / 6 |
| sm55 | 36 / 1 | 36 / 1 |

- exams >= BASE in total: PASS
- no stream more than 1 exam below: FAIL
- controls not lower by more than 1 per stream: PASS
- determinism replicate identical: PASS
- improvement: exams >= BASE + 3: PASS
- median operators offered lower: PASS
- learning hidden-valid not lower by more than 2 per stream: PASS
- lifelong wrong fits not higher: PASS
- single shot complete: PASS
- single shot not lower on any set: PASS
- single shot wrong fits not higher: PASS
- unit gate: PASS
- median offered per learning solve: BASE 11.0, LB 10.0

VERDICT: KEEP OFF
