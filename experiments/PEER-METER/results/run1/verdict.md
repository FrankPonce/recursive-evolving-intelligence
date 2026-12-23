| single shot (valid / wrong) | OFF | A | B | C |
|---|---|---|---|---|
| dev592 | 182 / 2 | 183 / 2 | 184 / 2 | 182 / 2 |
| dev83 | 25 / 6 | 25 / 6 | 25 / 6 | 25 / 6 |
| sm55 | 36 / 1 | 37 / 1 | 37 / 1 | 38 / 1 |
| total | 243 / 9 | 245 / 9 | 246 / 9 | 245 / 9 |

| lifelong (valid / wrong) | OFF | B |
|---|---|---|
| S0-S3_WXYZ | 175 / 9 | 181 / 13 |
| S0-S3_WZYX | 167 / 10 | 167 / 11 |
| S0-S3_XWZY | 166 / 15 | 167 / 18 |
| S0-S3_XYZW | 164 / 8 | 174 / 8 |
| S0-S3_YXWZ | 164 / 8 | 168 / 10 |
| S0-S3_YZWX | 166 / 9 | 175 / 9 |
| S0-S3_ZWXY | 168 / 9 | 173 / 11 |
| S0-S3_ZYXW | 160 / 9 | 161 / 9 |
| total | 1330 / 77 | 1366 / 89 |

- gate, unit tests: PASS
- gate, every task has a row, no error rows: PASS
- gate, rows carry the right accounting label: PASS
- gate, OFF = a1f43ba, single shot: PASS
- gate, OFF: 8 workers = 5 workers reversed: PASS
- gate, A: 8 workers = 5 workers reversed: PASS
- gate, B: 8 workers = 5 workers reversed: PASS
- gate, C: 8 workers = 5 workers reversed: PASS
- gate, all lifelong streams complete: PASS
- gate, OFF = a1f43ba, one lifelong stream: PASS
- A, single shot: valid 243 -> 245, wrong 9 -> 9: FAIL
- B, single shot: valid 243 -> 246, wrong 9 -> 9: PASS
- B, lifelong: FAIL
- C, single shot: valid 243 -> 245, wrong 9 -> 9: FAIL

**VERDICT: ADOPT B in the single-shot profile only**

## Stages, single shot (reference s; not part of the rule; a stage inside mh2-alternatives counts in both)

| stage | OFF: spent / allotted, finds, s per find | A: spent / allotted, finds, s per find | B: spent / allotted, finds, s per find | C: spent / allotted, finds, s per find |
|---|---|---|---|---|
| bidir | 1142 / 1229, 111, 10.3 | 1142 / 1229, 111, 10.3 | 1142 / 1229, 111, 10.3 | 1309 / 1387, 111, 11.8 |
| deduce | 1138 / 1567, 499, 2.3 | 1141 / 1575, 501, 2.3 | 1141 / 1576, 501, 2.3 | 1298 / 1754, 501, 2.6 |
| conceptgraph-v1 | 900 / 317, 6, 150.1 | 320 / 320, 1, 320.2 | 320 / 320, 19, 16.8 | 0 / -, 0, - |
| mh2-alternatives | 774 / -, 0, - | 751 / -, 0, - | 748 / -, 0, - | 747 / -, 0, - |
| compose1 | 725 / 1095, 380, 1.9 | 729 / 1102, 380, 1.9 | 729 / 1102, 380, 1.9 | 730 / 1103, 380, 1.9 |
| macfac-v1 | 639 / 328, 83, 7.7 | 323 / 328, 58, 5.6 | 323 / 328, 58, 5.6 | 322 / 328, 61, 5.3 |
| decompose-v1 | 588 / 1216, 7, 84.0 | 1007 / 2097, 53, 19.0 | 1003 / 2082, 38, 26.4 | 1012 / 2094, 51, 19.8 |
| const1 | 10 / 563, 118, 0.1 | 10 / 569, 118, 0.1 | 10 / 570, 118, 0.1 | 10 / 571, 118, 0.1 |

## A: changed macfac-v1 finds (32 tasks)

