# Full audit of the REI project, 2026-12-22

Auditor: an independent Claude Code session (same vendor as the implementer), working from `origin/main` at `e0abe0d`.
Scope: the whole repository, the committed aggregates, and the raw rows of past runs under `D:\Repos\rei-build`
(read-only). No sealed or held-out material was opened. Nothing was rerun on Verda and no benchmark was run locally;
one small unit test was run by a helper. Three read-only helper agents covered (a) EDEN, vision and trackers, (b) the
paper and provenance, (c) tests, native equivalence, persistence, the pool and security. I verified the helpers'
strongest claims by reading the cited lines or data myself; where I did not, the finding says "helper, not
re-verified".

Labels used below: **CONFIRMED** (I read the code or recomputed the number), **SUSPICION** (plausible, with the check
that would settle it), **OPINION** (a judgment). Confidence is high, medium or low.

---

## 1. Plain-language summary

**What REI is today.** A fast example-driven program synthesizer with good measurement discipline. On one CPU core,
with under 100 MB of memory and about 1.3 real seconds a task, she solves 244 of 724 development tasks. That
efficiency is real and is the project's best asset. She is not yet a learner in the sense the vision asks for: almost
all of what she solves comes from search stages a developer wrote, not from anything she acquired.

**The records are honest.** Negative results are kept, errata are written, limits are stated, and the project has
already caught several of its own measurement faults (machine speed, process history, shared state between arms). I
found no hidden hold-out leak and no rewritten result. Most of what follows is about what the numbers can carry, not
about dishonesty.

**The seven things that matter most.**

1. **The scoreboard does not measure learning, and learning adds almost nothing to it.** Of the 183 dev592 solves, 164
   come from three developer-written stages (composition, constants, deduction). The stages that use memory and recall
   produce 11. By difficulty level REI solves 96 of 96, 35 of 96, 9 of 160 and 0 of 160. The one strong learning result
   (AB-2: a library grown in order solved 14 of 80 sealed level-3 tasks) is from a configuration that is no longer the
   one being developed.
2. **Two days of mechanism stacking bought little outside one specialist.** From 207 to 244: +24 is the state-machine
   specialist on SM55 (a set written by the developer, selected by a router that picks 54 of its 55 tasks and 0 of the
   other 669). Everything else, about twenty experiments, adds +13 on 669 tasks, in steps of +1 to +6, each judged on
   the same three sets. dev592 is built from 24 concepts in 4 families, so those steps are within what selection on a
   small correlated set produces.
3. **There are 2,658 sealed tasks sitting unused** (G0-G11 and H0-H5, authored 2026-12-20). CTX-2 Track R has been
   frozen and unrun for two days while the defaults changed under it. One sealed single-shot run would say whether
   207 to 244 is real. It is the cheapest high-value experiment available.
4. **The REI against Qwen figure (31 against 21) is weaker than it reads.** It uses REI's wall-clock score on a fast
   CPU; under the accounting of record REI has 25. The "three runs" are the same run three times. One of the 31 is a
   known artifact. And REI went from 20 to 31 on this set in two days of development on it. The record says most of
   this; the headline number should not travel without it.
5. **Reproducibility has real holes.** Result rows do not record the git commit or the native build that produced
   them; the ledger has no rows for the mechanisms now in the default and some rule files exist only on unmerged
   branches; a checkout without the native build silently runs the Python backend; the determinism gate was last run on
   an older accounting version and never on the default profile; the single-shot result now depends on worker count
   and task order through the work bank.
6. **EDEN is a separate system that shares a name.** Nothing learned there reaches the solver. Its results are small,
   hand-built worlds whose hypothesis space is the world's own structure, and the two LOOK-VALUE passes test an
   assumed world. It has engineering value and one clean negative. By the standard applied to the solver it has not
   yet shown learning that matters.
7. **ASK-1 is aimed at the right bottleneck (missing concepts) but its first stage can be answered for almost
   nothing first.** Run the 12 hard single-concept tasks at 60, 180 and 600 reference seconds with more examples, and
   have the custodian count how many are expressible in REI's language. If search and examples alone do not get them,
   a lesson made of examples will not either, and the problem is representation.

**My overall view.** The project has built a very good instrument and a very efficient searcher, and has then spent
its effort tuning the searcher on its own development sets. The vision (a mind that learns and evolves on low
compute) needs the opposite emphasis: one REI, with learning on, measured on material she has not seen, where the
score that counts is how much cheaper the next problem gets. Section 6 ranks concrete ways to get there.

---

## 2. Confirmed defects, ordered by severity

### D1. The scoreboard is driven by developer-written search; acquired knowledge contributes about 6 %
- **What.** Solves of the default arm by the stage that produced them (work budget 10 s, accounting v8):

  | set | hidden-valid | compose1 | const1 | deduce | bidir | recall / concept graph / decompose | NC2 |
  |---|---|---|---|---|---|---|---|
  | dev592 | 183 | 103 | 35 | 26 | 7 | 11 | 1 |
  | dev83 | 25 | 12 | 0 | 8 | 3 | 1 | 1 |
  | SM55 | 36 | 0 | 4 | 32 | 0 | 0 | 0 |

  dev592 by level: L0 96 of 96, L1 35 of 96, L2 9 of 160, L3 0 of 160, controls 43 of 80.
- **Evidence.** `D:\Repos\rei-build\eff1\out\results\effort1\work_*\rows-*.jsonl`, arm `NEW+ALL+M2r+W2`, fields
  `via`, `level`, `hidden_kernel`. Recompute by counting `via` over rows with `hidden_kernel` true.
