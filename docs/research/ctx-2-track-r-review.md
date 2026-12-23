# Review of the CTX-2 Track R preregistration draft (2026-12-20)

An independent review of `docs/research/ctx-2-track-r-prereg.md` (paper branch, commit adae77c), checked against main
at b068391. **Verdict: not freeze-ready.** Issues 1-8 are blocking.

**Checks that passed:**
- **Hashes:** all 84 prefixes match `experiments/CTX-2/MATERIAL.md`, as do the brief, validator and overlap ids.
- **Commits:** 6544e09, 8e1269c and faa9458 are all on main, and none touches `rei/` after faa9458.
- **Historical arms:** they match CTX-1b's `ARMS` at d9e8a5d.
- **Settings:** v7, `rome-7b12-2` and 10 reference s match `rei/work.py`.
- **Rescaling:** the family rule is ⌈5/8 × 12⌉ = 8 of 12. That is slightly stricter than CTX-1b's 5 of 8, with a null
  probability of 0.194 against 0.363. New contexts scale from −3 over 12 blocks to −4.5 over 18 blocks. The unit and
  direction are unchanged.

## Blocking

1. **No runner supports native3.** CTX-1b's `run.py` treats any backend other than `native` as Python, so passing
   native3 would silently run Python. Name a new runner, `experiments/CTX-2/run.py`, and leave CTX-1b's file frozen.
   Its diff against d9e8a5d may contain only:
   - the G family sets;
   - the native3 switch set, copied verbatim from `gate0.py`, with explicit MEMO_CONCEPTS and MEMO_FAST values;
   - the RAND-pool arm;
   - the rule constants (5 → 8);
   - the v7 integrity definitions;
   - the contrasts.

   An unknown backend must raise an assertion, and every switch value goes in the run config.
2. **The solver pin is loose and circular** ("at or after 6544e09"). Pin the solver so that
   `git diff faa9458 <freeze> -- rei/` contains only the `rand_pool` addition. Identity check: at the freeze commit, the
   5 historical arms reproduce `results/gate0-v7n3` row for row, including activations, counters, per-solve records and
   fingerprints.
3. **Arm inclusion must not depend on run data** ("reported but not run twice"). Always run RAND-hist as a full arm,
   with unchanged code and the historical key `LOCAL+MEM+RAND`. Its pool and sampling order differ from RAND-pool's.
4. **Rule 4 must keep CTX-1b's comparator: ACT vs RAND-hist.** Add a separate, prespecified RAND-pool manipulation check
   that conditions the relevance attribution. A task is eligible when both arms activate something and |pool| > r.
   Report the pool-size distribution and the share of tasks with |pool| ≤ r.
5. **Keep CTX-1b's integrity count** `rejected['missing dependency']` from `rei/context.store` as an integrity failure.
   Report library and consolidation rejections (LIBRARY_REJECT_HOOK, "unknown operator") descriptively, as a separate
   item. The draft conflated the two.
6. **Specify `rand_pool` completely:**
   - the pool is `ranked`, sorted canonically by id;
   - it uses historical RAND's seed formula and samples min(r, |pool|);
   - it returns [] when `ranked` is empty;
   - it is added to ACTS and the `configure` assert;
   - pool size is recorded per task.

   Tests:
   - pool membership equals ACT's;
   - none, act and rand stay byte-identical on golden fixtures from Gate 0;
   - the draw is identical across processes;
   - checkpoint restore works.

   Gate 0 under v7 at the freeze commit must include RAND-pool (6 arms), as must the determinism replicate and the
   runner smoke.
7. **Native failures on sealed material:** native3 runs the whole run, with no mid-run fallback. Any native exception
   counts as a task error and fails integrity. A backend change after launch invalidates the run.
8. **Fill every `[freeze]` item:** the exact SHA, instance type and CPU model, the relaunch limit N, the order of the
   secondary conditions, the store-rejection classification (per item 5), and full hashes.

## Should fix

9. **Primary outcome:** state CTX-1b's definition. It counts the learn and eval phases, excludes the cold start (reported
   separately), and "hidden-valid" means passing all 8 hidden cases.
10. **Add a deviations-from-CTX-1b table**, each row with its approval source. The deviations are: v5 → v7, native v1 →
    native3, the budget-violation count → over-allowance plus overshoot, the machine type, 8 → 12 families, 4 → 6
    streams, and same-pool RAND.
11. **Make the overshoot integrity rule operational,** from the per-solve fields: `overshoot_units` ≤ the crossing
    candidate's recorded charge. Name the count that replaces "budget violations".
12. **Once any outcome is accessible, G0-G11 are spent.** A rerun then needs fresh sealed material, or is labelled
    non-confirmatory.
13. **Unblinding:** live monitoring shows only completion and integrity counters. Per-arm aggregates are computed only
    on the merged complete run. The summary, bootstrap, sign-test and secondary-analysis code is frozen with the
    runner.
14. **Secondary conditions (16 and 32 visible examples):**
    - they run unconditionally, with their arms, streams and determinism checks fixed in advance;
    - define the wrong-generalization rate: visible-fit but hidden-fail, among L1-L3 fits;
    - prespecify two caveats: more visible cases cost more work per candidate, so evidence is confounded with search
      reach; and the RAND seed changes with the visible inputs.
15. **Machines:** specify the fallback if the instance type is unavailable (wait up to X hours, or an allowed
    alternative with its CPU model recorded); lockstep across a relaunch; the number of machines and the shard layout;
    and that the determinism unit runs on a different machine from its primary, as in CTX-1b with (shard + 1) mod n.
16. **Material verification:** the custodian checks all 84 file hashes on every remote machine before start (as
    `verify_sealed.py` did in CTX-1b). Record full hashes of `overlap-ids.json` and `streams.json`, and the
    materializer's commit.
17. **Also evaluate ACT − RAND-hist on rule 1's criteria** (the direct replication of P − RAND), and prespecify how to
    read a disagreement with ACT − RAND-pool.

## Minor

18. **Rule thresholds:** write rule 2 as "≥ −4.5, equivalently ≥ −4 for integer sums". Note that rule 1's 8/12 is
    intentionally a little stricter than 5/8.
19. **Restore CTX-1b's rule-4 reporting:** comparable opportunity (activation-cardinality means within 10 %), plus the
    only-ACT, only-RAND and neither counts.
20. **Statistics details:** specify the bootstrap (resamples, seed, percentile method) and how sign-test ties (zero
    family means) are handled.
21. **Sensitivity analysis:** the overlap-excluded analysis never changes the verdict.
22. **RAND-hist description:** note that historical RAND activates only when ACT's ranked list is non-empty.