| task | finds before -> after | same programs | final answer by, before -> after | outcome before -> after |
|---|---|---|---|---|
| S0A:S0-A-L0-11 | 1 -> 0 | no | compose1 -> compose1 | valid -> valid |
| S0A:S0-A-L0-12 | 1 -> 1 | no | compose1 -> compose1 | valid -> valid |
| S0A:S0-A-L1-01 | 1 -> 0 | no | compose1 -> compose1 | wrong -> wrong |
| S0A:S0-A-L1-11 | 1 -> 1 | no | compose1 -> compose1 | valid -> valid |
| S0A:S0-A-L1-12 | 1 -> 1 | no | compose1 -> compose1 | valid -> valid |
| S0A:S0-A-L2-01 | 1 -> 0 | no | compose1 -> compose1 | valid -> valid |
| S0B:S0-B-C-04 | 1 -> 0 | no | multihyp:deduce -> multihyp:deduce | valid -> valid |
| S0B:S0-B-L0-05 | 1 -> 0 | no | compose1 -> compose1 | valid -> valid |
| S1A:S1-A-L0-03 | 1 -> 0 | no | compose1 -> compose1 | valid -> valid |
| S1A:S1-A-L0-04 | 1 -> 0 | no | compose1 -> compose1 | valid -> valid |
| S1A:S1-A-L0-09 | 1 -> 0 | no | compose1 -> compose1 | valid -> valid |
| S1A:S1-A-L0-11 | 1 -> 0 | no | compose1 -> compose1 | valid -> valid |
| S2A:S2-A-C-10 | 1 -> 0 | no | compose1 -> compose1 | valid -> valid |
| S2A:S2-A-L0-03 | 1 -> 1 | no | compose1 -> compose1 | valid -> valid |
| S2A:S2-A-L0-10 | 1 -> 0 | no | compose1 -> compose1 | valid -> valid |
| S2B:S2-B-L0-05 | 1 -> 0 | no | compose1 -> compose1 | valid -> valid |
| S2B:S2-B-L0-12 | 1 -> 0 | no | compose1 -> compose1 | valid -> valid |
| S3A:S3-A-C-04 | 1 -> 0 | no | compose1 -> compose1 | valid -> valid |
| S3A:S3-A-L0-10 | 1 -> 0 | no | compose1 -> compose1 | valid -> valid |
| S3A:S3-A-L1-12 | 1 -> 0 | no | compose1 -> compose1 | valid -> valid |
| S3B:S3-B-L0-03 | 1 -> 1 | no | compose1 -> compose1 | valid -> valid |
| S3B:S3-B-L0-05 | 1 -> 0 | no | compose1 -> compose1 | valid -> valid |
| lcb_v6/3773 | 1 -> 1 | no | const1 -> const1 | fit, unjudged -> fit, unjudged |
| lcb_v6/3788 | 1 -> 1 | no | bidir -> bidir | fit, unjudged -> fit, unjudged |
| list_functions/c008 | 1 -> 0 | no | compose1 -> compose1 | valid -> valid |
| list_functions/c009 | 1 -> 0 | no | compose1 -> compose1 | valid -> valid |
| list_functions/c025 | 1 -> 0 | no | multihyp:deduce -> multihyp:deduce | valid -> valid |
| list_functions/c026 | 1 -> 0 | no | multihyp:deduce -> multihyp:deduce | valid -> valid |
| list_functions/c132 | 1 -> 0 | no | multihyp:deduce -> multihyp:deduce | valid -> valid |
| mbppplus/751 | 1 -> 0 | no | bidir -> bidir | wrong -> wrong |
| mbppplus/760 | 1 -> 0 | no | bidir -> bidir | valid -> valid |
| mbppplus/777 | 1 -> 0 | no | bidir -> bidir | valid -> valid |

## A: every task with another answer (8)

| task | answered by, before -> after | outcome before -> after |
|---|---|---|
| S1A:S1-A-L1-12 | None -> conceptgraph-v1 | unsolved -> valid |
| SM0-D2:SM0-D2-modk53-P | None -> decompose-v1 | unsolved -> valid |
| SM0-D4:SM0-D4-track6-T | deduce -> multihyp:deduce | wrong -> wrong |
| lcb_v6/3747 | multihyp:conceptgraph-v1 -> const1 | fit, unjudged -> fit, unjudged |
| mbppplus/476 | multihyp:conceptgraph-v1 -> multihyp:decompose-v1 | wrong -> wrong |
| mbppplus/620 | multihyp:bidir -> multihyp:decompose-v1 | wrong -> wrong |
| mbppplus/734 | const1 -> multihyp:decompose-v1 | wrong -> wrong |
| mbppplus/784 | multihyp:decompose-v1 -> multihyp:bidir | wrong -> wrong |

## B: changed macfac-v1 finds (32 tasks)

