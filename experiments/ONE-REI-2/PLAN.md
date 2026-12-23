# ONE-REI-2: should the lifelong default use the single-shot search, with learning on? (plan and rule, frozen with the runner)

Development material only. Work 10 s, native3, one iteration, no variants. From main 68c6715.

## Question
On the lifelong streams, does today's single-shot search inside ONE REI's learning loop beat today's lifelong default?

Why now: the first before/after trace report (rei-build/tl1, dev592, work 10 s, each task alone) has the single-shot
profile at 184 right / 2 wrong and a bare lifelong Rei() at 129 / 7. The lifelong profile solves nothing that single
shot misses and loses 55 that it solves (compose1 25, deduce 16, const1 12, others 2). ONE REI (experiments/ONE-REI)
asked whether learning adds +20 to single shot and failed (+7 of +20 on L2+L3). It did not ask this question. Its ON arm
had 186 right on all 592 tasks (182 + 8 − 4).

## Arms
- **LL**: today's lifelong default, run by `experiments/MBX-A0-S0-diagnostics/cascade.py --arms FIXED` exactly as
  PEER-METER's lifelong part (LOCAL+MEM+ACT contexts, DECOMPOSE schedule, STORE-1, LIB-BOUND, PEER-METER B).
- **ONE**: ONE REI's loop as built (`rei/onerei.py`, unchanged, no new tuning), by `run.py`. The single-shot profile
  (rei.mode = 'single-shot'); after each learn-phase solve whose program fits the visible cases, `Learner.learn`;
  after each learn level, `Learner.consolidate(level)`; the bounded offer on every solve.
- **ONE-OFF**: the same solver and protocol with learning off (`Learner(on=False)`): nothing is kept.

ONE against ONE-OFF says what learning adds; **ONE against LL decides**.

Things that had to be decided to run ONE on streams (stated, not tuned):
- **One Learner per stream**, kept across the stream's 8 sessions (lifelong). ONE REI kept one per family.
- **Every solve runs in its own `Rei.exam()`**, as in ONE REI, so engine statistics never carry between tasks; only
  what the Learner keeps does. LL's learn solves carry state as the lifelong default does.
