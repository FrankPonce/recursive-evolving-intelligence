# FILTER-1b replay

| set | tasks | valid / wrong | enumeration of all work | last level of enumeration | replaceable | lookup cost | saved of enumeration | saved of all work | repeated levels | reach: valid / wrong |
|---|---|---|---|---|---|---|---|---|---|---|
| all | 724 | 243 / 14 | 59.3 % | 72.2 % | 46.4 % | 4.2 % | 42.1 % | 25.0 % | 4.4 % | 10 / 0 |
| dev592 | 592 | 182 / 2 | 59.6 % | 72.5 % | 46.5 % | 4.3 % | 42.2 % | 25.2 % | 4.5 % | 7 / 0 |
| dev83 | 77 | 25 / 11 | 61.7 % | 70.1 % | 42.6 % | 4.6 % | 37.9 % | 23.4 % | 4.2 % | 3 / 0 |
| SM55 | 55 | 36 / 1 | 51.9 % | 70.9 % | 50.5 % | 2.6 % | 48.0 % | 24.9 % | 4.5 % | 0 / 0 |
| unsolved | 481 | 0 / 14 | 61.4 % | 72.4 % | 50.3 % | 4.6 % | 45.7 % | 28.0 % | 4.4 % | 10 / 0 |

Last level by stage: searches, work, lookup cost for the same operators, lookups of earlier levels (reference seconds)

| stage | searches | replaceable | work | lookup | earlier |
|---|---|---|---|---|---|
| bidir | 708 | 604 | 685.4 | 42.4 | 8.2 |
| compose1 | 1047 | 0 | 413.5 | 28.1 | 10.7 |
| conceptgraph-v1 | 949 | 949 | 332.2 | 38.6 | 14.9 |
| decompose-v1 | 514 | 6 | 285.4 | 16.1 | 7.7 |
| macfac-v1 | 698 | 698 | 549.0 | 33.6 | 6.7 |
| other | 352 | 0 | 144.8 | 9.5 | 3.5 |

Per operator, last levels: combinations in the level, ruled out before a normal evaluation, one-example tests per combination, lookup cost as a share of what the enumerator paid (it often stopped inside an operator)

