# Second (pre-freeze) review of CTX-2 Track R (prereg 5af085a, code 56e0312), 2026-12-20

**Verdict: not freeze-ready.** 2 blocking, 7 should-fix and 7 minor items. Of the first review's 22 issues, 15 are
resolved and 7 partially resolved.

**What checks out:**
- The rei/ diff against faa9458 is rand_pool only.
- The native3 switches are copied verbatim, with MEMO_FAST and MEMO_CONCEPTS explicit.
- The rule constants agree between run.py and analyze.py: 8 of 12, and −0.25 per block.
- The bootstrap (10,000 resamples, seed 20261220, percentile) and the sign test (zeros dropped) are correct.
- Rule 4 is ACT vs RAND-hist; RAND-pool decides attribution.
- Both observe-only wrappers return the same values and raise the same exceptions. Their stats are not fingerprinted.

**Decisions:**
- **Exclude 8ccacfa.** Track R contains no CONST-1 code, and `deduce.K` installs nothing during a scan, so the bug path is
  unreachable. Including it would add a second rei/ diff and a new uncaught error.
- **The freeze SHA is not 56e0312.** It will be the commit holding the fixed runner, analysis, tests and launcher, merged
  with the final prereg into one commit on main. Then, at that SHA: the equivalence suite, the 6-arm Gate 0, the full
  identity check and the runner smoke. Their results go in a later results-only commit.

## Blocking (code: native session)

1. **analyze.py must check the run's configuration**, and the launch command must be pinned. The runner's defaults
   differ from the prereg (`--backend native`, `--reps 2`, no `--det-stream`). Without `--det-stream`, the determinism
   integrity counts are silently 0.
   - Pin in prereg §10: `--streams … --secs 10 --reps 1 --backend native3 --budget work --r 4 --workers 8
     --det-stream G0-G3:XYZW --shard i/6 --seed 20261219 --cpu <one string>`.
   - analyze.py refuses any run whose config or recorded switches differ: native3 with all switches true, v7,
     rome-7b12-2, 10 s, r = 4, the 6 arms, the 6 G streams, reps 1, the det stream, and all integrity keys present.
   - Add a test.
2. **Validate the overshoot ceiling before freezing.** v7 lets one candidate's charges accumulate before the check.
   Those can include several nested metered executes of learned or activated abstractions, and MEMO_FAST replays
   applied in one step. Compute overshoot ÷ ceiling per arm from the gate0-v7n3 full per-solve records and from the
   6-arm Gate 0 at 10 s. If anything exceeds the ceiling or the margin is thin, redefine the bound, e.g. by recording
   the crossing charge with an observe-only runner wrapper of `Meter.charge`.

## Should fix

3. **Per-solve records** (code): write the `meter.solves` fields into each row (units, allowance, accepted, exhausted,
   overshoot), zipped as gate0_ctx2.py does. Extend the determinism pair comparison to the activation sets, pool sizes
   and per-solve fields. Otherwise narrow prereg §9 and §14.
4. **Remove run.py's competing verdict** (code): the `FROZEN rule evaluation` / `draft_rule` block attributes with
   P − RAND, i.e. RAND-hist. Remove it, or label it non-decisive. Clean the stale comments, the docstring, and
   `experiment='CTX-1b'`.
5. **Unblinding through --merge** (code): merge prints only completeness and integrity unless the run is complete.
   Per-arm totals and contrasts are not printed by merge at all; analyze.py produces them.
6. **RAND-pool attribution reading** (code and text):
   - record ACT's counterfactual top-r ids next to the draw in the RAND-pool arm (stats only);
   - §5 says "the arm's own ranked list";
   - prespecify that if more than 50 % of eligible tasks have |pool| ≤ r, attribution is reported as uninformative.
7. **Native-failure classification** (text, plus reporting in code): only exceptions escaping solve are task errors.
   The solver's caught soft errors and native3's designed per-search fallbacks are reported descriptively. Or make
   soft errors an integrity count; choose one and state it.
8. **Launch artifacts** (code): a CTX-2 launcher; a sealed-hash verification script run on every machine before the
   start (84 files; modeled on CTX-1b's verify_sealed.py); and v16/v32 stream construction, since `make_streams`
   hardcodes `-io.json`. Name them in prereg §6, §7 and §10.
9. **Fallback machine vs merge** (code and text): merge asserts identical cfg across shards, including `--cpu`.
   Prespecify one `--cpu` string for both CPU models, or exclude cpu from the merge check, and record the model per
   machine.

## Minor

10. **§3 diff list** (text): include the observe-only wrappers and their record fields (switches, library
    rejections, pool_size, _count_merge).
11. **Ceiling input count** (text): the ceiling uses the session's maximum visible-input count. It equals the task's,
    since every task has 8, 16 or 32 cases. Say so.
12. **Sensitivity analysis** (code): report the number of rows the exclusion list matched, and refuse 0 matches.
    Recompute rule 3 too, or narrow §11.
13. **Secondary runs** (code): analyze_secondary checks that the run really is v16 or v32, and reports its integrity
    and determinism counts.
14. **Missing-dependency count** (code): sum over all of FRESH's sessions; each starts a new REI. The single
    cumulative read is inherited from CTX-1b.
15. **Proposal §4 secondaries and approvers** (text): state the proposal's §4 secondary analyses as dropped or
    descriptive. Name the approvers of deviations D3 and D4.
16. **Housekeeping:**
    - code: make the pool-size wrapper idempotent;
    - text: note that `pool_size` lives in the pickled, write-only `ctx['stats']`;
    - text: state that `--rerun-flagged` is unused;
    - text: freeze-check results go in a later results-only commit.
