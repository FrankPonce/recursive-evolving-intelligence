# MBX-A0 / MBX-S0 diagnostics: development and spent-F results (2026-12-20; LABELLED DIAGNOSTICS)

**What this is.** These are the activation-headroom (A0) and static strategy-headroom (S0) diagnostics of
`docs/research/mbx-ii-proposal.md` §5 and `docs/research/mbx-s0-strategy-headroom.md`. They ran on the shared frozen-state
harness `rei/intervene.py`, from a corrected native2 trunk under accounting v6. Development material (S0-S3) and spent
CTX-1b material (F0-F7) are reported separately. Nothing here is confirmatory, and nothing is claimed about REI's
intelligence.

**Provenance.**
- **Who ran what:** run by the main session (custodian of the spent material) on Verda; code `7c16e43`; analysis
  refined at `0739d09` (analysis only; no intervention was changed or re-run).
- **Development run:** 1 stream (S0-S3:XYZW), 56 min.
- **F run:** 2 streams (F0-F3:XYZW, F4-F7:XYZW), each family once as new and once as returning, 110 min.
- **Files:** `results/{DEV,F}/analysis.md` (refined analyzer, with numpy), `analysis_remote_as_produced.md` (the original
  remote analysis), `trunk_config.json`. Raw records and captures stay on custodian storage, under the content rule.
- **Integrity:**
  - development: 60/60 A0 and 64/64 S0 captures verified, 64/64 S0 equivalence gates;
  - F: 239/240 A0 and 235/238 S0 verified, 235/235 equivalence;
  - 0 contaminated branches and 0 errors throughout.

## A0: does better selection among stored memories recover solves?

