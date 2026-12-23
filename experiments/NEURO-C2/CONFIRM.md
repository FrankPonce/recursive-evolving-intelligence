# NC2 into the single-shot default: confirmation check (frozen rule, committed before any result)

**Status:** frozen 2026-12-21, before the confirmation run. Owner rule: winners go into the defaults with one check, and
are reverted if worse.

**The change.** The single-shot default profile now includes NC2 (`rei/defaults.py` `DEFAULT_NC2`), with placement
'unused' and scorer v2 (`rei/neuro_c2_model.json` nc2-c8dcb7aceab8), as adopted in run 2 (`RESULT2.md`, PREREG2).
- It coexists with main b3c76dc's default: the D_COVER4 routed specialist, MH2V selection, and TEACH's taught store
  (loaded outside the profile).
- NC2 is installed outermost. The ordinary solve (with COVER-4, MH2V and TEACH) gets the full allowance, and NC2 runs
  only on the allowance a failing solve leaves unused. A solve that returns a program is therefore never changed.
- `REI_LEGACY_DEFAULTS=1` is unchanged: no single-shot mechanism runs.
- `NO_NC2` gives the profile without NC2.
- Run 2 measured NC2 on main's default before TEACH. What TEACH changes here is that a taught solve may fail later
  or more often, which only changes the allowance NC2 gets.

**Arms (bench_mode):**
- `NEW+ALL+M2r+W2` = the new default (D_COVER4 + MH2V + NC2, TEACH loaded);
- `NEW+ALL+M2r+W2-preNC2` = the current main default (D_COVER4 + MH2V, TEACH loaded).

**Runs:**
- single shot, work 10 s, fresh state, native3, seq-8192, on dev592, dev83 and SM55;
- wall 10 s on dev83.

**Frozen rule.** NC2 stays in the default only if all of these hold, new default vs current main default:
1. hidden-valid is not lower on any work set (dev592, dev83, SM55);
2. total wrong fits over the work sets are not higher;
3. hidden-valid on wall 10 s dev83 is not lower.

If any condition fails, NC2 is removed from the default (`DEFAULT_NC2 = ()`) and stays an opt-in extra (`NC2`).

**Reported regardless:**
- per-task gains and losses against the current default;
- the tasks NC2 answered (via `neuro_c2`), and whether each is hidden-valid;
- whether run 2's three NC2 tasks recur: S0-B-C-06, S0-B-L2-02, dev83 list_functions/c174.
