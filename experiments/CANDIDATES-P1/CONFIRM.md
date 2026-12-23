# MH2V into the single-shot default: confirmation check (frozen rule, committed before any result)

**Status:** frozen 2026-12-21, before the confirmation run. Owner rule: winners go into the defaults with one check, and
are reverted if worse.

**The change.** The single-shot default profile now includes MH2V (`rei/defaults.py` `DEFAULT_SELECTION`), alongside
main's D_COVER4 routed specialist (f391fe0).
- `REI_LEGACY_DEFAULTS=1` is unchanged: no single-shot mechanism runs.
- `NO_MH2V` gives the profile without MH2V.
- MH2V was adopted in P1 run 2 (`RESULT2.md`), measured without D_COVER4.
- **Interaction:**
  - On routed tasks the incumbent comes from COVER-4. MH2's conditional source swaps `induce.synthesize` only for its
    own runs and restores it; every installer saves and restores.
  - Its cover run then also uses COVER-4's ranking (the specialist's flag stays on), so it tends to duplicate the
    incumbent there.
  - On non-routed tasks MH2V runs exactly as measured.

**Arms (bench_mode):**
- `NEW+ALL+M2r+W2` = the new default (D_COVER4 + MH2V);
- `NEW+ALL+M2r+W2-preMH2V` = the current main default (D_COVER4 only).

**Runs:**
- single shot, work 10 s, fresh state, native3, seq-8192, on dev592, dev83 and SM55;
- wall 10 s on dev83.

**Frozen rule.** MH2V stays in the default only if all of these hold, new default vs current main default:
1. hidden-valid is not lower on any work set (dev592, dev83, SM55);
2. total wrong fits over the work sets are not higher;
3. hidden-valid on wall 10 s dev83 is not lower.

If any condition fails, MH2V is removed from the default (`DEFAULT_SELECTION = ()`) and stays an opt-in extra.

**Reported regardless:** per-task losses against the current default, routed-task results, and the oracle ceiling and
diversity counts of the MH2V rows.