| operator | combinations | ruled out | tests | hits | cost share |
|---|---|---|---|---|---|
| d_k0 | 1003582 | 100.000 % | 0.697 | 0 | 5.7 % |
| d_k1 | 977018 | 100.000 % | 0.697 | 0 | 5.5 % |
| adjacent | 780005 | 100.000 % | 0.792 | 0 | 8.6 % |
| d_k2 | 899211 | 100.000 % | 0.699 | 0 | 5.3 % |
| d_every2 | 702143 | 99.994 % | 0.795 | 42 | 5.3 % |
| d_k3 | 829959 | 100.000 % | 0.696 | 0 | 5.5 % |
| d_init | 685328 | 99.999 % | 0.795 | 10 | 5.2 % |
| d_head | 681137 | 100.000 % | 0.796 | 2 | 5.8 % |
| d_k4 | 758624 | 100.000 % | 0.696 | 0 | 6.0 % |
| d_k5 | 583347 | 100.000 % | 0.697 | 0 | 5.9 % |
| d_k6 | 476318 | 100.000 % | 0.699 | 0 | 5.8 % |
| d_k7 | 402778 | 100.000 % | 0.699 | 0 | 5.7 % |
| d_k8 | 354651 | 100.000 % | 0.698 | 0 | 5.6 % |
| d_k9 | 329549 | 100.000 % | 0.695 | 0 | 5.5 % |
| flatten | 199549 | 100.000 % | 0.798 | 0 | 4.1 % |
| length | 263964 | 99.996 % | 0.694 | 10 | 5.5 % |
| d_scan | 218305 | 99.998 % | 0.798 | 4 | 5.6 % |
| columns | 710779 | 100.000 % | 0.790 | 0 | 17.6 % |
| d_tail | 197205 | 99.994 % | 0.794 | 11 | 5.1 % |
| d_last | 205238 | 99.997 % | 0.792 | 1 | 5.8 % |
| render | 233308 | 100.000 % | 0.692 | 0 | 6.0 % |
| histogram | 176664 | 100.000 % | 0.791 | 0 | 5.3 % |
| d_nsort | 205613 | 99.997 % | 0.792 | 7 | 6.3 % |
| abs | 205253 | 99.998 % | 0.307 | 5 | 7.3 % |
| d_max | 202841 | 99.999 % | 0.792 | 2 | 6.7 % |
| delta | 187621 | 99.998 % | 0.791 | 3 | 6.2 % |
| d_min | 199669 | 100.000 % | 0.792 | 0 | 6.6 % |
| d_even | 186482 | 99.998 % | 0.313 | 4 | 2.9 % |
| d_product | 194592 | 100.000 % | 0.791 | 0 | 7.0 % |
| reverse | 137526 | 99.992 % | 0.799 | 11 | 5.4 % |
| sort | 100237 | 99.999 % | 0.796 | 1 | 5.0 % |
| unique | 62757 | 99.998 % | 0.789 | 1 | 4.5 % |
| graph | 174807 | 100.000 % | 0.791 | 0 | 14.0 % |
| d_floor | 78412 | 100.000 % | 0.341 | 0 | 3.1 % |
| sum | 70310 | 99.996 % | 0.797 | 3 | 7.6 % |
| d_single | 54998 | 100.000 % | 0.346 | 0 | 3.1 % |
| add | 52675 | 99.996 % | 0.665 | 2 | 5.5 % |
| concat | 39640 | 99.995 % | 0.808 | 2 | 6.2 % |
| d_l9cee8f2a | 11617 | 99.983 % | 0.829 | 2 | 1.9 % |
| zip | 12615 | 100.000 % | 0.735 | 0 | 2.4 % |
| pair | 16206 | 100.000 % | 0.812 | 0 | 6.8 % |
| d_cons | 16207 | 100.000 % | 0.756 | 0 | 6.1 % |
| d_snoc | 8477 | 100.000 % | 0.743 | 0 | 3.5 % |
| d_drop | 16278 | 99.994 % | 0.644 | 1 | 6.0 % |
| chars | 100729 | 100.000 % | 0.847 | 0 | 79.6 % |
| intersect | 7167 | 99.958 % | 0.791 | 3 | 3.6 % |
| d_take | 6514 | 99.923 % | 0.708 | 5 | 3.2 % |
| equal | 15705 | 99.987 % | 0.632 | 2 | 8.9 % |
| d_fdiv | 12768 | 100.000 % | 0.610 | 0 | 6.4 % |
| d_l991ec239 | 4796 | 99.917 % | 0.843 | 4 | 4.4 % |
| d_gt | 10167 | 100.000 % | 0.605 | 0 | 6.9 % |
| keys | 7782 | 100.000 % | 0.886 | 0 | 7.1 % |
| items | 7404 | 100.000 % | 0.893 | 0 | 7.3 % |
| d_l146380aa | 1394 | 99.928 % | 0.836 | 1 | 1.3 % |
| d_lf6c87f35 | 2978 | 99.966 % | 0.845 | 1 | 4.0 % |
| h_map | 8240 | 100.000 % | 0.947 | 0 | 32.2 % |
| d_l8d40174c | 3283 | 100.000 % | 0.814 | 0 | 4.9 % |
| d_l40282c3c | 631 | 99.842 % | 0.849 | 1 | 1.1 % |
| d_l1c758f32 | 943 | 99.788 % | 0.824 | 2 | 1.5 % |
| d_mod | 6121 | 100.000 % | 0.541 | 0 | 8.4 % |
| d_nth | 4320 | 100.000 % | 0.679 | 0 | 7.6 % |
| d_mul | 4378 | 100.000 % | 0.489 | 0 | 6.6 % |
| d_lb8886b80 | 573 | 100.000 % | 0.820 | 0 | 1.2 % |
| d_div | 3080 | 100.000 % | 0.470 | 0 | 6.4 % |
| d_l0ad4db88 | 419 | 99.284 % | 0.871 | 3 | 1.5 % |
| values | 1830 | 100.000 % | 0.862 | 0 | 7.8 % |
| d_lbbff2e03 | 455 | 100.000 % | 0.780 | 0 | 1.8 % |
| d_l55c551b2 | 788 | 100.000 % | 0.786 | 0 | 3.4 % |
| rows | 3934 | 100.000 % | 0.895 | 0 | 20.9 % |
| d_laa6f3236 | 653 | 100.000 % | 0.858 | 0 | 3.5 % |
| d_l2818b773 | 762 | 100.000 % | 0.713 | 0 | 3.8 % |
| d_l75672b9c | 364 | 100.000 % | 0.896 | 0 | 2.2 % |
| d_l4eb7d345 | 416 | 100.000 % | 0.882 | 0 | 3.1 % |
| d_ld3f1c815 | 524 | 100.000 % | 0.872 | 0 | 4.1 % |
| subtract | 1201 | 100.000 % | 0.594 | 0 | 13.0 % |
| e_fold0 | 325 | 100.000 % | 0.738 | 0 | 16.3 % |
| e_mapi | 308 | 98.377 % | 0.838 | 5 | 19.8 % |
| d_le2c0b8d0 | 239 | 100.000 % | 0.866 | 0 | 3.9 % |
| d_l4a72a9f7 | 239 | 100.000 % | 0.866 | 0 | 3.9 % |
| lines | 22874 | 100.000 % | 0.850 | 0 | 377.6 % |
| lower | 22594 | 100.000 % | 0.849 | 0 | 375.8 % |
| d_l57fcb8c4 | 202 | 100.000 % | 0.807 | 0 | 3.6 % |
| e_fix | 314 | 100.000 % | 0.857 | 0 | 75.0 % |
| h_filter | 222 | 98.649 % | 0.757 | 3 | 29.9 % |
| e_fold2 | 314 | 100.000 % | 0.857 | 0 | 31.6 % |
| e_fold2h | 305 | 100.000 % | 0.852 | 0 | 30.3 % |
| e_mapw | 223 | 100.000 % | 0.619 | 0 | 17.0 % |
| words | 5387 | 100.000 % | 0.851 | 0 | 372.8 % |
| d_lbd1d1dd7 | 42 | 100.000 % | 0.905 | 0 | 4.8 % |
| d_l61370ad9 | 19 | 100.000 % | 1.000 | 0 | 2.8 % |
| e_filteri | 16 | 100.000 % | 1.000 | 0 | 21.6 % |
| e_filterw | 16 | 100.000 % | 1.000 | 0 | 16.9 % |
| e_mapn | 223 | 100.000 % | 0.619 | 0 | 126.2 % |
| d_laf5b9a74 | 2 | 0.000 % | 8.000 | 2 | 20.5 % |
| d_l81f98029 | 11 | 90.909 % | 1.727 | 1 | 19.7 % |
| e_map | 260 | 100.000 % | 0.827 | 0 | 372.0 % |
| macro | 803035 | 100.000 % | 0.839 | 1 | - |