- **Consequence.** The number everyone watches rewards better hand-written search. A mechanism that makes REI learn
  better cannot show up on it, because learning is off (`exam()`), and one that makes her search better always can.
  The three imported memory stages take a budget share and return 12 of 244 solves. The learned operand scorer (NC2)
  returns 2; the learned verifier can change the answer on at most 9 tasks (those with two or more candidate groups
  of mixed validity).
- **Fix.** Add a second headline number that only learning can move: solves on later sessions of a stream minus
  solves by the same solver with learning off, at equal work, on unseen families. Run the deletion test in O4.
- **Confidence.** High on the counts. The reading is an opinion.

### D2. Adoption decisions since 2026-12-20 rest on small steps on three reused development sets
- **What.** Excluding the state-machine specialist, the adopted steps are: P0 profile +18 on 724 (corrected: 190 to
  207), MH2V +4, TEACH +6, NC2 +2, META1V2 +1. dev592 is 4 families of 6 concepts (`experiments/ORACLE-2/RESULT.md`,
  "The 24 concepts"), dev83 has 72 scored tasks, SM55 has 13 machines. About 25 mechanisms were screened on these
  sets in two days (`docs/RESEARCH-RECORD-2026-12-21.md` section 2), several with a second or third pre-registration
  (META-1 PREREG, 2, 3; NEURO-C2 PREREG, 2, 3, 4; CANDIDATES-P1 PREREG, 2, CONFIRM).
- **Consequence.** With 24 underlying concepts, a +1 to +6 change is a handful of concept-level events. Choosing the
  winners of 25 tries on the same sets inflates the total by an unknown amount. Rules of the form "not lower on any
  set, higher in total" pass on +1. The records label all of this "development", correctly; the defaults were still
  changed on it.
- **Fix.** Spend sealed material (O1). For future screens require a minimum effect (for example +8 on 724 with no
  set lower) or a sealed confirmation before a default changes.
- **Confidence.** High on the facts, medium on the size of the inflation.

### D3. The state-machine specialist and its router are fitted to one developer-written set
- **What.** `rei/sm_router.py:30` (`MAX_IN, MAX_OUT, MAX_OBS = 6, 8, 3`) routes 54 of 55 SM55 tasks and 0 of 669
  others (`experiments/COVER-4/RESULT.md:21-23`). COVER-4 raises routed solves 11 to 35. That is 24 of the 37 solves
  gained since the morning of 2026-12-21.
- **Consequence.** The router is in effect a detector of the SM55 format. The gain is real on SM55 and unknown
  anywhere else. Applied universally, COVER-4 adds wrong fits (15 against 12).
- **Fix.** Before counting it in any headline, test on state-machine tasks from an author who has not seen SM-0
  (`docs/research/sm-1-prereg.md` exists; run it), and report the scoreboard with and without SM55.
- **Confidence.** High.

### D4. The REI against Qwen3.5-2B comparison overstates REI in four ways
- **What and evidence.**
  1. REI's 31 is a wall-clock score on an AMD EPYC 9655 (`experiments/EXT-3/QWEN_PAIRED.md:24`). Under the work
     budget of record the same arm solves 25 of the same 72
     (`rei-build\eff1\...\work_dev83`). Paired against the committed Qwen thinking-on file
     (`experiments/EXT-3/results/verda/llm_dev_on.json`, 17 solved): REI only 14, Qwen only 6, sign test p = 0.115.
     The 32k-token Qwen file is not in git, so the pairing with Qwen's 21 at work budget could not be recomputed.
  2. The three wall runs are one run: the same 31 solved tasks, the same 11 wrong fits, total time 458.7, 458.7 and
     458.4 s (`wall_dev83_r1..r3`). They are not replicates.
  3. One of the 31 (`list_functions/c179`) is solved only because the arm runs second on that task
     (`experiments/EFFORT-1/RESULT.md:64-68`).
  4. On 2026-12-20 REI solved 20 of these 72 at 10 reference s (`experiments/EXT-3/LLM_PILOT_RESULT.md`, section 1).
     The rise to 25 (work) or 31 (wall) came from mechanisms kept partly for their effect on this set.
- **Also.** Wrong answers: REI 6 of 31 fits at work budget, 11 of 42 at wall; Qwen 3 of 24. On MBPP+ REI is right 3
  times and wrong 5 (work). REI answers more and is wrong more.
- **Consequence.** "31 against 21, p = 0.099" should not be quoted as evidence that REI beats Qwen. The fair
  statement today: on 72 development tasks that suit REI, with about 1.3 CPU-seconds and under 100 MB against a GPU
  and about 110 s, REI is in the same range as a 2B model and less precise. That is already interesting.
- **Fix.** Section 7.3 lists what a credible sealed comparison needs.
- **Confidence.** High.

### D5. The median-of-three wall gate has been comparing a run with itself
- **What.** `--arm-order rotate` rotates by task index, so every replicate gives each task the same order
  (`experiments/EXT-3/bench_mode.py:106-112`), and consecutive runs on one machine reproduce each other to 0.3 s.
- **Evidence.** As D4 item 2; `experiments/META-1/RESULT-DEFAULT.md` (30, 30, 30 against 31, 31, 31).
- **Consequence.** The wall conditions of META1V2 in the default (PREREG3), NC2 (PREREG4) and MH2V.1 measured no
  noise. META1V2's wall "+1" is c179. The `--arm-offset` option (a41c6f8) fixes this for future runs only.