| | development (59 binding opportunities) | F (235 binding opportunities) |
|---|---|---|
| ACT solves (hidden) | 7 | 30 |
| NONE solves | 5 | 25 |
| headroom vs NONE (activation helps at all) | 2 | 13 |
| interference (NONE solves, ACT does not) | 0 | 0 |
| headroom vs ACT (any tested 4-set) | 0 | **8** |
| SLOT-4 headroom (replacing ACT's fourth memory) | 0 | **8** (12 beneficial, 0 harmful, 4,303 neutral) |
| replacements changing work / program / hidden validity | 1,142 / 4 / 0 of 1,162 | 4,198 / 59 / 12 of 4,315 |
| replacement memory participating in the program | 1 | 5 |
| ACT exhausted its allowance | 49/59 | 195/235 |
| ACT-unsolved: unknown / ranking / search reach | 50 / 0 / 2 | 196 / 8 / 1 |

Binding opportunities exclude tasks where exact-fit recall bypasses activation (1 in development, 4 in F).

**On F, the selection headroom is real but small and narrow:**
- **Where it is:** 8 tasks, 3.4 % of binding opportunities, in 6 families (the largest, F1, has 38 %).
  - By cell: controls 6, cold start 1, learning 1, eval L3 0.
  - On A1's primary endpoint (returning-context L1-L3), the headroom is at most 2 tasks.
- **Where the useful memories sit:** deep in CTX's ranking (ranks 4-22). That is far from the top, and every one of
  the 12 beneficial replacements was found only by enumerating the slot.
- **Not predictable from the features:**
  - a ridge ranker on the MBX registry features, trained with the other stream held out, put a beneficial replacement
    first in 0 of 8 tasks;
  - its pairwise accuracy (beneficial vs other) was 94/228, below CTX's own order (115/228);
  - it overrode ACT 217 times, never beneficially (every override was neutral).
- **Not degenerate:** activation changed the work spent in 97 % of replacements, accepted programs called activated
  memories (548 anchor uses), and activation as a whole helped (13 tasks over NONE). But the fourth slot rarely
  changes what is found.
- **The binding limit is elsewhere:** ACT exhausted its allowance on 83 % of opportunities, and 196 of 204 unsolved
  tasks are unexplained by selection or by 4× search. The analyst-side diagnostic (knowledge injection, reach,
  composition) is running on Verda.
- **Wrong generalization:** 6 of ACT's 39 visible fits failed the hidden cases (F), and 1 of 9 in development; across
  all branch kinds, about 15-18 %.

**Against the development hypotheses** (proposal §5.5; never frozen, so a guide only):

| criterion | F | development |
|---|---|---|
| net SLOT-4 headroom ≥ 8 | **met** (8) | not met (0) |
| headroom vs ACT ≥ 12 | **not met** (8) | not met (0) |
| ≥ 4 families, none above 50 % | **met** (6; 38 %) | — |
| a feature ranker beats CTX on within-task recall@1 and pairwise accuracy | **not met** (0/8; 41 % vs 50 %) | not computable (no beneficial replacements) |

**A0 does not support advancing to MBX-A1.** The headroom is small, sits mostly on control tasks rather than A1's
endpoint, and is not predictable from the observable features. Per Astra's guidance, MBX-A1 is deferred, with no
synthetic rescue. The MBX implementation, encoders, learning rules and baselines are preserved for later research.

## S0 static: does a better reasoning schedule recover solves at the same allowance?

| schedule (hidden-valid solves; beneficial / harmful vs FIXED) | development (64 tasks) | F (235 tasks) |
|---|---|---|
| FIXED (incumbent BESTD) | 14 | 61 |
| DEDUCE | 14 (2/2) | 60 (0/1) |
| FORWARD | 16 (3/1) | 59 (3/5) |
| BACKWARD | 14 (1/1) | 58 (0/3) |
| MEMORY | 15 (2/1) | 60 (1/2) |
| DECOMPOSE | **17 (4/1)** | **65 (4/0)** |
| FIXED at 4× | 16 (2/0) | 65 (4/0) |
| best-schedule headroom at 1× | 4 | **7** (stratum-weighted 28.8) |
| overlap with FIXED-4× recoveries | — | 3 of 4 (schedule-only 4, 4×-only 1) |

- **Where the F gains are:** 6 of 8 families, at most 2 per family. By cell: controls 4, learning L0 2, learning L1 1;
  none on L3 or cold starts. By schedule: DECOMPOSE alone 4, FORWARD alone 2, FORWARD or MEMORY 1.
- **DECOMPOSE matches FIXED-4×'s gain (+4, 0 losses) at one allowance.** The decomposition peer, given more of the
  budget, does what four times the computation does for the incumbent.
- **Static headroom is modest:** 7 on F, just under the development hypothesis of ≥ 8. FORWARD and BACKWARD lose more
  than they gain.
- **Learning tasks are among the gains** (3 of 7 on F, 2 of 4 in development). That is where acquisition happens, so
  the cascade is the decisive S0 test: does better allocation during learning produce persistent capability? Its
  development run is on Verda now.

## Verification failures (F: 1 A0 capture, 3 S0 captures, 3 distinct tasks)

| task (stream, session) | phase | trunk vs branch |
|---|---|---|
| F6-A-L3-20 (F4-F7, s2), in both A0 and S0 | eval L3 | identical outcome (exhausted, no program); overshoot 534,632 vs 1,218,888 units; exhausted at `executions` vs `visits_logical` |
| F0-A-L2-19 (F0-F3, s0) | learning L2 | identical outcome (exhausted); overshoot 6,940,106 vs 7,624,362 |
| F1-A-L1-08 (F0-F3, s1) | learning L1 | identical outcome (exhausted); overshoot 1,355,616 vs 2,039,872 |

- **Every failure is an exhausted search with an identical outcome.** The only differences are the post-exhaustion
  overshoot and, in one task, the counter that tripped.
- **The difference is always exactly 684,256 units, which is 2 × the `visits_logical` rate.** So a fresh branch process
  and the trunk group or order the final execution's charges differently at the exhaustion point: the branch books two
  more logical visits before stopping.
- **No accepted program or hidden verdict is affected,** and these captures are excluded from the analysis.
- **Where it belongs:** this is an accounting-boundary gap (the exact stop point), handed to the main session's v7
  "exact candidate-level stop" work. It is not a reconstruction error in states or outcomes.

## Conclusions (diagnostic; for the owner and advisor)

1. **Activation selection is not where REI's real headroom is.**
   - Development: none. F: small (3.4 %), mostly on controls, deep in the ranking, and unpredictable from the features.
   - **MBX-A1 is deferred.** No further synthetic activation tuning.
2. **Strategy allocation shows modest static headroom** (F 7, development 4), led by DECOMPOSE, which reproduces 4×
   computation's gains at 1×. Some gains are on learning tasks. **The S0 cascade decides** whether this compounds
   into persistent capability. If it is positive, learned strategy allocation during knowledge acquisition becomes the
   first real MBX compartment (MBX-S1, focused on acquisition).
   *Superseded (Astra, 02:00): S1 must beat the strongest fixed schedule, DECOMPOSE, not FIXED. Static verdict:
   NO-GO for a learned controller; validate DECOMPOSE instead (`S1-READINESS.md`).*
3. **The dominant limit is beyond both selection and 4× search:** 196 of 204 ACT-unsolved F tasks. The analyst-side
   diagnostic will say how much of it is missing knowledge, compositional search, parameterization or representation.
   If both diagnostics are negative, symbolic acquisition, parameterized abstractions and compositional expressibility
   come first.
4. **An integrity item for the main session:** exhaustion-boundary accounting differs by exactly two logical-visit
   charges between trunk and fresh-process branches on 3 F tasks (outcomes unaffected).

## Analyst-side taxonomy of A0's unresolved failures (2026-12-20; LABELLED DIAGNOSTIC)

**Run.**
- Run by the main session as custodian, from `8defa0c` / `2f0b1aa`, on every binding A0 task that ACT left
  hidden-unsolved: development 52, F 206.
- The authors' reference concepts were used for interventions only, inside private branches; nothing entered REI's
  state.
- Interventions:
  - R16: ACT at 16×;
  - K_TASK: the task's own reference concepts injected as activated operators, at 1×, 4× and 16×;
  - K_ALL: all of the family's concepts.
- Integrity: 0 errors; 0 contaminated branches; every judged knowledge branch reported `hidden_uncharged = True`;
  the task's concept list (`uses`) agreed with the code wherever both existed (47/47 development, 189/189 F).
- Files: `results/analyst/{DEV,F}/analyst_summary.json` and `analysis_numpy.md`. Per-task records stay with the
  custodian.

**Primary labels** (each task also keeps all its evidence flags):

| label | development (52) | F (206) |
|---|---|---|
| knowledge-access headroom (injected concepts solve at 1×) | 18 | 44 (43 by the task's own concepts; 1 needed K_ALL) |
| combined knowledge/search headroom (concepts + 4× or 16×) | 18 | 55 |
| search-reach headroom (16× alone) | 0 | 6 (R16 flag: 3 dev, 10 F) |
| selection headroom (A0) | 0 | 3 |
| unresolved compositional limitation (chain, concepts + 16× given) | 5 | 6 |
| possible parameterization limitation (non-unary reference, unresolved) | 1 | 3 |
| genuinely unknown (unresolved; mostly non-chain references) | 10 | 89 |
| wrong-generalization flag (A0 found a visible-fit, hidden-wrong program) | 1 | 8 |
| expressibility demonstrated (some intervention found a hidden-valid program) | 36 | 108 |

**What the evidence says:**
- **Missing knowledge dominates the explained failures.**
  - On F, injecting the task's own reference concepts recovers 44 tasks at the ordinary allowance and 55 more with 4-16×
    search: 99 of 206 (48 %); K_TASK at 16× alone solves 105.
  - Among the 44 knowledge-access tasks, **41 lack at least one reference concept in REI's retained knowledge**. Among
    the 55 combined tasks, **all 55 do**. In development: 17 of 18 and 18 of 18.
  - So these are acquisition failures. In almost none was the knowledge present but simply not activated.
- **Knowledge that REI does hold is mostly general.** Coverage on F, in concept instances (of 496 across the 206 tasks): present 98, probe-supported 90,
  executable 98, searchable 52, selected 29, used 3. Only 8 concepts (development: 3) matched on the task's applied
  values but failed independent probes.
- **The access gap exists but explains little** (the funnel is over failed tasks, so low "used" is built in). About half of the concepts REI holds are not searchable in the current
  context (stored, but neither in the vocabulary nor activated), and few are selected or used. But the tasks where the
  knowledge was complete and only access failed are few (F: 3 of 44).
- **The combined class is deeper:** mean reference depth 2.9 vs 1.9 for knowledge-access tasks, concentrated on eval
  L3 and cold starts. Acquisition and more (or better-allocated) search are both needed there.
- **The unresolved block is overwhelmingly non-chain.** Of 98 unresolved F tasks, 92 have zip, concat or other
  reference shapes (development: 11 of 16). Only 1 is a chain with all concepts present. Reference shape is an
  explanatory feature, not a proof of a language limitation; ORACLE-1 found the same block unsolved.
- **Wrong generalization is a secondary target:** 8 F tasks flagged here; across A0's branches, about 15-18 % of
  visible fits fail the hidden cases.

**Implications for CTX-2 Track N** (Astra's mapping; evidence strength in brackets):

| mechanism | evidence | strength |
|---|---|---|
| **concept acquisition** (injected concepts recover failures) | 96 of 206 F failures lack a reference concept that, injected, recovers them (44 at 1×, 55 with more search); development 35 of 52 | **strongest** |
| compositional synthesis (concepts present but not combinable) | 1 unresolved chain task with every concept present; 0 combined tasks with every concept present | weak |
| multi-hole abstraction / anti-unification (similar concepts lacking generality) | 8 held concepts fail probes; near-miss concepts not measured | weak (not measured directly) |
| hypothesis discrimination (visible fit, hidden fail) | 8 tasks flagged; about 15-18 % of visible fits wrong | moderate, secondary |
| expressibility (language limits) | 92 unresolved non-chain references (zip / concat / other) | large but **unproven**; needs a dedicated analyst proof or an expressibility probe |

**Recommendation for Track N:** concept acquisition first (an ACQUIRE-1-style experiment). The combined class says
search allocation during acquisition matters too, which links to S0. Expressibility for non-chain structures (indexed
joins, binary combinators) should be investigated as the next largest block, starting with an analyst-side
expressibility probe rather than assuming the limit. Activation-side work (A1) is not indicated.
