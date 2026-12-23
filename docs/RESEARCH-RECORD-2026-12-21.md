# Research record: state of REI on 2026-12-21 (main `a8bc482`; evening update at main `f2e9a1b`)

**Status 2026-12-22 (main `0370e3f`).** This record describes 2026-12-21 and is kept as written, with dated
annotations. Since then: the scoreboard of record went to 243 / 9 after the audit fixes (section 7) and then to
**246 / 9** under accounting `v8+graph0` (PEER-METER, section 8: +3 on development material, partly from computation
no longer charged; lifelong adoption decided after the result). Several counts and wall-clock gates were corrected
(section 7), and the results of 2026-12-22, mostly negative, are in section 8 (updated at main `943138c`).

An accurate record of what changed between 2026-12-20 and 2026-12-21, written from the committed records only: main's
`docs/status/2026-12-20-day.md` (sections 5-16; section 17 for the evening update), main's merge commit messages, the experiment records named below, and
`third_party/README.md`. **Everything here is development evidence**: development material (dev592, dev83, SM55) or
generated tasks. No sealed test set was run in this period, and no claim is made beyond these numbers.

## 1. Defaults and scoreboard (main `f2e9a1b`, evening of 2026-12-21)

**Single-shot default** (`Rei(mode='single-shot')`): the integrated profile (I1/M2r + K-SABC + P-1b + W2 + seqtypes
strings), plus the routed state-machine specialist D_COVER4, candidate diversity with verifier rerank (MH2V), the taught
store (TEACH v1), learned operand selection on leftover allowance (NC2 v2, per-task seed) and, since the evening,
learned computation selection (META1V2: a learned policy that skips MH2's extra hypothesis generation where it is
unlikely to help, with a per-Rei work bank that spends the saved work on tasks still searching). On multi-core layouts without a work meter,
a single-task portfolio with the MH2V selector is used (`REI_PORTFOLIO=auto`); under a work meter it stays serial.

**Lifelong default** (`Rei()`): DECOMPOSE + STORE-1 + TEACH (gated) + LIB-BOUND.

**Engine defaults:** limits profile seq-8192 (accounting v8; 8,192 items and characters; fuel 65,535), compact native
cache, string operators in Rust, adaptive batching (`REI_PARALLEL_BATCH=auto`, a search batches only when its inputs
average at least 16 elements). `REI_LEGACY_DEFAULTS=1` restores the earlier behavior; `REI_LIMITS=legacy-256` restores
the v7 limits.

**Scoreboard, single-shot, work budget 10 s** (hidden-valid / wrong fits):