- **Fix.** Replicates must differ in arm offset and run as separate jobs (ideally separate machines of one CPU
  model). Annotate the three records.
- **Confidence.** High.

### D6. Single-shot results depend on worker count and task order
- **What.** META1V2's work bank lives on the Rei and carries from task to task (`rei/meta1.py:44-50`, `:82`,
  `:97-99`). A skipped MH2 deposits; later solves get up to +1 s. `bench_mode.job_plan` deals tasks to workers by
  `j % workers`. The first task of each worker also pays the lazy memory load (`rei/solver.py`, `_load_memory` inside
  `_solve`; admitted in the research record, open caveats).
- **Consequence.** `exam()` promises that evaluated tasks cannot influence each other (`rei/solver.py:319-326`).
  That is no longer true for allowances. The scoreboard is a property of `--workers 8` and the file order. In a sealed
  comparison a task's result depends on its neighbors, and "10 s a task" is not the allowance every task had (dev592:
  92 s of bonus over 525 solves). `tests/test_parallel.py` asserts worker-count independence only with
  `Rei(memory=False)` and a new Rei per unit, so it tests neither path (helper, not re-verified).
- **Fix.** In exam mode either reset the bank per task or fix and record the order and worker count as part of the
  protocol; load memory before the first metered solve. Add a test that runs the default profile with 1 and 8
  workers and compares rows.
- **Confidence.** High from the code. The size of the effect is small (the bank moved 1 task of 724).

### D7. Result rows do not say which code or native build produced them
- **What.** `bench_mode.py:490` writes the requested backend, no git commit, no native build hash, no fallback
  counters. `rei_native.version()` is a constant (helper). Nothing checks that the installed extension matches the
  Rust sources.
- **Consequence.** A stale native build is undetectable from the records. Results are tied to commits only by the
  prose of each RESULT file.
- **Fix.** Write into every `config.json`: `git rev-parse HEAD`, dirty flag, `backend.APPLIED`, a hash of the native
  sources baked in at build time, the fallback counters, and the SHA-256 of the model JSON files and the taught store.
- **Confidence.** High.

### D8. A checkout without the native build silently runs a different solver
- **What.** `rei/backend.py:96-99`: `apply('native3')`, and on `ImportError`, `apply('python')` with no warning. The
  build is gitignored, so every worktree lacks it (verified in this worktree: `No module named 'rei_native'`). About
  10 test files then error rather than skip, so the documented pre-commit suite cannot be green from a worktree.
- **Consequence.** Under a wall budget a plain `Rei()` in a worktree is many times slower and solves differently,
  silently. `bench_mode.py` with an explicit `--backend native3` is not affected.
- **Fix.** Warn loudly on fallback and record it; make native tests skip with a visible reason; document the build
  step for worktrees.
- **Confidence.** High.

### D9. The determinism gate does not cover what is now the default
- **What.** The last committed Gate 0 result is `gate0-v7n3` (accounting v7, legacy-256 limits), on the five CTX arms
  only. The single-shot profile (MH2V, NC2, the bank, TEACH, the scheduler, LANG-STR) and accounting v8 have no
  committed gate. `AGENTS.md` asks for a re-run after any accounting or backend change; the helper counted 37 later
  commits touching the accounting, native or solver code. Most native equivalence suites (8 of 11) run only by hand.
- **Consequence.** "Deterministic work budgets" is asserted for the configuration of record on the strength of row
  identity checks in individual experiments, not of the gate.
- **Fix.** Extend `gate0.py` with the single-shot default and the lifelong default under v8, vary worker count and
  `PYTHONHASHSEED`, run it once on Verda, commit the summary. Script and rule in O9.
- **Confidence.** High on coverage; I did not check every experiment's own identity checks.

### D10. There is no single REI
- **What.** Three solver configurations exist, plus the EDEN mind:
  - `Rei(mode='single-shot')`: the benchmarked profile, learning off;
  - the contextual lifelong path (`rei.context`, LIB-BOUND), benchmarked by the cascade runners, without the
    single-shot mechanisms (`rei/defaults.py:12-15`);
  - plain `Rei()`, the README's example: lifelong mode without contexts, a path no current benchmark measures;
  - `rei/worldmodel.py` and `rei/inhabit.py`, which the solver never imports.
- **Consequence.** The best searcher cannot learn and the learner does not use the best search. Earlier attempts to
  combine them lost in trajectories (LANG-2b Stage B, CONST-1 Stage B). The vision's "one persistent mind" does not
  exist yet in code.
- **Fix.** Treat unification as the main engineering goal (O3).
- **Confidence.** High.

### D11. Wall "10 s" and work "10 s" are very different amounts of compute
- **What.** Under the work budget the default arm takes a mean of 1.34 real seconds a task on an EPYC 9655 core
  (maximum 2.7 s; `work_dev592` rows, `wall_s`). The rates were calibrated on the Python path on an EPYC 7B12
  (`rei/work.py:42-50`). A wall budget of 10 s on the same machine is therefore roughly 5 to 7 times more search. It
  buys 25 to 31 solves and 6 to 11 wrong fits on dev83.
- **Consequence.** Two readings. Good: REI's real cost is about 1.3 CPU-seconds and 95 MB peak a task, much better
  than "10 s" suggests. Bad: the two budgets are quoted side by side as "10 s", and extra search mostly adds wrong
  fits. TEACH's self-solving shows the same flattening: 533 fits at 10 s, +179 at 60 s, +24 at 180 s
  (`experiments/TEACH/RESULT.md:19`).
