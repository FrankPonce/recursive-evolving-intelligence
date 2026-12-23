# CTX-2 material (authored, validated and sealed 2026-12-20)

Approved by the advisor (2026-12-20): 12 independently authored families for the next confirmatory evaluation, a
nested-evidence variant, and a separate pool for the native capability comparison (C2-SEALED). The implementer has not
read any task, concept or hidden case; everything below is counts and hashes.

## Confirmatory families G0-G11

- **Authors:** 3 independent Sonnet subagents, 4 families each, blind.
  - Each read only brief-v3 (sha256 `1d12c882…`, unchanged from CTX-1 and CTX-1b) and validate-v3.py (`bc16a33a…`).
  - Each family has an emphasis theme distinct from F0-F7's: runs and grouping (G0), cyclic rotation (G1), index
    arithmetic (G2), digits and moduli (G3), interleaving (G4), statistic thresholds (G5), local extrema (G6), keyed
    partitions (G7), histograms (G8), parity and sign (G9), suffix and bidirectional scans (G10), self-combination (G11).
- **Validation:**
  - 0 validator errors for every family, re-run independently by the custodian; the hashes match the authors' reports;
  - every author also passed its own curriculum script (each concept at least 4 times at level 2; at least half of
    level 3 reuses a level-2 pair);
  - level counts are 12 / 12 / 20 / 20 / 10 in both sessions of every family.
- **Materialization** (`experiments/CTX-2/materialize_nested.py`; its v3 output is byte-identical to the standard
  pipeline, checked on dev):
  - 24 sessions, 1,770 tasks;
  - 6 dropped by the standard rule (2 each in G0A, G2A, G3A);
  - 0 ineligible for the nested variants.
- **Nested evidence:**
  - `-io.json` holds 8 visible cases (the primary, v3-comparable condition);
  - `-io-v16.json` and `-io-v32.json` add 8 and 24 visible cases from the same seeded stream;
  - the first 8 visible cases and all 8 hidden cases are identical across the three conditions.