Searches without a reached answer: share of the combinations of the last level that the lookup could afford: median 1.000, complete in 1733 of 1856

Searches without a reached answer: share of the combinations of the level after it that the lookup could afford: median 0.514, complete in 261 of 1856

Reached by the lookup in tasks without a valid answer:

- list_functions/c002 bidir step B d_drop valid=True ["d_drop",["d_take",["input"],["d_k3",["input"]]],["d_k2",["input"]]]
- S2A:S2-A-L1-07 bidir step B d_take valid=True ["d_take",["reverse",["d_nsort",["input"]]],["d_k3",["input"]]]
- S2A:S2-A-L1-07 macfac-v1 step B d_take valid=True ["d_take",["reverse",["d_nsort",["input"]]],["d_k3",["input"]]]
- S0A:S0-A-L1-01 macfac-v1 step A reverse valid=False ["reverse",["d_nsort",["input"]]]
- S3B:S3-B-C-07 bidir step B d_take valid=True ["d_take",["reverse",["d_nsort",["input"]]],["d_k3",["input"]]]
- S3B:S3-B-C-07 macfac-v1 step B d_take valid=True ["d_take",["reverse",["d_nsort",["input"]]],["d_k3",["input"]]]
- lcb_v6/3788 bidir step A abs valid=False ["abs",["d_max",["d_scan",["unique",["input"]]]]]
- lcb_v6/3788 bidir step A d_max valid=False ["d_max",["d_scan",["unique",["input"]]]]
- lcb_v6/3788 macfac-v1 step A d_max valid=False ["d_max",["d_scan",["unique",["input"]]]]
- lcb_v6/3747 conceptgraph-v1 step A sum valid=False ["sum",["delta",["d_nsort",["input"]]]]
- S0A:S0-A-L2-11 conceptgraph-v1 step A d_every2 valid=True ["d_every2",["reverse",["d_nsort",["unique",["input"]]]]]
- mbppplus/476 conceptgraph-v1 step A add valid=False ["add",["d_head",["input"]],["d_last",["input"]]]
- list_functions/c130 bidir step A d_take valid=True ["d_take",["d_tail",["input"]],["d_head",["input"]]]
- list_functions/c130 macfac-v1 step A d_take valid=True ["d_take",["d_tail",["input"]],["d_head",["input"]]]
- list_functions/c130 conceptgraph-v1 step B d_take valid=True ["d_take",["d_tail",["input"]],["d_head",["input"]]]
- list_functions/c130 conceptgraph-v1 step A d_take valid=True ["d_take",["d_tail",["input"]],["d_head",["input"]]]
- mbppplus/620 conceptgraph-v1 step A length valid=False ["length",["adjacent",["adjacent",["input"]]]]
- S1B:S1-B-L1-12 conceptgraph-v1 step A macro valid=True ["e_scan0",["d_max",["input"]],["h_map",["subtract",["input"],["d_k3",["input"]]],["input"]]]
- mbppplus/751 macfac-v1 step A equal valid=False ["equal",["input"],["d_nsort",["input"]]]
- S0B:S0-B-L1-02 bidir step B d_take valid=True ["d_take",["d_nsort",["unique",["input"]]],["d_k3",["input"]]]
- S0B:S0-B-L1-02 macfac-v1 step B d_take valid=True ["d_take",["d_nsort",["unique",["input"]]],["d_k3",["input"]]]
- S0B:S0-B-L1-02 conceptgraph-v1 step B d_take valid=True ["d_take",["d_nsort",["unique",["input"]]],["d_k3",["input"]]]
- list_functions/c229 bidir step A d_take valid=True ["d_take",["reverse",["input"]],["d_head",["input"]]]
- list_functions/c229 macfac-v1 step A d_take valid=True ["d_take",["reverse",["input"]],["d_head",["input"]]]
- list_functions/c229 conceptgraph-v1 step A d_take valid=True ["d_take",["reverse",["input"]],["d_head",["input"]]]
- list_functions/c229 conceptgraph-v1 step A d_take valid=True ["d_take",["reverse",["input"]],["d_head",["input"]]]
- S2B:S2-B-L2-15 conceptgraph-v1 step B d_take valid=True ["d_take",["reverse",["e_scan0",["d_max",["input"]],["input"]]],["d_k3",["input"]]]
- S1B:S1-B-L2-04 conceptgraph-v1 step B d_take valid=True ["d_take",["reverse",["e_scan0",["d_max",["input"]],["input"]]],["d_k4",["input"]]]