- **Fix.** Report real CPU-seconds and peak memory next to every score; stop calling the work unit a second in
  outward-facing text, or recalibrate it for the native path.
- **Confidence.** High.

### D12. Wrong fits cannot be fixed by choosing among candidates
- **What.** For every wrong fit at work budget (2 + 6 + 1), no candidate group REI generated was hidden-valid
  (`mh_oracle.any` false in all 9). At wall budget 2 of 11 had a valid alternative. Five of the six dev83 wrong fits
  at work budget are MBPP+ tasks.
- **Consequence.** Better selectors (MH2V, MH2V.1, the verifier) are near their ceiling. Avoidable wrong fits need
  abstention (answer "not sure") or more evidence (a query for another example), not reranking. On tasks outside her
  home ground REI should mostly abstain.
- **Fix.** O6.
- **Confidence.** High on the counts.

### D13. The portfolio pool does not recover from a dead worker, and member failures are silent
- **What (helper; I read the cited lines for the first item).** `rei/portfolio_pool.py:209-211` marks a dead worker's
  member as "no fit" and idle; `_ensure` checks only the pool's length, so the next solve writes to a closed pipe and
  raises inside `Rei.solve` for the rest of the process. Member errors in fork and pool executors become "no fit"
  with no counter or row field. The pool's staleness key is `id(rei)`, flags and six list lengths, so same-length
  state changes replay from a stale snapshot (the class of bug already found once with the bank).
- **Consequence.** This is the default path on Windows with two or more cores under a wall budget. Results can change
  with no trace.
- **Fix.** Replace dead workers, count and record member failures, key the snapshot on a content hash. Given the
  start-up stall already under study on `claude/pool-startup`, consider turning the pool off on Windows until it is
  shown to pay.
- **Confidence.** Medium-high.

### D14. Lineage and checkpoint writes are not crash-safe
- **What.** `engine/exnihilo/genesis.py:85` and `lineage.py:204` write the checkpoint and `HEAD` with plain
  `write_text`; the parent check is check-then-write with no lock; the checkpoint number is the count of files.
  `rei/checkpoint.py` has a stale-lock takeover race, a non-atomic re-save, a silent fallback to an older checkpoint
  on a hash mismatch, and takes file names from an imported archive's manifest (helper, not re-verified).
- **Consequence.** A crash mid-write can leave REI's living lineage with a truncated checkpoint or empty `HEAD`. Two
  sessions on one lineage can both commit. For a "persistent mind" this is the part that must not break. The owner's
  laptop has crashed before (memory note on crash recovery).
- **Fix.** Temp file, fsync, rename for every state file; a lock file per lineage; refuse to load silently older
  state; validate names on import. A crash-injection test.
- **Confidence.** High for the lineage lines I read; medium for `checkpoint.py`.

### D15. EDEN records: missing ledger rows, freezes that cannot be shown, one misreported number
- **What (helper; timestamps and ledger verified by me).**
  - EDEN-0, EDEN-1 and EDEN-3D lesson 1 have no row in `docs/results-ledger.md` or `docs/experiments-index.md`,
    including lesson 1's failed confirmation (12 of 24). Each arrived as one commit holding rule, runner and results.
  - LOOK-VALUE: "frozen before any result" at 05:14:15 (`57ecd25`), result committed at 05:14:50 (`9a68786`).
    LOOK-VALUE 2: 05:28:48 and 05:30:25. For a deterministic simulation with fixed seeds the freeze carries little.
  - `experiments/EDEN-0/RESULT.md` gives ACTIVE's RULE-1 median as 31; `compare_rule1/compare.json` has 33.0.
- **Consequence.** Methodology rules 2 and 4 are not met for this line. The verdicts do not change.
- **Fix.** Add the rows and a correction note next to EDEN-0's RESULT.
- **Confidence.** High.

### D16. TEACH's families were written from dev83's failures
- **What.** `experiments/TEACH/PREREG.md:19`: the family descriptions "came from reading the visible examples of
  dev83 tasks REI misses". 686 of 2,166 generated tasks reproduced an evaluation task's visible outputs and were
  filtered out (`RESULT.md:18`).
- **Consequence.** The filter removes exact matches, not near neighbors, so the store is shaped by the test set.
  Measured effect on dev83: 0 tasks. The +6 was on dev592, through entries from the DREAM-1 lineage source and simple
  maps. So this is a process leak without a measured benefit; it still disqualifies dev83 as evidence for TEACH and
  for the META-1 and NC2 training tasks drawn from the same families.
- **Confidence.** High.