- **No semantic memories and no CTX store in ONE**, as in ONE REI: the Learner's library entries are all it keeps.
- **Same sessions and protocol in all arms** (CTX-1b's run_session): a returning family's level 1–3 tasks as cold
  exams first; learn levels 0, 1, 2 with a consolidation after each; level 3 and controls as exams. The verdict checks
  that every arm has exactly the same (session, phase, task) sequence.

## Material
The 8 lifelong streams of PEER-METER: S0–S3, orders XYZW, ZWXY, YZWX, WXYZ, WZYX, YXWZ, ZYXW, XWZY; pattern XA YA ZA XB
WA YB ZB WB; 8 sessions each; about 6,400 solves per arm. PEER-METER: OFF 1330 right / 77 wrong, B 1366 / 89 (B is now
in the default, so LL is expected near 1366 / 89). The streams reorder the same tasks: they are not independent, and
distinct tasks are reported beside rows.

**Regression set:** LL's rows are compared, stream by stream, with PEER-METER's arm B lifelong rows on PEER-METER's own
fields (`life_keys.py`), when the main session passes their path (REF). Reported, not a gate: code has changed since
PEER-METER (TRACE-LOOP and others), so identity is expected but not required.

## Rule (fixed beforehand; adoption score = extra right − 2 × extra wrong)
Right = learn hidden-valid + cold + L3 + controls hidden-valid; wrong = found but not hidden-valid, learn and exams
(cascade.py's `_metrics`, as PEER-METER scored its lifelong part).

**ONE becomes the lifelong default** only if all of these hold:
1. score of ONE against LL **at least +20** summed over the 8 streams;
2. score **positive in at least 6 of the 8** streams;
3. **guard (from the earlier trajectory losses):** ONE's end-of-session controls in the last two sessions (6 and 7),
   summed over the 8 streams, **not below LL's**. If only this guard fails, ONE is not adopted and the result goes to
   the main session with the per-session controls table.

**Gates (no verdict if one fails):**
- the full unit suite passes (run inside the Verda script; `unit_gate.py` accepts failures only in test_eden1,
  test_eden3d, test_liquid and test_paper_sources, which fail the same way on main 68c6715 on Verda: no numpy, no git
  history in the archive) and the related tests pass before the runs;
- all 8 streams × 8 sessions present in every arm, with the same solves in every arm, and no solve ending in an error;
- **determinism:** stream S0-S3:XYZW rerun in a separate process (1 worker, different history) for every arm, with
  identical rows (phase, task, units, fit, via, program hash, hidden result, library additions);
- **charged work:** no solve above its allowance + 0.05 reference s (CTX-1b's bound).

## Reported beside the rule (all three arms)
- **End-of-session controls by session index** (summed over streams), the check where CONST-1's loss appeared;
- **library size by session index** (mean per stream);
- **wrong generalizations**: right / wrong / rows by phase (learn, cold, L3, control);
- ONE − ONE-OFF (what learning adds) and ONE-OFF − LL (the search alone), total and per stream;
- transitions LL → ONE, ONE-OFF → ONE and LL → ONE-OFF (none / right / wrong), in rows and **distinct tasks**;
- **what learning keeps and uses, and what switching loses:** LL's stored memories and rows using memories or library
  entries (right and wrong); ONE's learned entries, how many were ever used, and rows using them (right and wrong).
  Switching gives up LL's procedural store, recall and activation (CTX) and LIB-BOUND; the report shows how much of
  LL's score used them;
- charged-work violations and determinism per stream.
- **If ONE-OFF does as well as ONE** against LL, the record says that learning from her own solutions adds nothing yet
  on these streams, and that the gain, if any, is the better search; the default would then be the better search with
  learning kept on only because it does no harm.

## Expectation, stated before the run
The search difference is large (184 vs 129 on dev592 alone, each task alone), so ONE-OFF is likely well above LL,
probably by much more than +20. ONE against ONE-OFF is open: ONE REI saw +8 / −4 on dev592 in level order. The risk is
the one the earlier trajectory losses showed: losses that grow with acquired knowledge in late-session controls. Hence
the guard.

## Disclosures
- **The lifelong default kept the older schedule for a measured reason that tested something smaller:**
  - `experiments/LANG-2b/STAGE-B-RESULT.md` (accounting v7, native2, Verda run from 17ad059; CTX trajectories,
    4 rotations of dev S0–S3 plus spent F0–F3 and F4–F7, 8 sessions, work 10 s): body induction I1 on every solve
    256 exams against B1 (DECOMPOSE) 286 and B0 220; controls fell on both spent-F streams.
  - `experiments/CONST-COMPOSE-1/RESULT-CONST-1-STAGE-B.md` (code 0da9245, v7, native2, same trajectories): dev exams
    B1 192, K-SABC 160, B1+K-SABC 172; on F, B1+K-SABC 101 against 94 but wrong generalizations +5 in F4–F7.
    Post-hoc and untested: the loss sat in end-of-session controls (dev 119 → 100) and grew with the session index
    and library size, consistent with interference from acquired knowledge.
  - `rei/defaults.py` keeps the single-shot mechanisms out of lifelong "until the lifelong interference check says
    otherwise". **No record of that check was found.**
  - COMPOSE-1b passed its Stage A on spent F; **no Stage B result for it could be found.**
  - None of these tested the whole single-shot profile inside a learning loop against the lifelong default; this does.
- **A known defect in LIB-BOUND stays as it is in every arm** (dream1, `rei-build/research-map/node2.md`): in
  `rei/libbound.py` `select_abstractions`, `rei.select` returns a set that is sorted by name (a content hash) before the
  4 proven / probation entries are kept, so relevance does not decide which entries survive. LIB-BOUND runs only in
  CTX (lifelong) solves, so only LL is affected. **Logged, not changed:** each LL solve records what the bound cut
  (`libbound.LAST_CUT` into the solve's stats, copied by cascade.py into the row's `libbound.cut`: pool size, selected,
  kept, cut, cut entries already proven). Bookkeeping only: a local cascade rerun gave identical rows on every result
  and units field, and a unit test checks the same entries are kept with no state item added. The verdict reports how
  often entries, and proven entries, were cut, and how those solves ended.
- Development tasks that REI was tuned on. The single-shot profile was tuned on dev592, the material of these streams.
- The 8 streams reorder the same 4 families; one replicate; no wall-clock claim.
- The runner for ONE / ONE-OFF is new (`run.py`); LL uses the existing cascade runner. The verdict requires identical
  (session, phase, task) sequences, and a local end-to-end smoke (1 stream, 2 sessions, Python backend, smoke tasks)
  passed every gate, including determinism in all three arms.

## Run layout and cost (`verda_one_rei2.sh`; the main session launches, SMOKE=1 first)
One CPU-TURIN.32V.128G. Everything runs at once, each stream in its own process: LL 8, ONE and ONE-OFF 16, the
determinism reruns 3 (1 per arm), plus the full unit suite: 28 processes on 32 vCPUs. Charged work decides, so shared
cores and CPU type do not change a result; no wall-clock number enters the rule. A stream is about 800 solves at work
10 s; expected wall time 45–75 minutes, so about 1.25 machine-hours. SMOKE (2 streams × 2 sessions, smoke tasks, work
1 s) takes a few minutes and writes to `results/one-rei2-smoke/`; its verdict is labeled "NOT A VERDICT".

## Files frozen with this plan
`run.py`, `verdict.py`, `unit_gate.py`, `verda_one_rei2.sh`, `tests/test_one_rei2.py` (9 tests on fabricated rows: the score with wrong
fits counted twice, too few positive streams, the guard alone, the determinism, charged-work, coverage and unit gates,
distinct-task transitions, the "learning adds nothing" reading). `rei/onerei.py` is unchanged; `rei/libbound.py` and `cascade.py`
gain only the cut log above; no engine change.
