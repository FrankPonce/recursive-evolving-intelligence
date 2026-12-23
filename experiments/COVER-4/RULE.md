# COVER-4: COVER as a routed specialist, with structural regularization; frozen specialist rule

Written and committed **before** any result (2026-12-21). Development material only. This follows the owner's decision
(via Astra's recovery directive): COVER moves to specialist deployment, not a universal default. COVER-3 showed COVERs
at 230 / 13 against B at 207 / 12; its one extra wrong fit was the evidence-limited SM0-D4-track6-T.

## Mechanisms

1. **Router** (`rei/sm_router.py`). It routes a task to the conditional synthesizer only from legitimate information:
   - an explicit declared task or environment type (`Rei.task_type`, or the task's `type` / `env` / `types` field,
     matched as whole tokens);
   - otherwise, structural features of the VISIBLE cases: flat integer sequences over small alphabets (at most 6 input
     and 8 output symbols), plus one of the shapes trace, inverse, observation, final or plan (defined in the module
     docstring).

   It never uses benchmark names, families, files, ids or hidden data (a test checks that ids and hidden cases do not
   change the decision). Non-routed tasks run the single-shot profile unchanged. The decision is logged per row
   (`route`).
   - On SM55 (generator v2) the router sends 54 of 55 tasks. The exception, random3x2s11-C1, has outputs that are a
     function of the current input alone.
   - The router is environment-independent: typed observation sequences in, a decision out.
2. **COVER-4** (`cover.RANK`). Exact-fit trees are generated from 5 predicate and label variants: all; small literals
   only; no residue; small literals and no residue; support at least 3. They are ranked by
   C(P) = L + λ·(literal bits) + μ·depth + ρ·(predicate complexity) + ν·(low-support leaves), with λ = μ = ρ = 1 and
   ν = 3; literal bits are log2(|c| + 1) + 1, so `x > 95` costs more than `x > 5` but stays available. Outside the
   finite-table regime (some variable takes more than 6 distinct values), a tree must also be STABLE: rebuilt on 3
   deterministic row folds, it must predict the omitted rows with mean accuracy ≥ 0.75. Visible data only.
3. **COND's displacement** (its 2 dev592 losses) is left to the shared scheduler the native session is building. Shares
   are not changed here.

## Arms (bench_mode PROFILE arms on B = NEW+ALL+M2r+W2)

| arm | role |
|---|---|
| B | the current single-shot default |
| B + D(COVERs) | specialist dispatch to COVER with COVER-3's strict acceptance |
| B + D(COVER4) | specialist dispatch to COVER-4 |
| B + COVER4 (universal) | reference only (not a candidate) |

**Sets:** dev592, dev83, SM55. Work 10 reference seconds (v8, seq-8192), native3, a single shot from a fresh state.

## Frozen specialist rule (owner's acceptance philosophy)

The routed set R is the tasks whose D-arm rows have a `route` other than "not routed". A specialist arm X in
{D(COVERs), D(COVER4)} advances if ALL of these hold:
1. **Targeted gain:** hidden-valid(X) > hidden-valid(B) on the routed tasks, summed over the sets. Wrong fits and
   unanswered tasks on R are REPORTED, not gated.
2. **No harm outside the class:** on the non-routed tasks, hidden-valid(X) ≥ hidden-valid(B) on every set. The identity
   rate of the rows against B (fit, hidden validity, program) is reported. The router's own charge can shift work
   units, so byte identity is not required.
3. **dev592 and dev83 not lower in total:** hidden-valid(X) ≥ hidden-valid(B) on each.
4. **Integrity:** compiled disagreements 0 and errors 0, for X and B; the route decision for every task is identical
   in D(COVERs) and D(COVER4), since it is a function of the visible task only.
5. **The unit gate passed.**

Correct, wrong and unanswered are reported separately per arm, set and routed / non-routed class.

If both specialists advance, the better one has more routed hidden-valid, then fewer routed wrong fits. It is deployed
as a specialist, meaning routed tasks only. This is not a universal-default change, and `REI_LEGACY_DEFAULTS=1` stays
untouched.

**Retrospective target** (a target, not a result): about 231 / 13 against 207 / 12 overall.