### D17. The authoritative records are incomplete, and some exist only on branches
- **What (helper; ledger, PREREG4, env files, manifest date and branch count verified by me).**
  - 21 of 58 experiment folders with a result have no row in `docs/results-ledger.md`, and 16 have none in the index.
    Among them are all the mechanisms that entered the default on 2026-12-20 and 21: COVER-4, CANDIDATES-P1 (MH2V),
    TEACH, NEURO-C2, META-1, LIB-1. The ledger goes from 2026-12-19 to 2026-12-22; the days between live in
    `docs/RESEARCH-RECORD-2026-12-21.md`. The index's tally of negatives omits that period.
  - 24 remote branches are not merged into main. Rule and result files that exist only there include NEURO-C2's
    `PREREG4.md` and `RESULT4.md` (the rule under which NC2 became a default), CTX-2's `FREEZE.md` (cited by the index),
    and the records of DREAM-2, NEURO-A, MULTIHYP-2, VERIFIER, VOCAB-P6 and P7, MH2V.1 and the META-1 reflexes. The
    paper cites three commits reachable only from such branches.
  - 38 of the committed `env.txt` files give `repo_commit: archive`; none records the Rust toolchain or native build.
  - `data/MANIFEST.json` was last changed on 2026-12-16 and lists none of the sealed sets made since (AB-2's H and F,
    CTX-1b's F0-F7, CTX-2's G and H); nothing marks H1-H4 spent.
  - Freeze order cannot be shown on main for LIB-1's confirmation (rule and result in one commit there);
    CANDIDATES-P1 and NEURO-C2 commit their second pre-registration together with the first result; TEACH's runner
    changed after the freeze and after a cut-short run (disclosed).
- **Consequence.** "Authoritative ledger" and "append-only records" are true of what is in them and false as a claim
  of completeness. Deleting a stale branch would destroy the rule that admitted a default component.
- **Fix.** Merge record files (not code) from every branch into main; add the missing rows; make a small test that
  fails when an experiment folder with a RESULT has no ledger row; stage with the commit id passed into the archive.
- **Confidence.** High.

### D18. The default's learned verifier cannot be regenerated from main
- **What (helper; I confirmed no trainer on main references the model).** `rei/verifier_model.json` has no training
  or generation script on main (they are on `origin/claude/verifier-p3`), its training data is outside git with a
  truncated hash, and `tools/provenance.py` does not hash `rei/*.json`. NC2's and META-1's trainers are committed.
- **Consequence.** A component of the default cannot be rebuilt or audited from the repository of record.
- **Fix.** Merge the trainer and generator; record full hashes of model files in a manifest that a test checks.
- **Confidence.** High.

### D19. Smaller confirmed items
- `rei/solver.py` docstring still shows `rei.language()` as a method (known trap in `AGENTS.md`).
- The single-shot profile is nine nested patches of `Rei._solve` and module globals entered per solve
  (`rei/defaults.py:232-292`), guarded by one global flag. It is not thread-safe and the order of patches is load
  bearing. `rei/worldmodel.py` mutates `cover` globals too (helper).
- `rei/meta1.py:96` sets `m.limit` to the extended value again in `finally` instead of restoring it; harmless while
  each solve has a new meter.
- `_meta1_bank_target` (BANKT) is not saved on commit (`rei/solver.py:311`); BANKT is opt-in.
- `rei/counterfactual.py` has no importer; `rei/vision.py`'s docstring describes an encoder that is gone;
  `IncrementalLearner.to_state` serializes an unbounded journal (helper).
- Pickle files are loaded in `rei/counterfactual.py:37` and `rei/replay.py:459` (local files only).

---

## 3. Suspicions (each with the check that would settle it)

| # | suspicion | check | confidence |
|---|---|---|---|
| S1 | The 207 to 244 gain shrinks to roughly the specialist plus a few tasks on unseen families | O1 | medium |
| S2 | ORACLE-2's "BUILD" could not have failed: ORACLE-1 had already shown 72 % with a 30 % bar (`PLAN.md:18`, `:89`). The useful numbers are elsewhere: 257 of 300 recoverable tasks need a concept REI cannot get alone, and 37 failures have no resolvable concept | none needed; read it as a diagnostic, not as support for ASK-1 | high |
| S3 | AB-2's +31 of 160 (31 wins, 0 losses) is one run, one author, wall-clock budgets with 18 workers, four families whose levels were written as a curriculum; per family +17, +6, +6, +2, so half the effect is one family | rerun AB-2's design under work budgets on four sealed G families (part of O2) | medium |
| S4 | CS-1 (4 of 8 against 1) and ARGCOMP-1 (6 of 10 against 1) show that a hand-prepared lesson with a new operator works on about ten tasks by the lesson's author. That is a demonstration, not a rate | ASK-1 stage 1 with an independent check is the right test | high |
| S5 | EDEN-0's "active exploration by hypothesis disagreement" is mostly coverage: in the one traced run 4 of 41 decisions had any hypothesis entropy; the random baseline is a single uniform walk; ACTIVE used 2 to 6 times the work | add novelty-only and frontier arms and an entropy-off ablation on the same families (minutes) | medium (helper) |
| S6 | EDEN-1's "16.5 against 28" has no behavioral consequence: both arms reach the goal 12 of 12 and identify the whole model equally fast (27 against 26.5); the gap comes from inputs the layout never produces | report it as such | medium-high (helper) |
| S7 | LOOK-VALUE passes because its world is assumed: look success rates are constants in the simulator (`look_value_sim.py:55`), and the case where a look helps has never been rendered. On the judged metric the never-look arm scores highest (2.46 against 2.29) | render the hidden-mark condition once and measure the two rates before changing `rei/` | high (line verified) |
| S8 | TRACKER-SEL's "headroom is real" is partly the minimum of two noisy errors | shuffled-label control on the saved predictions | medium (helper) |
| S9 | Set iteration over strings in `solver.closure` and `context.deps_of` could make results depend on `PYTHONHASHSEED` | one work-mode lifelong solve under two seeds (part of O9) | low |
| S10 | The unexplained single failure of `tests.test_phase_accounting` is the pool or bank state of D6 and D13 showing through under load | log which test failed; run it with the pool disabled | low |

---

## 4. Intelligence: what limits solve rate, and is she learning

