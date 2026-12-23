# META-1 v2 in the single-shot default: per-Rei work bank (frozen rule, one confirmation run)

**Status:** frozen 2026-12-21, before any result of this configuration. Owner update: make META1V2 part of the default
if it can be done before the last Verda run finishes. That overrides "no further tests" for this one item. Branch
`claude/meta1-default`, from main cbcb8c1 (META-1 merged opt-in).

## The change

The default runs META1V2 with **no external ledger at runtime**.

- **Policy (unchanged from PREREG2):** MH2 is skipped only where P(replace) < 0.05 (`rei/meta1_mh2_policy_v2.json`).
- **Per-Rei work bank** (`rei/meta1.bank_installed`, installed outermost in the profile):
  - **Deposit:** when the policy skips MH2, the bank receives 0.25 × (the allowance the solve has left − the 5 %
    reserve), in work units or wall seconds.
    - MH2 is allowed the whole remainder (`ALT_SHARE` = 1.0), and on Stage A's generated tasks it spent about 40 % of
      it.
    - So 0.25 is a conservative fraction of the work a skipped MH2 would have spent.
  - **Bonus:** before each solve, bonus = min(1.0 s, bank / 10), paid only from a positive bank, by extending the
    solve's allowance. The solve and NC2's leftover see allowance + bonus.
  - **Withdrawal:** after the solve, the bank pays only for work spent beyond the base allowance.
    - A solve that finishes within its base allowance costs the bank nothing, so only solves still searching past
      their base use the bonus.
    - The meter's one-charge overshoot on exhausted solves is also withdrawn, which slightly works against the policy.
  - Bank, bonus, deposits and withdrawals are recorded per solve (bench rows: `meta1_bank`).
- **Expected total work** stays at or below the fixed policy's by construction: withdrawals never exceed what was
  banked, and each deposit is a conservative fraction of skipped work. This is an expectation, not a per-run identity,
  so condition 1 below checks it.
- **Opt-out:** `NO_META1` (bench arm `NEW+ALL+M2r+W2-noMETA1` = D_COVER4 + MH2V + NC2, the current main default).
  `REI_LEGACY_DEFAULTS=1` is unchanged. META1V2 is added only when MH2V is in the profile.

## Run (`experiments/META-1/verda_meta1_default.sh`, SMOKE=1 first)

- Arms in each invocation: `NEW+ALL+M2r+W2` (new default) and `NEW+ALL+M2r+W2-noMETA1` (current main default),
  `--arm-order rotate`.
- Work 10 s on dev592, dev83 and SM55 (one invocation each).
- Wall 10 s on dev83, three independent invocations, each with both arms rotated (the owner's median-of-three rule;
  rotation answers the first-arm effect).

## Frozen rule

META1V2 stays in the default only if all of these hold, new default vs current main default:
1. total work units over the three work sets are not higher;
2. hidden-valid is not lower on any work set;
3. total wrong fits over the work sets are not higher;
4. the median, over the three wall runs, of total wall seconds on dev83 is not higher;
5. the median wall hidden-valid on dev83 is not lower.

If any fails, META1V2 stays opt-in, as merged at cbcb8c1, with this record.

**Reported regardless:**
- per-task differences;
- MH2 skipped / run;
- bank statistics: deposits, bonuses paid, withdrawals, final banks per worker.