## Growth g: candidates of a level over candidates of the level before

| levels | searches | median g |
|---|---|---|
| 1 to 2 | 4088 | 24.8 |
| 2 to 3 | 394 | 6.8 |
| 3 to 4 | 41 | 6.3 |
| last completed to the next, whole | 4224 | 17.3 |

Share of its last level that a search ran: median 0.189

## Exact lookup on failed searches (the lookup at 3 times its price; in brackets at its price)

| group | failed searches | finished their last level | one more level decided | same levels for less work, geometric mean | the same, replaceable searches only |
|---|---|---|---|---|---|
| all | 3181 | 2 | 40.1 % (55.3 %) | 2.05 (3.38) | 3.36 (7.80) |
| dev592 | 2766 | 2 | 39.8 % (55.6 %) | 2.04 (3.36) | 3.34 (7.79) |
| dev83 | 311 | 0 | 38.6 % (51.8 %) | 1.87 (3.10) | 2.90 (6.85) |
| SM55 | 104 | 0 | 52.9 % (58.7 %) | 3.17 (5.00) | 5.83 (11.73) |
| stage bidir | 483 | 0 | 95.9 % (96.1 %) | 3.36 (8.10) | 3.45 (8.50) |
| stage compose1 | 477 | 0 | 0.0 % (0.0 %) | 1.00 (1.00) | nan (nan) |
| stage conceptgraph-v1 | 930 | 2 | 36.9 % (88.7 %) | 3.30 (7.20) | 3.30 (7.20) |
| stage decompose-v1 | 460 | 0 | 0.0 % (0.0 %) | 1.00 (1.00) | 1.36 (3.58) |
| stage macfac-v1 | 481 | 0 | 97.7 % (97.7 %) | 3.38 (8.39) | 3.38 (8.39) |
| stage other | 350 | 0 | 0.0 % (0.0 %) | 1.00 (1.00) | nan (nan) |