| set | hidden-valid / wrong fits | note |
|---|---|---|
| dev592 | 183 / 2 | development families (182 / 2 before META1V2) |
| dev83 | 25 / 6 | 77 tasks scored natively (Qwen's comparison used 72) |
| SM55 | 36 / 1 | state-machine development tasks |
| **total** | **244 / 9** | 243 / 9 before META1V2; 207 / 12 on the morning of 2026-12-21. [2026-12-22: 243 / 9 after the audit fixes (section 7); **246 / 9** of record under `v8+graph0` after PEER-METER (section 8)] |

Wall budget 10 s, dev83: median of three runs 31 (wrong fits 11). Before META1V2 the same 31 was partly an arm-order
artifact (section 3); in META1V2's confirmation, with the arm order rotated, the default without it scored 30 in all
three runs and the default with it 31 in all three (`experiments/META-1/RESULT-DEFAULT.md`).

**Lifelong, 8 dev592 streams:** TEACH raised exams 130/8 → 134/8; LIB-BOUND, confirmed on the then-current default,
raised exams 379 → 409, learning solves 861 → 915 and lowered lifelong wrong fits 86 → 65 (these two use different
counting windows; see each record).

## 2. Mechanisms adopted or kept off, with frozen rules and numbers

Each was judged by a rule frozen before its results. "Screen" and "confirmation" are separate runs.

| mechanism | status | frozen rule (short) | key numbers | record |
|---|---|---|---|---|
| Integrated single-shot profile (P0) | **default** | keep if hidden-valid not lower, wrong fits within limit | combined 742: 198 → 216, wrong fits 14 → 15 | status §6; merge `99908bc` |
| Lifelong DECOMPOSE + STORE-1 (P0) | **default** | trajectories vs legacy | exams 134 → 189 of 1,792, wrong fits 18 → 14 | status §7 |
| seq-8192 / v8 limits | **default** | keep if hidden-valid not lower, wrong fits +2 at most | identical solves under both profiles (175/2, 20/10, 12/0); about 1.4 % slower on short inputs after SEQ-MEM | merges `39ecef6`, `802f2fd` |
| Compact native cache (SEQ-MEM) | **default** | rows identical | stress peak RSS 6.46 GB → 1.35 GB; rows identical | `802f2fd` |
| String operators in Rust (SEQOPS-NATIVE) | **default** | 0 mismatches, rows identical | 9,312,952 calls, 0 mismatches | `3d6c96b` |
| PARALLEL-C batching | adaptive default (PARALLEL-ADAPTIVE) | default-on rule (a)-(d) | short x0.998, long x2.29 at 4 threads; no current benchmark search reaches 16 elements, so benchmark rows are unchanged | `b36ecf7`, `e1d975a` |
| COVER-4 routed state-machine specialist | **default** | frozen specialist rule | routed SM 35 / 1 / 18 vs 11 / 0 / 43; non-routed 670/670 rows identical; total 207/12 → 231/13 | `f391fe0`; `experiments/COVER-4/` |
| MH2V candidate diversity + verifier rerank (P1) | **default** | screen PREREG2, confirmation CONFIRM.md | total 231/13 → 235/9; dev83 20/10 → 24/6; no losses | `cb3bee0`; `experiments/CANDIDATES-P1/` |
| TEACH v1 taught store (P4) | **default, both profiles** | frozen PREREG | single-shot 235/9 → 241/9; lifelong 130/8 → 134/8 | `b3c76dc`; `experiments/TEACH/` |
| Portfolio with MH2V selector (P2+P4) | **default on multi-core, wall only** | frozen rules | wall dev83 31/11 → 35/10, dev592 193/5 → 196/5 | `324b5e0`; `experiments/SCHEDULER/` |
| Budget-preserving scheduler, specialists through it | scheduler default with no specialist; COND through it **not adopted** | rows identical; COND −1 / −1 | | `324b5e0` |
| NC2 learned operand selection (CrossBeam-style) | opt-in at `1e3e9e7`, then **default** at `a8bc482` (v2, leftover allowance only) | PREREG4, wall gate on median of three | work 241/9 → 243/9, no work losses; wall neutral (section 3) | `1e3e9e7`, `a8bc482`; `experiments/NEURO-C2/`; PREREG4/RESULT4 on const-compose `42faccd` |
| LIB-BOUND (lifelong) | **default, by owner decision** | per-stream allowance of 1 missed (one stream −2) | exams 379 → 409, learning 861 → 915, wrong 86 → 65 | `6e268f6`; MBX `d4ab15d` |
| P3 VERIFIER alone | parked (used inside MH2V) | | run 1 dev592 175 → 166; run 2 175 → 173 | `experiments/VERIFIER/` (verifier-p3) |
| TYPED-SYNTH | off | single-shot ties; lifelong one loss | single-shot equal on every set; lifelong 185/10 vs 182/13 | typed-synth `ba6bf74` |
| NEURO-A operator prediction | parked | wall gate | work 217/13, wall −2 (displacement) | neuro-a `d903011` |
| Fast NEURO-B (GUIDE-1, BUSTLE batching) | off | | 266/20 vs 265/19; dev83 −1 from displacement | neurob-fast `614d940` |
| MULTIHYP-2 (PCCoder widening) | off | | 235/9 vs 234/10 | multihyp2 `884abf6` |
| DREAM-2 targeted study | off after 2 iterations | one-iteration limit | single-shot dev592 +6 / +4; wall dev83 −1 | dream2 `30a7694` |
| P6 vocabulary | off | | lifelong 1240 → 1267 but wrong fits up; single-shot lower | vocab-p6 `105c4f3` |
| COND-1, COVER, MULTIHYP (as universal extras) | off | each adds wrong fits on dev592 | e.g. COVER +10 / −1 on 592 with +4 wrong fits | status §5-6 |
| PARALLEL-B portfolio without selector | superseded | | wall +2 dev83, dev592 wrong fits 5 → 8 | parallel-b `ea3c5a0` |
| VOCAB-P7 (DreamCoder-style compression) | **off, closed** | frozen in its PLAN.md; last iteration in PLAN-LB.md | first run: dev592 S1 40/0 → 39/1, S2 43/0 → 46/2, S0 49 → 52; dev83 24/6 → 25/6; lifelong 1240/86 → 1299/81 but S0 388 → 381; single-shot wrong fits 20 → 24. Last iteration on LIB-BOUND: 1595 → 1589; SM55 36 → 29 (phase split) | code `794fbdb`, record `f0b05de` on `claude/vocab-p7`; last iteration `43cf243` on `claude/vocab-p7-lb` |
| META-1 computation selection: MH2 policy + suite-level work pool (META1V2) | **opt-in** (adopted under its rule; the pool needs a suite-level ledger, so a default needs a lifecycle budget design) | PREREG2: six conditions at matched work and matched latency (wall median of three) | work 243/9 at 5,749 s-eq → 244/9 at 5,710 (−0.7 %); wall dev83 median 30/11 in 490.1 s → 30/11 in 480.8 s | const-compose `7609a58`, record `624e382`; `experiments/META-1/` (Stages A/B `3def95b`) |
| META1V2 with a per-Rei work bank, in the default | **default** (evening) | PREREG3: five conditions (total work not higher, no set lower, wrong fits not higher, median wall not higher, median wall hidden-valid not lower), arms rotated | work 10 s 243/9 → 244/9 at −0.9 % work units; dev592 182/2 → 183/2; wall dev83 median 471.0 s / 30 → 456.8 s / 31 (three runs each) | `experiments/META-1/RESULT-DEFAULT.md` |
| META-1 Stage C (MH2 policy v1 at a uniform 13 s allowance) | off | PREREG Stage C, six conditions | 245/12 at +13 % work; dev83 25 → 23 and wrong 9 → 12 (MH2's wrong-fit protection skipped on c070 / c116 / c026) | const-compose `b4fb056`, record `04c2edc` |
| META-1 P5 / P5b reflexes (learned applicability models; a familiar memory runs as a checked step before search) | **off, closed** | frozen in PLAN-P5.md (P5b: P5's one remaining iteration) | P5: 2 activations; P5b: 23 activations, 5 incorrect; lifelong 1324/65 → 1322/66; work −0.7 %; 25.3 → 1.1 ref s on the activated tasks | `05ea7f2` on `claude/meta1-reflex` |
| MH2V.1 (verifier sees MH2's whole group support) | opt-in | frozen PREREG, wall median of three | work 241/9 = 241/9 (tie); wall dev83 median 30 → 32, wrong 11 → 10 | mh2v1 `9a86a7a`, record `6d1f150` |

Separate deliverable, not part of the benchmark solver: **EDEN-0** (`8df7d62`): a symbolic microworld and
`rei/worldmodel.py` (learned executable transition models, active exploration by hypothesis disagreement, planning
with replanning). Frozen RULE-2 on fresh families: active vs random exploration, median interactions to learn the rules
25 vs never (61); goal on layout A 12/12 vs 1/12; transfer to a new layout B 12/12 vs 0/12. Development material.

Further deliverables merged on the evening of 2026-12-21 (status section 17; each is development evidence, and none
changes the benchmark scoreboard):

- **CS-1, the first algorithm lesson** (`experiments/CS-1/`, frozen `PREREG.md` at `76e3f79`, Verda record `d9f9ef5`):
  **teaching gain established** under the frozen rule. The developer supplied types, 6 worked cases, one worked trace,
  the update law and a loop form with a new general operator (`e_zscan`); REI checked the law on the trace,
  rediscovered it independently, found the initial state and the two streams by its own search, assembled and stored a
  procedure. On 10 fresh composition tasks: BASE 1, hand-installed procedure (FIXED) 4, taught (TAUGHT) 4; 1 wrong
  fit in every arm, none on distractors from the procedure; the ablation with the procedure removed fails on each new
  solve; one composed program exported to standalone Python passes 25/25 hidden cases. The lesson is developer
  teaching, not autonomous discovery; it runs behind `rei.lesson.educated()`, off by default.
- **EDEN-1** (`experiments/EDEN-1/`, frozen `RULE-TRANSFER.md`): REI in the recovered continuous world of the original
  Ex Nihilo EDEN (object permanence, a push rule from competing hypotheses, persistent headless life with
  checkpoints, simple UIs), and **concept transfer** between mechanisms: after living mechanism A once and abstracting
  its own model into code-free relations, REI identified a new mechanism B (a latching plate that raises a bridge; new
  codes, actions, geometry and update rule) in a median of 16.5 interactions against 28 for a fresh learner (5 of 12
  fresh never identified it), families 61-72; rule passed, determinism reruns identical. The schema did not speed
  identification of the whole model (median 27 vs 26.5). Unlike EDEN-0's layout transfer, this is transfer to
  different dynamics, between two hand-designed mechanisms of one kind.
- **EDEN-3D** (`experiments/EDEN-3D/`, frozen `RULE-VISUAL.md`): the Ex Nihilo Godot planet driven live by REI's world,
  REI's own offscreen eye, a generic perception interface and a small visual learner. **The visual result is
  fragile.** The judged run passed its frozen rule (ring chosen 20 of 24 with marks, 14 of 24 with marks covered).
  A confirmation with the same seeds, identical except that the eye rendered offscreen without anti-aliasing (a
  change made after the judged run), fell to chance: 12 of 24. The learner fell back on a side cue that was constant
  during teaching. A fix (anti-aliasing offscreen) is untested, and the live eye test fails on the owner's laptop
  (a port clash with a leftover host, or an eye stall).
- **LIQUID-1** (`experiments/LIQUID-1/`, frozen `PREREG.md`, Verda run at `6319920`): **do not advance.** A
  closed-form continuous-time network (CfC-32) for object permanence failed four of five conditions: pooled median
  error 3,433 mm against 1,775 for the geometric baseline; worse than GRU (2,413) and LSTM (2,574); 4,551 mm on the
  planet against 1.5 mm geometric. The learned models were about 4 times better than the geometric baseline on long
  occlusions (median 5,780 vs 22,861 mm).
- **Observatory** (`experiments/OBSERVATORY/`, merged as `8cd2949`): opt-in reasoning traces; rows identical with
  tracing off and at every level on dev83 (work 10 s), wall overhead within noise. It is instrumentation for
  inspecting computations REI already performs, not a self-report.

## 3. Methodology in force

- **Rules frozen before results** for every screen and confirmation (PREREG / RULE / CONFIRM files).
- **Bounded fix iterations:** a mechanism that fails its rule gets a limited number of fix iterations, recorded as such
  (COVER-3 was COVER's one further iteration; DREAM-2 was set aside after its second), rather than open-ended tuning on
  the same development material.
- **Wall-clock gates use the median of three independent runs per arm** (owner, 2026-12-21), because a single wall
  run swings a task either way (NC2's opt-in confirmation failed a single-run wall gate by one). [2026-12-22: the
  three runs of NC2 run 4, MH2V.1 and META1V2 repeated one arm order and were not independent; section 7.]
- **Arm-order artifact on dev83:** `list_functions/c179` is solved by the ordinary solve whenever an arm runs second
  (NEURO-C2 RESULT4), so a one-task wall difference on dev83 can be position, not mechanism.
- **Specialists may advance on targeted gains** (recovery directive): COVER-4 was judged on its routed tasks, with
  its non-routed rows checked identical (670/670).
- **Owner trade-off decisions are recorded as such:** LIB-BOUND was adopted although one stream (ZYXW) fell by 2, beyond
  the frozen per-stream allowance of 1 ("+30 is a lot, enough to make up for the extra bad one").
- **Architecture restrictions revised** (owner via Astra, 2026-12-20): neural and pretrained models are allowed; external
  coding models only as offline teachers (an "Educated" profile; the "Autonomous" profile stays self-acquired); no
  proprietary dependency at inference.
- **Recurring failure modes found:** budget displacement (a new stage shrinks the baseline's shares), limits of
  candidate generation, learning-history interference in lifelong runs, and non-inert fallbacks leaving state.

## 4. Borrowed algorithms and REI's own contributions

From `third_party/README.md`: external algorithms are adapted with the source and license recorded.

| source | license | status | what is borrowed | what is REI's |
|---|---|---|---|---|
| CrossBeam (google-research/crossbeam, pinned `c43cb52`) | Apache-2.0 | adapted in `rei/neuro_c2.py` (NC2); algorithms reimplemented in Python, no code copied | per-operator proposals of argument tuples, beam search with type masks, UniqueRandomizer sampling without replacement, on-policy trace training | REI's value pool, BUSTLE-style property and encoding features instead of neural embeddings, a linear per-(operator, position) scorer trained with numpy, work-charged proposals, running only after the ordinary solver; no CrossBeam checkpoint or dataset |
| DreamCoder (ellisk42/ec) | MIT | `cb0e63f` (row on `claude/vocab-p7`, not merged) | fragment-grammar compression scoring, recognition on dreamed tasks | adapted in `rei/compress.py` on that branch (VOCAB-P7, kept off) |
| BUSTLE (google-research) | Apache-2.0 | `d08baa7` (on `claude/neurob-fast`, not merged) | batched intermediate-value scoring, property signatures | fast NEURO-B on that branch, kept off; BUSTLE-style property features are also used in NC2 on main |
| PCCoder | MIT | `5bb19f8` (on `claude/multihyp2`, not merged) | progressive widening (complete anytime beam search) | MULTIHYP-2 on that branch, kept off |

REI's own mechanisms in the defaults (the record names no external source for them): the integrated profile's stages
(body induction I1, constant handling K-SABC, composition P-1b), STORE-1 translation, COVER-4 routing, MH2V's candidate
diversity, TEACH's self-solved taught store, LIB-BOUND, the work-budget accounting and the native core.

## 5. Negative results in this period (kept as results)

P3 VERIFIER alone (abstention lost correct fits); TYPED-SYNTH (ties, one lifelong loss); NEURO-A (wall −2); fast
NEURO-B (displacement); MULTIHYP-2 (picked truncation variants); DREAM-2 (off after two iterations); P6 vocabulary
(wrong fits up); VOCAB-P7 first run (one set, one lifelong family and single-shot wrong fits failed); COND-1 / COVER / MULTIHYP as universal extras (wrong fits on dev592); COND through the scheduler
(−1 / −1); NC2's first confirmation (single-run wall gate missed by one); P3's generated calibration did not transfer; META-1 P5 / P5b reflexes (closed, 5 of 23 activations
incorrect); VOCAB-P7 on LIB-BOUND (closed; SM55 36 → 29); LIQUID-1 (CfC below geometric, GRU and LSTM baselines; do not
advance); EDEN-3D's visual confirmation at chance (12 of 24) after a renderer change; META-1 Stage C (a uniform 13 s allowance matched on generated tasks overspent dev by 13 %, and skipping MH2 removed its wrong-fit protection).

## 6. Open caveats

- **Development results only.** No sealed test set was run in this period; CTX-2 Track R is frozen and not yet run.
- **No matched language-model comparison yet.** Earlier dev83 numbers (REI 30-32 of 83 under a wall budget against
  Qwen3.5-2B thinking at 21 of 72) are not matched: the denominators differ (77 scored for REI, 72 for Qwen), as do
  information and compute. The matched write-up belongs to the EXT-3 session. [2026-12-22: the denominators do not
  differ; see section 8 for the paired figure and everything that must travel with it.]
- **Learned components now exist in the defaults:** a small MLP verifier (MH2V, `rei/verifier_model.json`) and a
  linear operand scorer (NC2, `rei/neuro_c2_model.json`), both trained offline on generated tasks and run in the
  standard library. Statements that REI's core has no neural training are out of date.
- **Accounting:** charged units still depend on the worker count through the first task's lazy memory load (SEQ-MEM,
  open item). Different defaults sit on different accounting versions (v7 legacy-256, v8 seq-8192); results are labelled
  with their version.
- Several adopted gains are small (+1 to +6 tasks) on development sets that the mechanisms were developed on.
- **Open items (status section 17, not started):** lifecycle-level checks of META1V2 outside the benchmark harness;
  EDEN-3D: rerun the visual task with the anti-aliased offscreen eye, find the eye stall, verify the web build, a
  CPU-only eye benchmark; a LIQUID-1 hybrid (geometric for short gaps, learned for long ones); CS-1's next lessons
  (index of maximum, k inside loop bodies); the matched Qwen comparison; a sealed confirmatory run (owner decision).

**Correction, 2026-12-22.** The P0 and ext3bench counts quoted in this document include 6 smoke tasks per set counted twice; corrected counts and unchanged verdicts are in `experiments/EXT-3/P0_ERRATUM.md` and `BENCH_ERRATUM.md`. REI and Qwen3.5-2B ran the same 77 tasks (72 scored), so the denominators do not differ: see `experiments/EXT-3/QWEN_PAIRED.md`.

## 7. Corrections and audit, 2026-12-22

Sources: `docs/audit/2026-12-22-full-audit.md`, the errata named below, `experiments/AUDIT-FIXES/`. The originals stay
as written.

- **Smoke rows counted twice** (`experiments/EXT-3/P0_ERRATUM.md`, `BENCH_ERRATUM.md`): the sets have 592, 77 and 55
  tasks (724), not 598, 83 and 61 (742). P0 combined, recorded -> corrected: NEW+ALL 198/14 -> **190/11**, profile
  216/15 -> **207/12**, profile + COND + MULTIHYP 227/16 -> **217/13**, profile + COVER + MULTIHYP 231/19 -> **222/16**.
  ext3bench: NEW + ALL 190/14 -> 183/11 on 669. No verdict changes. "83-task set" means 77 tasks, 72 with hidden cases.
- **Wall-clock gates** (`experiments/NEURO-C2/ERRATUM-WALL.md`, `MH2V1/ERRATUM-WALL.md`, `META-1/ERRATUM-WALL.md`): the
  three wall runs repeated one arm order, so the median of three measured one comparison three times; the "+1" is
  `list_functions/c179`, an arm-position effect. Work-budget verdicts do not depend on this.
- **EDEN-0** (`experiments/EDEN-0/ERRATUM.md`): RULE-1's ACTIVE median is **33**, not 31; the verdict stands. Rule,
  runner and results of EDEN-0, EDEN-1's concept transfer and EDEN-3D lesson 1 each arrived in one commit, so the freeze
  order cannot be shown.
- **TEACH** (`experiments/TEACH/ERRATUM.md`): its families were written from dev83's failures, and no dev83 gain was
  measured (24/6 both ways); dev83 is not evidence for TEACH, nor for META-1 and NEURO-C2 training tasks drawn from the
  same families.
- **Audit fixes** (`experiments/AUDIT-FIXES/`, ledger rows): exam results had come to depend on worker count and task
  order (META1V2's work bank, the lazy memory load), result rows lacked commit and native build, a checkout without the
  native build silently ran Python, and the determinism gate did not cover the default profile (audit D6 to D9). Gate
  run 1 (`a1f43ba`) **FAILED**: 1,596 single-shot row differences, all in one recorded process-wide counter
  (`nc2.proposals0`); outcomes, programs and units identical. Run 2 (`6a1a258`) **PASSED**: 0 differing rows in 11
  comparisons (724 single-shot, 640 lifelong). **Scoreboard of record, work 10 s: 243 / 9** (dev592 182/2, dev83 25/6,
  SM55 36/1); the lost task was solved before only with 0.133 s of bonus saved on earlier tasks.
- **Other audit findings that bear on claims:** of 183 dev592 solves, 164 came from three developer-written stages and
  11 from memory and recall; by level 96/96, 35/96, 9/160, 0/160. From 207 to 244, +24 is the state-machine specialist
  on SM55, whose router selects 54 of its 55 tasks and 0 of the other 669; the rest is about +13 on 669 tasks in steps
  of +1 to +6 on the same three sets. AB-2's interval is a task-level bootstrap; by family the sign test gives
  p = 0.0625, and the one-step library solved what no library solved. "Independent" was used for same-vendor sealed
  sets in several records (`docs/methodology.md` defines it; the paper does not use it for them). 2,658 sealed tasks
  (G0-G11, H0-H5) remain unused.
- **Adoption score** (`docs/methodology.md`): from 2026-12-22, new plans use score = extra right - 2 x extra wrong,
  with the minimum fixed before any result (usual +5 on the 724 single-shot tasks, +3 for a repair; no set below -2).
  The owner proposed judging wins against losses and left the choice of rule to the main session, which set this form
  after PEER-METER's numbers were known. Rules frozen earlier stay as written.

## 8. Results of 2026-12-22 (development; each judged once under a frozen rule)

| experiment | verdict | numbers | record |
|---|---|---|---|
| ORACLE-2 | **BUILD** | own concepts open 300 of 409 failed dev592 tasks (73.3 %); placebo 1; wrong fits 2 -> 11; an upper bound on perfect teaching, not evidence REI can name or learn the concepts; 257 of the 300 need a concept whose own task REI fails | `experiments/ORACLE-2/RESULT.md` |
| ASK-1 pre-test | **GO, exactly at the threshold** | examples alone: 4 of 12 held-back concepts in one cell of 12 (8 cases, 600 s); no other cell above 3; more cases never helped; these 4 could open at most 100 of ORACLE-2's 300 (43 need none of them) | `experiments/ASK1-PRETEST/RESULT.md` |
| ASK-RETRY | **ASK DIRECTLY** (needed 10 %) | 15 of 410 failed tasks open at 6x work (3.7 %, 2.2 to 5.9 %), 2 new wrong fits; random 50 at 600 s: 2 | `experiments/ASK-RETRY/RESULT.md` |
| ASK-SPEC | **NO-GO** | derived specs match the missing concept on 25 of 300 (8.3 %, needed 30 %); specs found on 83.5 % of not-opened vs 85.3 % of opened failures | `experiments/ASK-SPEC/RESULT.md` |
| FAILURE-PROFILER | **not useful for finding missing concepts** | "search ran out" on all 410 failures; agreement with ORACLE-2 109/409, kappa 0.00 | `experiments/FAILURE-PROFILER/RESULT.md` |
| ONE REI | **FAIL** (needed +20) | dev592 L2+L3 9/1 -> 16/1 (+7, 0 losses; L3 0 -> 0); off by default, code opt-in | `experiments/ONE-REI/RESULT.md` |
| POOL-SIGN | **KEEP OFF** | 268/14 both arms on 754 tasks, same program on all; only 4 tasks with a negative visible input; the two arms shared one META1V2 work bank (SM55 37 vs 36 elsewhere) | `experiments/POOL-SIGN/RESULT.md` |
| CURIOSITY check | **GO under its rule, signal not usable** | 19/21 practiced topics moved (cost 0.18 %); round 1 scores 0 by construction (empty library); without that step 3 of 21 move | `experiments/CURIOSITY/RESULT.md` |
| FILTER-1b / REJOIN | **NO GO, both** | FILTER: A 40.1 % passes, B 2.05x (needed 5x) fails, 18 of 357 solution calls lost; REJOIN: 5 new hidden-valid but 2 solved lost. After the verdict the 18 lost calls were traced to a defect in the check (one memo shared between targets), 18 of 18; the frozen verdict stands | `experiments/FILTER-1b/RESULT.md` |
| CURRICULUM-2 | slice **PASSED** 4/4; full **FAILED** (2 of 5) | 80 blind problems: TAUGHT 18 vs BASE 15 (needed +10), PLACEBO 10; compositions 8 vs 3 of 32 (descriptive); dev592 131 -> 108 (5 gained, 28 lost); all arms ran the lifelong profile, not the single-shot scoreboard profile | `5e79c1f` on `claude/curriculum-2` (being merged); slice in HANDOFF |
| EXT-3 paired with Qwen3.5-2B | **not established** | same 72 tasks: REI 31, Qwen 21 (thinking, 32k); two-sided sign test on the 30 differing tasks p = 0.099; wrong visible fits REI 11, Qwen 3; REI was developed on this set; compute not matched (10 s on one CPU core vs about 110 s on a shared GPU); REI's 31 is a wall-clock score (25 under work accounting) and one of the 31 is an arm-position artifact | `experiments/EXT-3/QWEN_PAIRED.md` |

| PEER-METER | **B into single shot** (frozen rule); lifelong rule **failed**, B switched on there **after the result** | single shot 243/9 -> A 245/9, **B 246/9**, C 245/9 (needed +3); B builds the concept graph once and charges it nothing (`v8+graph0`), A (which charges it) 245; lifelong 1330/77 -> 1366/89 (+12 wrong, 3 allowed), adopted by the main session (owner-delegated) with score 36 - 2 x 12 = +12, a score itself set after this result. Scoreboard of record 246 / 9 (`v8+graph0`); identity check of the switch passed | `experiments/PEER-METER/RESULT.md`; HANDOFF 13:35 |
| CURRICULUM-2b | **FAIL**, both checks | harm gone (0 solves lost on any set; nothing-learned identity 724/724); benefit +4 on 48 invented problems (needed +5); compositions -5 against the earlier use (needed >= -2); one crash (`TypeError`) in the new stage fails integrity | `experiments/CURRICULUM-2b/RESULT.md` |
| PROCEDURE-WALL | diagnosis | learned procedures cost about 10x wall time: 63.3 of 68.3 s is Python interpreting procedure bodies (none run natively); 49 % of calls repeat an earlier procedure and input | `experiments/PROCEDURE-WALL/DIAGNOSIS.md` |
| TRACE-LOOP lead 5 | diagnosis | both traced failures read (b): the visible fit sits in conceptgraph-v1's native keys and is lost when the stage exhausts its work; one of the two is solved by PEER-METER B | `experiments/TRACE-LOOP/LEAD5-RESULT.md` |

| ARENA-1 | **REI BEHIND** | CrossBeam's 127 published string tasks, 30 s: REI 61 (one CPU core), CrossBeam 93 (CPU and GPU); both 54, only REI 7, only CrossBeam 39; McNemar p = 0.0000018; REI flat after 10 s (60, 61, 60); one CPU core each, CrossBeam 72; unseen cases on 38 new tasks: REI 10, CrossBeam 26; REI at `ee8d0e9`; public tasks | `experiments/ARENA-1/RESULT.md` |
| BUDGET-60 | descriptive | 60 reference s: 267 / 14 against 246 / 9 at 10 (23 opened, 2 lost to wrong; score +11); 443 tasks still without an answer | `experiments/BUDGET-60/RESULT.md` |
| ONE-REI-2 | **NO VERDICT** (full unit-suite gate failed beside the solver runs) | descriptive: ONE 1677 / 27 against LL 1366 / 89 (+435, 8 of 8 streams); ONE-OFF (search, learning off) +372 against LL; learning +63; L3 46 (LL) -> 11 (ONE), 0 (ONE-OFF); 34 tasks right -> nothing; 34 of 36 lost tasks used a stored procedural memory; uncharged evidence-check work up to about 1.5 % per solve | `95c4d4c` on `claude/one-rei-2` |
| RELATIVE-1 | **ADOPT** (frozen rule, all 8 lines) | 246 / 9 -> 259 / 10 on the 724 (13 opened, 0 lost, all dev592); lifelong 1366 / 89 -> 1518 / 113; 24 of 30 form tasks opened; limits: motivated by 8 dev592 tasks, the 60 written to the form by a same-vendor author, 13 of 30 traps could catch harm. Not yet on main; scoreboard of record stays 246 / 9 | `95ec2c4` on `claude/relative-1-default` |
| BARE-STEP | first scoring **INVALID**; corrected **SEPARATE THE PART** | one extra step: easy half right 34/36 -> 121/180; hard half 0 of 33 tasks (11 concepts) even bare; corrected scorer written after the first totals | `experiments/BARE-STEP/RESULT.md` |
| WHY-MISSED | part 1 **valid, not informative** (cannot tell 68.1 % / 77.4 %, limit 40 %); part 2 step replay **SURVIVES** | where the arms differ, claim opened 26 of 30, random 1 | `experiments/WHY-MISSED/RESULT.md` |
| STEPPING-STONES | **material out of reach, no verdict on pieces** | 15 of 43 parts acquired alone (22 needed) | `experiments/STEPPING-STONES/RESULT.md` |
| RULE-CHECK | **dead** (step 2) | 74.5 % / 76.2 % of 178 wrong programs exposed, 80 % needed | `experiments/RULE-CHECK/RESULT.md` |
| BUILDERS-AT-STEPS | **dead** (gate 1) | 20 of 406 covered at 0.3 s, 40 needed | ledger |
| FORM-CHECK | not decided; addendum: depends on the reading | body outside the pools 8 of 9, also built by no component 3 of 9 | ledger |
| WIDER-FORMS | **stopped** before code | 3 of 9 concepts outside every route, 6 needed | `experiments/WIDER-FORMS/STOP.md` |
| SELECTION-COUNT | **closed** | strict 1 of 406 | `experiments/SELECTION-COUNT/RESULT.md` |
| Depth ideas, round 2 | **closed** | eight graphs, one graph (7.5x, 16x needed), cut points: dead on generated chains; deeper compose1 pool stopped at 2 of 14 | `4f0d7a8` on `claude/past-four-blocks` |
| GUIDE-2b | **VOID** (train/test overlap 4 of 632) | no test number reported; small guide closed after BUDGET-60 | `experiments/GUIDE-2b/RESULT.md` |
| TRACE-LOOP report 1 | diagnosis | lifelong profile 129 / 7 against single shot 184 / 2 on dev592, each task alone | ledger |
| NATIVE-LOOKUP / -ROW-POOLS / -NC2 | **ADOPT** (NC2's Rust pools: no verdict, then a follow-up gate passed) | 11.4 % / 19.3 % lifelong / 43.5 % less wall time; identical rows, 246 / 9 | `experiments/NATIVE-*` |
| PY-TO-RUST profile | second profile `ptr2` (main `943138c`): **all self-checks passed** (the first, `ptr1`, failed one) | Python 69.2 % of single-shot solve time, 67.1 % lifelong (today's default), 72.0 % ONE REI; JSON text 25.9 % single shot | `experiments/PY-TO-RUST/PROFILE.md` and `results/ptr2/profile.md` at `0fa0894` on `claude/py-to-rust` |
| KEEP-FORGET desk | desk estimate, not a measurement | ceiling of a perfect keep/forget rule on ONE about +187 over 8 streams, +33 by forgetting alone | `903a9a1` on `claude/keep-forget-desk` |
| In progress | no results | SMALLER-LESSONS, PIECE-PICKER, TEXT-ABILITIES, ONE+MEMORY | HANDOFF |

Reading (ours): on this development set REI's failures are mostly missing concepts, and more search, examples alone,
its own failure signals, derived specs and its own solved tasks each supplied few of them.
