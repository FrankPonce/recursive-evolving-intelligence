# OBSERVATORY-1 Verda run (ac716cc, Turin 16V; merged to main as 8cd2949)

Raw outputs: `results/run1/` (traces of 200 KB or more are gzipped) and `results/run1-smoke/`. The unit gate passed.

## Identity and wall overhead (dev83, work 10 s, default arm, 3 interleaved repetitions per level)
| level | rows identical to OFF | wall median (s) | overhead |
|---|---|---|---|
| OFF | yes | 71.33 | 0 |
| SUMMARY | yes | 70.69 | -0.9 % |
| DETAILED | yes | 70.81 | -0.7 % |
| DEEP | yes | 70.98 | -0.5 % |

Overhead is within noise at every level.

## MH2V.1 audit (DETAILED traces, dev592 + dev83, counts only)
- 212 episodes with a verifier handoff, covering 250 handed-off hypotheses.
- MH2 group support was lost for 201 of 250.
- Multi-source hypotheses: 217 before the handoff, 26 after.
- `group_share` equals 1/n in all 212 episodes.
- In 23 episodes, MH2's support differed between hypotheses while the verifier saw equal agreement.

This confirms the local finding at scale. MH2V.1 has gone to const-compose.

## Verifier ablations (30 episodes with at least two hypotheses; counts only)
**Score reproduction:** recorded scores were reproduced within 1e-6 in 21 of 30 episodes. The other 9 are probably due to
DETAILED rounding features to 6 decimals; that is not verified, and it is an open item.

**Features whose ablation changed the most decisions** (feature set to its training mean):

| feature | decisions changed (of 30) | mean abs delta p |
|---|---|---|
| n_higher | 6 | 0.203 |
| incumbent | 5 | 0.065 |
| group_share | 3 | 0.086 |
| route_compose1 | 3 | 0.062 |
| bias_task_nvis | 3 | 0.041 |
| agree | 2 | 0.042 |

**Hidden units whose ablation changed the most decisions** (unit zeroed):

| unit | decisions changed (of 30) | mean abs delta p |
|---|---|---|
| L0.1 | 5 | 0.072 |
| L1.0 | 5 | 0.031 |
| L1.12 | 4 | 0.047 |
| L0.27 | 4 | 0.032 |

The two agreement features, `group_share` and `agree`, do move decisions, and they are exactly the ones MH2V.1 corrupts.