Tasks without a valid answer in which no search generated a candidate (not in the table): 0

## Solved tasks: the operator calls of the solution, where the true pieces are known

- Calls in the solutions of 243 valid tasks: 1451, bodies of higher-order operators included.
- Calls that a recorded search could have built, each looked up by its own values: 357. Found 339, **lost 18**, stopped at the work limit 0. Deferred by a card: 0.
  - lost: ["d_every2",["d_l146380aa",["input"]]]
  - lost: ["d_every2",["d_l9cee8f2a",["input"]]]
  - lost: ["d_l9cee8f2a",["input"]]
  - lost: ["d_every2",["reverse",["delta",["input"]]]]
  - lost: ["reverse",["input"]]
  - lost: ["d_init",["input"]]
  - lost: ["d_tail",["input"]]
  - lost: ["delta",["input"]]
  - lost: ["d_tail",["input"]]
  - lost: ["d_init",["input"]]
  - lost: ["d_init",["input"]]
  - lost: ["d_tail",["input"]]
  - lost: ["d_every2",["reverse",["input"]]]
  - lost: ["reverse",["input"]]
  - lost: ["d_tail",["input"]]
  - lost: ["d_every2",["input"]]
  - lost: ["reverse",["input"]]
  - lost: ["reverse",["input"]]

## Operator cards, deferring

- True ingredients the cards defer: 143 of 7342. Examples: ['["zip",["d_init",["input"]],["d_single",["length",["d_init",["input"]]]]]', '["zip",["d_every2",["sort",["input"]]],["d_single",["length",["d_every2",["sort",["input"]]]]]]', '["d_init",["unique",["delta",["d_init",["reverse",["unique",["input"]]]]]]]', '["d_snoc",["reverse",["d_every2",["input"]]],["d_k7",["d_every2",["input"]]]]']
- Combinations the cards allow: 90.5 % (operators the search had started).
- Work until the first true ingredient, today over arm, geometric mean of 6547 targets: cards 0.95, exact lookup 9.19
- Failed searches that had finished their last level themselves (no arm gets credit there): 2 of 3181. Deferred candidates still have to run, so cards alone cannot complete a level for less.

## REJOIN