**What limits solve rate.** Missing concepts, then composition depth, in that order.
- With each task's own concepts supplied as single operators, REI solves 483 of 592 instead of 183. The search over
  compositions is already adequate when the pieces exist (compose1 does 309 of those solves).
- Without them the rate falls with depth: 100 %, 36 %, 6 %, 0 %.
- More compute does not close it: about 6 times more search on dev83 adds 6 right and 5 wrong; on easy generated
  tasks 18 times more search adds 38 %.
- Twelve of the 24 concepts REI cannot find even alone. Earlier diagnostics on spent material found about half of
  the unresolved tasks not expressible in the current language (EXPR-1: 46 of 98 expressible). So part of the wall is
  the language itself.

**Is she learning?** In the configuration that is being developed, no: learning is off, and the knowledge she uses
there was put in by the developer (operators, the taught store's family generators, trained scorers). In the lifelong
configuration there is some learning, with small measured effects (STORE-1 +4 exams, LIB-BOUND +30 exams of 1,792 with
one stream worse, TEACH +4) and a history of negative transfer (LIFE-1, LIFE-2, STUDY-1, ADMIT-1, CTX-1b). The one
large effect is AB-2. The project's own research-questions file says the same thing: "no evidence of self-acquired
improvement". That is the honest state.

**What each default mechanism adds, and what could go.**

| mechanism | measured contribution | keep? |
|---|---|---|
| compose1, const1, deduce (with induction) | 164 of 183, 20 of 25, 36 of 36 | core |
| COVER-4 specialist | +24, all on SM55 | keep as a specialist; unproven elsewhere |
| TEACH store | +6 on dev592 | keep; cheap |
| MH2V | +4; ceiling near (D12) | keep; stop investing |
| bidir (enumerator plus backward witnesses) | 7 + 3 solves; 2 of 6 wrong fits at work, 6 of 11 at wall | test deletion or abstention on its fits |
| recall, concept graph, decompose | 11 + 1 + 0 solves for the largest budget share | test deletion in single-shot |
| NC2 learned operand scorer | 2 solves | candidate for deletion |
| META1V2 policy and bank | +1; costs task independence (D6) | candidate for deletion in exam mode |
| LIB-BOUND (lifelong) | +30 exams, one stream worse | keep |

**Which wrong fits are avoidable.** Almost none by selection (D12). Avoidable by abstaining: the MBPP+ ones (5 of 6
at work) and bidir's first-fit answers at wall budget (6 of 11). A rule as simple as "do not answer from bidir on a
task whose outputs are not lists of the input's elements" should be tested before anything learned.

---

## 5. Direction

**ASK-1.** The diagnosis behind it is right: the bottleneck is concepts, and ORACLE-2 bounds what perfect teaching
could give (+300). The design is careful and names its own weak points. Three criticisms:
1. A lesson, as defined, is the concept's own single-concept task with more examples and more budget. For the 12 hard
   concepts that is close to STUDY-1 (more search on failures: 9 of 63). The cheap test in O2 answers stage 1's main
   question before any lesson pipeline is built.
2. The catalogue is the scored families' own 24 concepts. A pass shows that a perfectly matched teacher helps on
   development families. It says nothing about asking, and stage 3 is expected by its own authors to fail.
3. It runs on dev592 again. Stage 2 should be run on sealed families from the start (their concept lists can be used
   by the custodian in the same blind way), or its result will need repeating.

So: not the best next bet as written. The best next bets are O1 and O2, which cost less and decide whether ASK-1's
stage 1 is a teaching problem or a language problem.

**EDEN, the visual learner and the trackers, by the same standard.**
- No path into the solver: `rei/solver.py` imports nothing from this line, nothing learned in EDEN is stored where a
  solve reads it, and no experiment measures solve rate with and without it.
- The world model's hypothesis space is the microworld's own factorization (five components, tables over at most 7
  codes), written with the world. Identification means visiting every table entry.
- The visual lessons show that chosen edge features plus a linear classifier read an orientation mark. Lesson 5
  found all five marks solvable without looking (160 of 160), so the look decision had nothing to decide.
- LIQUID-1 is a clean, well-run negative. TRACKER-SEL's selector recovers 17 % of a gap that may be mostly noise; on
  the planet, the only world not made for the test, geometry is already at 1.5 mm.
- Value so far: the eye, frame delivery and checkpointed life are useful engineering for later; the science is thin.
- Recommendation: pause new lessons and trackers. Keep one question alive, the one that would make EDEN matter:
  can something REI acquires in a world be used by the solver, or the reverse (O8). If the owner wants the embodied
  line for its own sake, the minimum bar is a world written by someone who has not seen `worldmodel.py`.

**What a bolder, cheaper program looks like.** One REI, learning on, judged on unseen families by how fast later
sessions get cheaper; concepts acquired from her own solved tasks first (AB-2's loop with today's search), from
lessons second; abstention as a first-class answer; every claim on sealed material. Efficiency (seconds, megabytes,
joules per solved task) reported beside every score, because that is where REI is already ahead.

---

## 6. Opportunities, ranked by expected gain against cost

| # | opportunity | expected gain | cost | cheapest test that could kill it |
|---|---|---|---|---|
| O1 | **Sealed check of the defaults.** Run `REI_LEGACY_DEFAULTS=1`, the 12-20 profile (`-preCOVER4`, `NO_MH2V`, `NO_TEACH`, `NO_NC2`, `NO_META1`) and today's default, single-shot, work 10 s, on the sealed H0-H5 pool (888 tasks), custodian-side, counts only | knowledge: whether two days of adoption generalize; sets the true baseline for everything after | one Verda job, about 15 minutes; spends H0-H5 for single-shot use | rule frozen first: today's default must beat the 12-20 profile by at least +10 of 888 with wrong fits not more than +5; otherwise the adoptions are development artifacts |
| O2 | **Pre-test ASK-1 stage 1 for free.** The 12 hard single-concept tasks at work 60, 180 and 600 s, with 8, 16 and 32 visible cases (MBX can generate them); and a custodian count of how many of the 12 are expressible, with program size | decides teaching against representation; could save the whole ASK-1 build | one small job; no new solver code | if 3 or fewer are found at any budget and fewer than 6 are expressible, stop ASK-1 and work on the language |
| O3 | **One REI: put today's search inside AB-2's learning loop.** Solve a family's levels in order with learning on, consolidating after each level, using the single-shot stages as the solver | the only route with a shown large effect (AB-2: 3 to 34 of 160 at L2-L3; today's default gets 9 of 320 there) | medium: the interference seen in LANG-2b and CONST-1 Stage B must be handled, probably by solving with the single-shot profile and storing through STORE-1 translation | on dev592 L2+L3 (320 tasks), in-order learning must beat learning-off by +20; if it does, confirm on four sealed G families |
| O4 | **Deletion tests.** Single-shot without (a) recall, concept graph and decompose, (b) NC2, (c) the bank, (d) bidir, each giving its share to compose1 and deduce | efficiency and simplicity; possibly solves, since the freed share goes to the stages that work | one Verda job on existing sets, then confirm on sealed with O1's leftovers | any arm that loses more than 3 of 724 stays |
| O5 | **Language before teaching.** From the custodian's expressibility counts, add the few operator forms the hard concepts need (earlier diagnostics point at zipped pairs, argmax, closures over k) | raises the ceiling that ORACLE-2 measures from the other side | medium | ORACLE-2's D arm with concepts re-expressed in the extended language instead of opaque operators: if under 150 of 300 survive, the language is still the limit |
| O6 | **Abstention.** Let REI return "no answer" when the fit is weakly supported (single candidate group from bidir, outputs outside the input's value set, MBPP-like types). Report solves and wrong fits as a pair | precision 81 % to above 90 % at small cost in solves; matters against Qwen (88 %) | small: a rule on fields already in the rows | simulate on saved rows first: if no rule removes at least half the wrong fits while losing at most 2 correct, drop it |
| O7 | **Efficiency as a headline.** Report CPU-seconds, peak RSS and (on Verda, RAPL) joules per solved task next to every score | this is REI's real advantage (about 1.3 s, 95 MB, one core) and the vision's first-class objective | small: fields exist in rows (`cpu_s`, `rss_peak_mb`); add energy | none needed |
| O8 | **One bridge between EDEN and the solver.** A concept REI acquires in a microworld (a transition rule) offered as a library entry on matching trace tasks, against a placebo | would make EDEN part of REI | medium | on SM55-style traces from an unseen author: +5 over placebo or the bridge is not there |
| O9 | **Gate 0 on the defaults of record.** Both default profiles, v8, 1 and 8 workers, two hash seeds, restart in the middle | trust in every later number | one Verda job | any differing row is a defect to fix before the sealed comparison |
| O10 | **Ask for one more example** instead of a lesson: when two candidate groups disagree, REI names an input on which they differ and the teacher returns its output | cheap active learning; attacks wrong fits where a valid alternative exists | small | on saved rows, only 2 of 11 wall wrong fits had a valid alternative, so expect little until candidate generation improves; simulate first |

Scripts and rules for O1, O2, O4 and O9 are specified above closely enough for the main session to write and launch;
none needs code in `rei/`.

---

## 7. Process and paper

### 7.1 Reproducibility and provenance
- Sound: engine provenance and its test, hash-checked taught store, errata practice, sealed material by path and
  hash, per-experiment freeze commits for the solver line (sampled: ORACLE-2 froze 29 minutes before its record;
  LIQUID-1 64 minutes).
- Missing: commit and native build in rows (D7), a pinned environment record per run, the gate on the defaults (D9),
  many results that live only on unmerged branches (the research record cites `claude/vocab-p7`, `typed-synth`,
  `neurob-fast`, `multihyp2`, `dream2`, `vocab-p6`, `meta1-reflex`, `mh2v1`, the MBX branch). If a branch is
  deleted its RESULT is gone. Merge the record files (not the code) to main.
- CTX-2 Track R was frozen on 2026-12-20 for accounting v7 and has not run. Either run it as frozen or withdraw it
  in writing; a frozen plan that drifts from the code is worse than none.

### 7.2 Paper (`docs/paper/`)
Overclaims and inconsistencies (helper; the first, fourth and seventh verified by me):
- `docs/paper/sections/related.tex:41`: "no language model and no gradient training". The default includes a trained
  MLP verifier and a trained operand scorer. Line 19 ("no learned recognition model") is in tension with NC2.
- The count of learned components differs: two in `README.md` and `docs/OVERVIEW.md`, three in the abstract and
  introduction.
- "Standard library only" (`README.md`, `pyproject.toml`), but `rei/inhabit.py`, `perception.py`, `vision.py` and
  `liquid/cfc_np.py` import numpy.
- AB-2: `abstract.tex:14` says "one language-model subagent"; the PREREG says one subagent per family. The README's
  "strongest result" line omits that it is one run, one seed, same vendor, wall budgets on 18 local workers, that the
  experiment's own first prediction failed (+5 against +6), and that one family supplies 17 of the 31. The interval
  [21, 41] is a task-level bootstrap, which is not valid when tasks share families and a curriculum; by family the
  sign test gives p = 0.0625. The one-step baseline solved exactly what no library solved, so +31 is "recursive
  against none", with no size-matched control.
- "Independent" is used for same-vendor sealed sets in `README.md`, the AB-2 RESULT, the ledger and 15 of 22 labels in
  `paper/claims.json`, while `methodology.tex:22` says "we do not call it independent".
- "83-task set" (`experiments.tex:270`, `system.tex:164`) is stale after the erratum: 77 tasks, 72 scored.
- Scoreboard 243 / 9 in `docs/OVERVIEW.md` and the index, 244 / 9 in HANDOFF and the paper.
- The paper reports no Qwen result. That is right and should stay so until the sealed comparison.
- The README's "so results do not depend on machine speed" holds for work budgets; it does not yet extend to worker
  count (D6).

The checkers cannot catch any of this. `docs/paper/check_sources.py` verifies that cited paths exist (247 citations,
0 problems), not that numbers match; `tests.test_paper` fails only if a result file is missing, and its claims
registry (`paper/claims.json`, last touched 2026-12-17) is not what the LaTeX uses. A wrong number passes both.

### 7.3 What a credible sealed REI against Qwen3.5-2B comparison needs
1. **Tasks:** sealed, never used for development, ideally from an author of another vendor or the owner; several
   sources so that not all suit REI; fixed before either system runs; the same visible cases to both.
2. **Protocol frozen first:** primary endpoint (hidden-valid count), paired test, the treatment of wrong answers
   (report precision; consider scoring abstentions apart), REI's exact configuration by commit and native build,
   Qwen's exact mode (thinking on, token limit, attempts, sampling, seed).
3. **Both at their best and both at matched cost.** Qwen in its best measured mode and REI at her default; then a
   matched-energy or matched-time row. REI at work budget, not wall, or wall with real replicates.
4. **Independence of REI's tasks:** bank off or order fixed and recorded (D6); one worker count.
5. **Cost for both systems, measured the same way:** wall time per task, CPU-seconds or GPU-seconds, peak memory
   (RSS for REI; GPU memory plus host RSS for Qwen), energy (RAPL on the CPU host for REI; `nvidia-smi` power
   integration plus host CPU for Qwen, minus measured idle, as the pilot already did for the GPU), and model size on
   disk. REI's rows already hold `cpu_s` and `rss_peak_mb`; energy for REI is missing.
6. **Sequential, not concurrent, timing** for Qwen's latency row (the pilot ran 16 to 24 concurrent requests on a
   shared GPU, which helps throughput and hurts latency).