- **Sealed** under `D:\automata-eval\ctx2\` (`families`, `io`, `authoring`, `check`), outside git.

| family | family JSON | A v3 | A v16 | A v32 | B v3 | B v16 | B v32 |
|---|---|---|---|---|---|---|---|
| G0 | c0dcf768111d9a9a | 0ae4135824707ccc | c5b84e93cc45aab0 | fb901393f87e2244 | b98aea83ef9aaf19 | 9e87ce948f7ca261 | 915bca93cb5a64c8 |
| G1 | ecb6671736abb60b | 309c1c50749d2ddd | 56d3953001d4e76c | 27cf4281168cee40 | db3d3f94f5e4d64e | 812944b18f045b7b | 83cb29d7c13a65d7 |
| G2 | 0b46e1f1972eb95f | e31622074a8e11a4 | b1554c12e728dc44 | b2f3a518990fa693 | 9feb3c4622992546 | 0c5371e992eead61 | 53400bcfd0689320 |
| G3 | cf6c60c7811bfd05 | f35616f09d6cdde2 | 601ab9052b961ba3 | 52b3893c78ebdb84 | d8276a2f45fc62f0 | 9a95abd2e3acff40 | 6362bc103b72094d |
| G4 | 2196e95170cd8e13 | b2ec7692e6f56868 | 99ae20a9c8b3b775 | c7e7e1d93e766251 | 34b7dc7df8d1018f | b5263f34e3dec076 | 78fc76be62405e55 |
| G5 | 03e42209de02b987 | 047588982a79b15c | 31f987624b39e218 | 1ccbae4b5e6cc06b | 3da5f46e43c946c0 | 03587a34fee3ddd9 | def1f3c7a804dbc5 |
| G6 | 953c82ff8565f85f | 456ef7c47dbba84c | 00a8696766581520 | 88b5d6c8e067a918 | a923a9c3de8b1531 | 63eca05c9daa1a36 | 9de0ffe03e6bdb04 |
| G7 | d3cc1955847b1897 | 2523aec4fba11d25 | a04fb859018298c1 | ccda253e459bb2c6 | a2902df604a52f57 | 7a6129459ae4ac64 | f5022740493288ab |
| G8 | d5b790efdfcc85eb | 6f2935e63981fc0f | 5de2843b46c906f5 | 51f53650eced0a42 | 9d380bda635076e1 | 2c2972da1b5bcda2 | b4cde4702f3752dc |
| G9 | aad8ec66e284dd3e | 196ca361b1570136 | 4f1a37cf7a9d01c1 | 5cb3d8b5ddc6bdf0 | ab7e69c95b66a91b | e31739a42db62f03 | 0abc3ad23f632836 |
| G10 | ea0c5d0e02a5fa3d | 3b88698a798bf5b9 | 6015200d504753a9 | ff390b981d0c91e6 | f992d07722157f7e | 69a452fe7af837bc | 9bf89e47ab8f9fdd |
| G11 | a982be28673a97f7 | 769cdf93fb820125 | d690e693f36e4d20 | 8133f17c0cb94804 | 4475e2f2b6947a3c | f7f526091db52b9b | 382dbe60dd7956b4 |
(sha256 prefixes; full hashes are recomputable from the sealed files.)

**Freshness check** (blind, counts only; `D:\automata-eval\ctx2\check\cross2.py`; behavior signatures on 40 fixed inputs,
as in CTX-1b):
- **35 of 1,248 G concept tasks (L1-L3, 2.8 %)** behave identically to some task of the spent F0-F7 or dev S0-S3
  families; 25 of them match an F/S concept task. CTX-1b had 3 %.
- 5 concept-task behaviors are shared between G families.
- 347 level-0 and control tasks match an F/S task. These are basic list operations, as expected.
- The 35 ids are in `check/overlap-ids.json` (sha256 `7e09b2537920315…`). Every decision-rule sum is also reported with
  them excluded (a pre-registered sensitivity analysis, as in CTX-1b).

## Native capability pool H0-H5 (C2-SEALED)

- **Authors:** 2 independent Sonnet subagents, 3 families each, blind; the same brief and validator, with an emphasis
  on layered composition. Themes: sliding windows (H0), neighbour-conditioned rewriting (H1), segmenting with
  per-segment operations (H2), duplication and compression (H3), progressions and higher-order differences (H4), mixed
  deep pipelines (H5).
- **Validation:** 0 validator errors for every family, re-run independently by the custodian; the hashes match the
  authors' reports; the curriculum scripts passed.
  - One author noted that its level-3 reuse check is set-based: both concepts of a level-2 pair are among the task's
    concepts, not necessarily in the same nesting order.
- **Materialization:** 12 sessions, 888 tasks, 0 dropped, 0 ineligible for the nested variants; under
  `D:\automata-eval\ctx2\io-h\`.
- Used only for the prespecified native capability comparison (C2-SEALED), never for backend tuning.

| family | family JSON | A v3 | B v3 |
|---|---|---|---|
| H0 | 97b6ecb420b784bf | 18687ade665d1ae6 | 56e795f4691af065 |
| H1 | 9d9a3e7d2161040b | a5c20739672fefd2 | d20d948104561ced |
| H2 | 3ee4918176911cb6 | 4826343c79b1fc4b | e59d5f5fc914d4bd |
| H3 | e900010e6c966ecc | c2077dc000db7ad0 | 899dd08b4ae5e21e |
| H4 | 66726757b1318d63 | 596f987c4874a6b3 | 97c5faa3f67373ef |
| H5 | bca738268c901e26 | b7fe4d7ea6bffee8 | 7bf0537ca5453b1b |

**Freshness** (`check/cross3.py`, against F, S and G):
- 22 of 624 H concept tasks (3.5 %) behave like an earlier task; 17 of them match a concept task.
- 3 concept behaviors are shared between H families.
- 189 level-0 and control tasks match.
- The ids are in `check/overlap-ids-h.json` (sha256 `16febec0a46ca62f…`).

## Confirmation pool V0-V7 (acquisition and composition confirmation; authored 2026-12-20)

Approved by the advisor (2026-12-20): a separate 8-family pool. G0-G11 is not split. The pool confirms acquisition and
composition mechanisms; every mechanism that uses it is preregistered and frozen together before any access.
- **Authors:** 4 independent blind subagents, 2 families each. Each read only brief-v3 (`1d12c882…`) and
  validate-v3.py (`bc16a33a…`). Model families were varied for diversity: Sonnet (V0-V1), Sonnet (V2-V3), Opus (V4-V5)
  and Haiku (V6-V7). All are from one vendor (Anthropic), so the pool is "sealed, blind-authored", not independent.
- **Themes** are broad capability flavors, deliberately not built around any mechanism under test: ordering and ranking
  (V0), counting and frequency (V1), positional structure and alignment (V2), relations between neighbors (V3),
  conditional transformation (V4), aggregation and comparison (V5), sequence extension and generation (V6), mixed
  multi-step pipelines (V7).
- **Validation:**
  - 0 validator errors for every family, re-run independently by the custodian; the hashes match the authors' reports;
  - every author passed its own curriculum script (concepts at least 4 times at level 2; level-3 reuse of a level-2
    pair in the same session);
  - level counts are 12 / 12 / 20 / 20 / 10 in both sessions of every family.
  - Two authors note that their reuse check is set-based (both concepts appear), not nesting-order based, as one H
    author did.
- **Materialization** (`materialize_nested.py`, copy sha `d9bef697…`): 16 sessions, 1,182 tasks; 2 dropped by the
  standard rule (1 each in V3A and V3B); 0 ineligible for the nested variants.
- **Freshness check** (blind, counts only; `D:\automata-eval\pool8\check\cross4.py`, sha `b158419f…`; behavior
  signatures on 40 fixed inputs):
  - **51 of 832 V concept tasks (L1-L3, 6.1 %)** behave identically to some task of F0-F7, S0-S3, G0-G11 or H0-H5; 48 of
    them match a concept task. This is higher than G's 2.8 %, partly because the comparison set now includes G and H.
  - 9 concept behaviors are shared between V families.
  - 285 level-0 and control tasks match an earlier task, as expected for basic list operations.
  - The 51 ids are in `check/overlap-ids-v.json` (sha256 `e281f7a34152fee4…`). Every decision-rule sum must also be
    reported with them excluded, as a preregistered sensitivity analysis that never changes the verdict.
- **Sealed** under `D:\automata-eval\pool8\` (`families`, `io`, `authoring`, `check`), outside git.

| family | family JSON | A v3 | A v16 | A v32 | B v3 | B v16 | B v32 |
|---|---|---|---|---|---|---|---|
| V0 | a43059e324dc08cc | b5aa545702d87206 | f7614bf2402d78bd | 2af0eec0c11765b2 | 3acb502482094e35 | b583cb4f757099e4 | dffc96e4087683ef |
| V1 | 655bffbb87f32394 | 443f3a4e3e0e63db | a18b0d27b42c4daa | 482844f0e59ad448 | 52f70aeeb57d9962 | c885e07c889b6b6f | fff0d3d94c023e73 |
| V2 | 49226d17b3658608 | 4d48c9fd6229bd1a | 14beba9f1b9cf8cc | d332ef8fec14f9a4 | 2b5628a412587946 | b104c9d29755f987 | 89981b78a77088a2 |
| V3 | d74ef9dd945a4891 | 1260af3de4e52666 | d7bf2bf09b6ed573 | 8dd4dad28a9820d4 | ee4d47bf800fcc0f | 8c4449a7a3dd012b | 608ecb4883418d84 |
| V4 | 88d0ff498a70659e | 60d696f746598716 | 7de8578a560fe56a | 8b3516ecdefaf8e4 | e5db3b8a00fccce9 | 2f5f61ce35fd59fb | 028b73148455a5f7 |
| V5 | 406b6aea0c3af813 | 4b5f81f33d3549b8 | 3983ad21bfa9c01f | 84cdb78efc78b337 | de2587a5b1b30a1d | 0bed0e5f8c96e234 | f65a8b52657c41c7 |
| V6 | 9a708515d6c59795 | fce4028164347db2 | 54cfd752573b7be1 | 50a03ced96b072e5 | 2acfe974c1bc7f4d | 5f7778d584d939aa | a0545f31260225ff |
| V7 | 236fec8c6b307cb0 | 890682ec2bc7acd9 | 8454af8dbfe275ac | 3c9c2f5ccfe19987 | eb1c3b8df7911022 | 372d46c666750be3 | 1d5c291a39e8211e |
(sha256 prefixes; full hashes are recomputable from the sealed files.)