| task | finds before -> after | same programs | final answer by, before -> after | outcome before -> after |
|---|---|---|---|---|
| S0A:S0-A-L0-11 | 1 -> 0 | no | compose1 -> compose1 | valid -> valid |
| S0A:S0-A-L0-12 | 1 -> 1 | no | compose1 -> compose1 | valid -> valid |
| S0A:S0-A-L1-01 | 1 -> 0 | no | compose1 -> compose1 | wrong -> wrong |
| S0A:S0-A-L1-11 | 1 -> 1 | no | compose1 -> compose1 | valid -> valid |
| S0A:S0-A-L1-12 | 1 -> 1 | no | compose1 -> compose1 | valid -> valid |
| S0A:S0-A-L2-01 | 1 -> 0 | no | compose1 -> compose1 | valid -> valid |
| S0B:S0-B-C-04 | 1 -> 0 | no | multihyp:deduce -> multihyp:deduce | valid -> valid |
| S0B:S0-B-L0-05 | 1 -> 0 | no | compose1 -> compose1 | valid -> valid |
| S1A:S1-A-L0-03 | 1 -> 0 | no | compose1 -> compose1 | valid -> valid |
| S1A:S1-A-L0-04 | 1 -> 0 | no | compose1 -> compose1 | valid -> valid |
| S1A:S1-A-L0-09 | 1 -> 0 | no | compose1 -> compose1 | valid -> valid |
| S1A:S1-A-L0-11 | 1 -> 0 | no | compose1 -> compose1 | valid -> valid |
| S2A:S2-A-C-10 | 1 -> 0 | no | compose1 -> compose1 | valid -> valid |
| S2A:S2-A-L0-03 | 1 -> 1 | no | compose1 -> compose1 | valid -> valid |
| S2A:S2-A-L0-10 | 1 -> 0 | no | compose1 -> compose1 | valid -> valid |
| S2B:S2-B-L0-05 | 1 -> 0 | no | compose1 -> compose1 | valid -> valid |
| S2B:S2-B-L0-12 | 1 -> 0 | no | compose1 -> compose1 | valid -> valid |
| S3A:S3-A-C-04 | 1 -> 0 | no | compose1 -> compose1 | valid -> valid |
| S3A:S3-A-L0-10 | 1 -> 0 | no | compose1 -> compose1 | valid -> valid |
| S3A:S3-A-L1-12 | 1 -> 0 | no | compose1 -> compose1 | valid -> valid |
| S3B:S3-B-L0-03 | 1 -> 1 | no | compose1 -> compose1 | valid -> valid |
| S3B:S3-B-L0-05 | 1 -> 0 | no | compose1 -> compose1 | valid -> valid |
| lcb_v6/3773 | 1 -> 1 | no | const1 -> const1 | fit, unjudged -> fit, unjudged |
| lcb_v6/3788 | 1 -> 1 | no | bidir -> bidir | fit, unjudged -> fit, unjudged |
| list_functions/c008 | 1 -> 0 | no | compose1 -> compose1 | valid -> valid |
| list_functions/c009 | 1 -> 0 | no | compose1 -> compose1 | valid -> valid |
| list_functions/c025 | 1 -> 0 | no | multihyp:deduce -> multihyp:deduce | valid -> valid |
| list_functions/c026 | 1 -> 0 | no | multihyp:deduce -> multihyp:deduce | valid -> valid |
| list_functions/c132 | 1 -> 0 | no | multihyp:deduce -> multihyp:deduce | valid -> valid |
| mbppplus/751 | 1 -> 0 | no | bidir -> bidir | wrong -> wrong |
| mbppplus/760 | 1 -> 0 | no | bidir -> bidir | valid -> valid |
| mbppplus/777 | 1 -> 0 | no | bidir -> bidir | valid -> valid |

## B: every task with another answer (8)

| task | answered by, before -> after | outcome before -> after |
|---|---|---|
| S0A:S0-A-L2-11 | None -> conceptgraph-v1 | unsolved -> valid |
| S1A:S1-A-L1-12 | None -> conceptgraph-v1 | unsolved -> valid |
| SM0-D2:SM0-D2-modk53-P | None -> decompose-v1 | unsolved -> valid |
| SM0-D4:SM0-D4-track6-T | deduce -> multihyp:deduce | wrong -> wrong |
| lcb_v6/3747 | multihyp:conceptgraph-v1 -> multihyp:conceptgraph-v1 | fit, unjudged -> fit, unjudged |
| mbppplus/476 | multihyp:conceptgraph-v1 -> multihyp:decompose-v1 | wrong -> wrong |
| mbppplus/734 | const1 -> multihyp:decompose-v1 | wrong -> wrong |
| mbppplus/784 | multihyp:decompose-v1 -> multihyp:bidir | wrong -> wrong |