Stages replayed: 604. Any fit: 8. Last join cut by the budget: 3. Already found by an unguarded first pass (not counted): 0. Median new behaviors per stage: 379; median share of the continuation's work spent on joins: 0.128

- S3A:S3-A-L1-09 gain=True lost=False valid=True ["reverse",["d_cons",["subtract",["d_head",["d_tail",["d_scan",["input"]]]],["d_last",["d_every2",["reverse",["input"]]]]],["d_init",["reverse",["d_every2",["in
- list_functions/c123 gain=True lost=False valid=True ["d_single",["d_last",["d_take",["input"],["d_last",["input"]]]]]
- S2B:S2-B-L0-09 gain=False lost=False valid=True ["reverse",["d_cons",["d_last",["input"]],["pair",["d_last",["d_init",["input"]]],["d_last",["d_init",["d_init",["input"]]]]]]]
- S3B:S3-B-L1-09 gain=True lost=False valid=True ["reverse",["d_snoc",["d_tail",["d_every2",["input"]]],["subtract",["d_head",["d_tail",["d_scan",["input"]]]],["d_last",["d_every2",["reverse",["input"]]]]]]]
- humanevalplus/HumanEval/69 gain=True lost=False valid=False ["subtract",["sum",["d_every2",["d_every2",["input"]]]],["d_max",["d_snoc",["input"],["d_k4",["input"]]]]]
- S3B:S3-B-L1-10 gain=True lost=False valid=True ["reverse",["d_cons",["subtract",["d_head",["d_tail",["d_scan",["input"]]]],["d_last",["d_every2",["reverse",["input"]]]]],["reverse",["d_every2",["d_drop",["in
- S0A:S0-A-L1-02 gain=False lost=True valid=None 
- S0B:S0-B-L0-11 gain=False lost=False valid=True ["reverse",["d_cons",["d_last",["input"]],["pair",["d_last",["d_init",["input"]]],["d_last",["d_init",["d_init",["input"]]]]]]]
- S0B:S0-B-L2-05 gain=False lost=True valid=None 
- S2B:S2-B-L2-15 gain=True lost=False valid=True ["reverse",["d_cons",["d_max",["d_init",["d_init",["input"]]]],["d_cons",["d_max",["d_init",["input"]]],["d_single",["d_max",["input"]]]]]]

Fits of the re-join by who answers the task today: {'None': 6, 'deduce': 2}. Already answered by COMPOSE-1, so not gained: 0.

## Verdict, all tasks (724)

| FILTER: (A or B) and C | result | |
|---|---|---|
| A: one more level decided at the same work | 40.1 % of 3181 failed searches (at least 25 %) | pass |
| B: less work for the same levels, geometric mean | 2.05 times (at least 5) | FAIL |
| C: true ingredients lost | 0 of 7198 in last levels (none, at least 1000 checked), 18 in solutions (none) | FAIL |

| REJOIN: both | result | |
|---|---|---|
| tasks without an answer today that it fits, same work | 6, hidden-valid 5 (at least 5) | pass |
| solved tasks lost | 2 (none) | FAIL |

Reach signal (not part of the GO): 10 tasks without a valid answer reached with a hidden-valid program; mark 5.

## Verdict, without the 21 tasks seen in local smokes (703)

| FILTER: (A or B) and C | result | |
|---|---|---|
| A: one more level decided at the same work | 39.9 % of 3143 failed searches (at least 25 %) | pass |
| B: less work for the same levels, geometric mean | 2.04 times (at least 5) | FAIL |
| C: true ingredients lost | 0 of 7033 in last levels (none, at least 1000 checked), 18 in solutions (none) | FAIL |

| REJOIN: both | result | |
|---|---|---|
| tasks without an answer today that it fits, same work | 6, hidden-valid 5 (at least 5) | pass |
| solved tasks lost | 2 (none) | FAIL |

Reach signal (not part of the GO): 10 tasks without a valid answer reached with a hidden-valid program; mark 5.

**FILTER: NO GO**; **REJOIN: NO GO**