7. **Raw responses kept** outside git for audit (the pilot kept only hashes at first).
8. **Run once**, both arms on the same day, results in the ledger whatever they say.

---

## 8. Checked and found sound
- No held-out leak into code or git that I could find; sealed sets are referenced by path and hash only.
- Records are append-only in practice; errata exist where counts were wrong (P0, EXT-3 bench, DEV-1).
- The paired Qwen script's arithmetic (sign test, task-id matching) is right; the denominators correction is right.
- The scoreboard numbers reproduce from raw rows: 183 / 2, 25 / 6, 36 / 1.
- Training data for the verifier, NC2 and the META-1 policy is generated, with an exclusion filter against the
  evaluation sets' visible cases, and a held-out split; subject to D16's caveat about where the families came from.
- Integer bounds, fuel and size limits agree between Python and Rust; no `eval` or `exec` on task, lineage, store or
  model data; `to_python` emission is escaped; the taught store is hash-checked; the EXT-3 sandbox isolates Qwen's
  code on Linux (helper).
- Arm isolation in `bench_mode.py` after a41c6f8 (one Rei per arm) and its written inventory of shared state.
- LIQUID-1, lesson 2 and lesson 5 of EDEN-3D are recorded as the failures or closures they were (helper).
- Budget paths read the shimmed clock; direct clock reads are logging or wall-only (helper).