## C: changed macfac-v1 finds (28 tasks)

| task | finds before -> after | same programs | final answer by, before -> after | outcome before -> after |
|---|---|---|---|---|
| S0A:S0-A-L0-11 | 1 -> 0 | no | compose1 -> compose1 | valid -> valid |
| S0A:S0-A-L0-12 | 1 -> 1 | no | compose1 -> compose1 | valid -> valid |
| S0A:S0-A-L1-01 | 1 -> 0 | no | compose1 -> compose1 | wrong -> wrong |
| S0A:S0-A-L1-11 | 1 -> 1 | no | compose1 -> compose1 | valid -> valid |
| S0A:S0-A-L1-12 | 1 -> 1 | no | compose1 -> compose1 | valid -> valid |
| S0A:S0-A-L2-01 | 1 -> 0 | no | compose1 -> compose1 | valid -> valid |
| S0B:S0-B-C-04 | 1 -> 0 | no | multihyp:deduce -> multihyp:deduce | valid -> valid |
| S0B:S0-B-L0-05 | 1 -> 0 | no | compose1 -> compose1 | valid -> valid |
| S1A:S1-A-L0-03 | 1 -> 0 | no | compose1 -> compose1 | valid -> valid |
| S1A:S1-A-L0-04 | 1 -> 0 | no | compose1 -> compose1 | valid -> valid |
| S1A:S1-A-L0-09 | 1 -> 0 | no | compose1 -> compose1 | valid -> valid |
| S1A:S1-A-L0-11 | 1 -> 0 | no | compose1 -> compose1 | valid -> valid |
| S2A:S2-A-C-10 | 1 -> 0 | no | compose1 -> compose1 | valid -> valid |
| S2A:S2-A-L0-03 | 1 -> 1 | no | compose1 -> compose1 | valid -> valid |
| S2A:S2-A-L0-10 | 1 -> 0 | no | compose1 -> compose1 | valid -> valid |
| S2B:S2-B-L0-05 | 1 -> 0 | no | compose1 -> compose1 | valid -> valid |
| S2B:S2-B-L0-12 | 1 -> 0 | no | compose1 -> compose1 | valid -> valid |
| S3A:S3-A-C-04 | 1 -> 0 | no | compose1 -> compose1 | valid -> valid |
| S3A:S3-A-L0-10 | 1 -> 0 | no | compose1 -> compose1 | valid -> valid |
| S3A:S3-A-L1-12 | 1 -> 0 | no | compose1 -> compose1 | valid -> valid |
| S3B:S3-B-L0-03 | 1 -> 1 | no | compose1 -> compose1 | valid -> valid |
| S3B:S3-B-L0-05 | 1 -> 0 | no | compose1 -> compose1 | valid -> valid |
| lcb_v6/3788 | 1 -> 1 | no | bidir -> bidir | fit, unjudged -> fit, unjudged |
| list_functions/c008 | 1 -> 0 | no | compose1 -> compose1 | valid -> valid |
| list_functions/c009 | 1 -> 0 | no | compose1 -> compose1 | valid -> valid |
| list_functions/c025 | 1 -> 0 | no | multihyp:deduce -> multihyp:deduce | valid -> valid |
| list_functions/c026 | 1 -> 0 | no | multihyp:deduce -> multihyp:deduce | valid -> valid |
| list_functions/c132 | 1 -> 0 | no | multihyp:deduce -> multihyp:deduce | valid -> valid |

## C: every task with another answer (8)

| task | answered by, before -> after | outcome before -> after |
|---|---|---|
| SM0-D2:SM0-D2-modk53-P | None -> decompose-v1 | unsolved -> valid |
| SM0-D3:SM0-D3-satreset4-P | None -> deduce | unsolved -> valid |
| SM0-D4:SM0-D4-track6-T | deduce -> multihyp:deduce | wrong -> wrong |
| lcb_v6/3747 | multihyp:conceptgraph-v1 -> const1 | fit, unjudged -> fit, unjudged |
| mbppplus/476 | multihyp:conceptgraph-v1 -> multihyp:decompose-v1 | wrong -> wrong |
| mbppplus/620 | multihyp:bidir -> multihyp:decompose-v1 | wrong -> wrong |
| mbppplus/734 | const1 -> multihyp:decompose-v1 | wrong -> wrong |
| mbppplus/784 | multihyp:decompose-v1 -> multihyp:bidir | wrong -> wrong |
