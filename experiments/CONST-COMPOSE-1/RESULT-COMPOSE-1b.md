# COMPOSE-1b result: PASS on the frozen primary (development screening)

**Labelled:** development screening.
- **Primary material:** spent CTX-1b F, all eight families, 16 sessions, 1,184 tasks; custodian-run, aggregate results
  only.
- **Secondary material:** the 592 development tasks, reported only.
- **Rule:** `docs/research/compose-1b-prereg.md`, frozen at 5019a81 with Astra's corrections, before any
  implementation result; applied by `gates_1b.py`.
- **Code:** c870051; accounting v7; Python reference backend; static screen (fixed pre-task state, each task in its
  own exam, 10 s).
- **Run:** Verda 64 cores, 36 min, all modes completed, launched by the main session.
- **Committed counts:** `results/c1b/gates-{F,dev}.json`, with per-task lists removed from the F file (aggregate only).
  Rows stay custodian-side.

## Verdict on spent F: PASS (all four binding gates)

| binding gate | verdict | numbers |
|---|---|---|
| I. Integrity | pass | B0 = OFF 1,184/1,184; exam fingerprints unchanged; max overshoot 1.05 × 10⁸ units (bound 1.09 × 10⁹); completion 100 %; determinism P-1b 296/296 |
| II. Mechanism | pass | P-1b 258 vs max(B0 232, B1 250) = **+8**. Per family vs B1: F0 +1, F1 +3, F2 +1, F3 +1, F4 +1, F5 +2, F6 0, F7 −1. WF delta vs B0 **+2, at the limit** (19 vs 17). Losses vs B0: 1 |
| II. Partial lookup adds | pass | P-1b vs P-SW net **+6** (6 gains, 0 losses), no regression |
| II. Memory guard | pass | median tracemalloc peak 9.3 MB (P-1b) vs 10.9 MB (B0); max 24.8 vs 30.3 MB |

**Descriptive (not gates):**
- P-1b vs P-SWP, the pairing reference: 258 vs 252, with median units on tasks both solve within 1 %.
- Partial-lookup work, totals over F:
  - 3,490 candidate branches with constraints and 135,116 forced positions;
  - 2,600 posting entries read and 156 constraint comparisons;
  - 11 survivors, all verified; 666,615 index entries.
  - Observed lookup work is **0.55 % of the worst-case bound** (|pool|² summed per run, 499,750). Forced positions
    were highly selective on F.
- Peak RSS: **uninformative.** It is a process high-water mark, every worker ran every arm, so all arms report the
  same 118 MB. A per-arm RSS needs arms in separate processes (`--by-arm`).
- B1 + P-1b: 267, +17 over B1 (reported interaction).

## (a) Where the gains are: level-0 and control tasks, not concept tasks

**All 6 partial-lookup gains on F (P-1b vs P-SW) are level-0 or control tasks:** F3-A-L0-12, F3-B-L0-06, F4-B-L0-12,
F5-A-C-04, F6-B-L0-08, F7-B-L0-08.
- In total P-1b has 11 partial-route solves on F: 10 hidden-valid, all of them L0 or control tasks.
- The only concept-task partial solve, F3-B-L1-08, is a visible fit that is **hidden-wrong**: it is the +1 in the WF
  delta that keeps the mechanism gate at its limit.

**H by level** (hidden-valid; WF in parentheses):

| arm | L0 | L1 | L2 | L3 | control | total |
|---|---|---|---|---|---|---|
| **F (primary)** | | | | | | |
| B0 | 143 (7) | 18 (6) | 1 (3) | 1 (1) | 69 | 232 (17) |
| B1 | 143 (7) | 24 (7) | 4 (3) | 3 (1) | 76 | 250 (18) |
| P-SW | 147 (7) | 31 (7) | 2 (4) | 2 (1) | 70 | 252 (19) |
| **P-1b** | 152 (7) | 31 (7) | 2 (4) | 2 (1) | 71 | **258 (19)** |
| P-SWP | 147 (7) | 31 (7) | 2 (4) | 2 (1) | 70 | 252 (19) |
| B1+P-1b | 151 (7) | 34 (8) | 4 (4) | 3 (1) | 75 | 267 (20) |
| **dev (secondary)** | | | | | | |
| B0 | 72 (5) | 14 (1) | 4 | 0 (1) | 24 | 114 (7) |
| B1 | 73 (5) | 19 (1) | 5 | 0 (1) | 29 | 126 (7) |
| P-SW | 76 (5) | 24 (1) | 5 | 0 (1) | 26 | 131 (7) |
| P-1b | 76 (5) | 26 (1) | 7 | 0 (1) | 32 | 141 (7) |
| P-SWP | 76 (5) | 24 (1) | 5 | 0 (1) | 28 | 133 (7) |
| B1+P-1b | 75 (5) | 27 (1) | 8 | 0 (1) | 37 | 147 (7) |

**Readings:**
- **Against B1 on F,** P-1b's +8 comes from L0 (+9) and L1 (+7). The L1 gain belongs to COMPOSE-1 in general: P-SW
  already has it. On L2 (−2), L3 (−1) and the controls (−5), P-1b is behind B1.
- **Partial lookup itself (P-1b − P-SW)** adds only L0 and control solves on F: element-wise max, min or product of two
  branches.
- Dev, secondary and reported only: partial vs P-SW +10, spread over L1, L2 and controls.

## (b) Static passes have not survived trajectories tonight

- Two static Stage A passes failed their Stage B trajectories against B1 tonight:
  - LANG-2b I1;
  - CONST-1 (`RESULT-CONST-1-STAGE-B.md`): every K arm beat B0 but none beat B1, and B1+K-SABC fell below B1 on dev,
    which a post-hoc diagnostic attributes to interference from acquired knowledge.
- **This PASS therefore licenses only a COMPOSE-1b Stage B preregistration** (trajectories vs max(B0, B1), v7), drafted
  in `docs/research/compose-1b-stageB-prereg.md`. It is **no adoption claim.**
- Two features of this result make Stage B a real test:
  - the mechanism gate passed at its WF limit;
  - the gains sit on L0 and control tasks, while B1 keeps an edge on L2, L3 and controls.