## 9. Not checked
- Anything sealed (`D:\automata-eval\`, `data/fam/**`, `data/oracle2/**`), by rule.
- The Rust sources line by line, and whether any installed native build matches them. No native test was run.
- The engine's own 425 tests; the full `tests/` suite (not run: laptop limits).
- The lifelong per-task rows (only committed aggregates were used), so the lifelong against single-shot comparison
  on the same tasks is not computed here.
- Most of `rei/` beyond `solver.py`, `defaults.py`, `meta1.py`, `sm_router.py`, `teach.py` (head), `work.py` (head),
  `backend.py`, and the lines helpers cited; about 60 module-level mutable globals were not all traced.
- Godot scenes, the planet physics, the web build.
- The imported lineages and the earlier REI II results.
- The branches not merged to main.
- Whether Qwen's 32k-token rows match the committed summary (the file is outside git).

## 10. Follow-ups outside this audit's scope
- The `ex nihilo` source folder was moved by the owner to `D:\Repos\old\ex nihilo` (explained after this audit was
  written; not a finding). A few REI files still name the old path under `<home>\source\repos`; update
  those references. It remains a source repository: read-only git only. Not touched here.
- `lineages/eden1/` in the owner's checkout makes `tests.test_provenance` fail there (already in HANDOFF).
