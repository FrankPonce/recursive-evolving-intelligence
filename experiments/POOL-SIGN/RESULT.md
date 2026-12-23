# POOL-SIGN: element pools sampled on negative values too: result (2026-12-22)

**Verdict under the frozen rule (`PREREG.md`): KEEP OFF.** POOLSIGN solves no more tasks than the default (268 each), so
condition 2 fails. Conditions 1, 3 and 4 hold. Development evidence.

As stated before the run, this means **no gain on these sets, which can barely show one**: of their 754 tasks, 4 have a
negative number in the visible inputs and 17 in the visible outputs. It does not show that signed pools have no value on
signed data.

Run once at `ca7fa27` on Verda (AMD EPYC 7C13, 8 workers, 11 min): native3, accounting v8, work 10 reference s per solve,
learning off, 0 errors, unit gate passed. Aggregates: `results/`.

## Screen

Hidden-valid / wrong fits, and total work in reference seconds:

| set | tasks | default | default + POOLSIGN | wins / losses |
|---|---|---|---|---|
| dev592 | 592 | 183 / 2, 4,847.8 s | 183 / 2, 4,846.2 s | 0 / 0 |
| dev83 | 77 | 25 / 6, 526.6 s | 25 / 6, 526.4 s | 0 / 0 |
| SM55 | 55 | 37 / 1, 347.6 s | 37 / 1, 347.3 s | 0 / 0 |
| strings | 30 | 23 / 5, 114.5 s | 23 / 5, 114.3 s | 0 / 0 |
| **total** | **754** | **268 / 14** | **268 / 14** | **0 / 0** |

Both arms return the same program on all 754 tasks. The bodies that the change adds, and the 18 it loses to the pool cap
(`NOTES.md`), decided nothing here.

## Sign-heavy tasks (descriptive only, written by the mechanism's author)

Both arms: 9 of 12 hidden-valid, 1 wrong fit. POOLSIGN used 9 % less work (76.4 against 84.3 reference s). Most of the
saving is on two tasks that the default solves through decomposition and POOLSIGN finds directly:

| task | default | POOLSIGN |
|---|---|---|
| sum-abs | decompose, 6.90 s | bidir, 4.19 s |
| max-abs | decompose, 6.91 s | bidir, 2.08 s |

So the missing bodies are reached once the sample holds negatives, but the default already gets to `abs` by other routes
(deduce lists it explicitly). On these 12 tasks the defect cost work, not solves.

## The two arms shared one work bank

The default scores 37 / 1 on SM55 here and 36 / 1 in the same day's other runs. **Cause confirmed from the saved rows:
both arms drew on one META1V2 work bank.** Nothing was rerun. `bank_check.py` reproduces this section
(`results/bank_check.json`).

- **Shared.** The harness gives each worker one Rei, and the bank belongs to the Rei. On the four sets, the balance one
  arm leaves is the balance the other arm starts from in 1,476 of 1,476 adjacent rows.
- **Effect.** Both arms deposit, so balances and bonuses are larger than for the default alone. The default's bonuses on
  SM55 sum to 7.27 s here and 3.07 s in STRING-FIX's one-arm baseline (dev592: 128.9 s and 92.0 s).
- **The extra solve** is `SM0-D3-satreset4-P`. Its bank held 3.60 s here and 1.78 s in the one-arm run, so its bonus was
  0.36 s instead of 0.18 s. The bonus enlarges every stage's share: deduce's cap rose from 1.873 to 1.903 s, and deduce
  found the program, at 2.72 s in total. The one-arm run spent its whole allowance without a fit.
- **Nothing else differs.** On dev592, dev83 and SM55 together, all 171 tasks with an equal bonus in the two runs have
  identical work and programs.

**The default's own SM55 figure is therefore 36 / 1.** The 37 / 1 belongs to this two-arm setup.

**Could sharing hide a difference between the arms? In principle, yes.** Work that one arm saves also raises the other
arm's bonus, so an advantage in cost is partly given away. There is no sign of it here: the two arms' bonuses on the same
task differ by at most 0.23 s, and the programs are identical. But `satreset4` shows that a bonus difference of 0.18 s can
decide a task, so the rows cannot prove that separate banks would have given the same result. The verdict under the frozen
rule stands.

Other runs that put two arms with META1V2 through one Rei have the same exposure, unless an arm has its own bank key, as
BANKT does on main. Future screens should give each arm its own bank.

## Limits

- The four sets hold almost no signed inputs, and the 12 signed tasks have one author, who also wrote the mechanism.
- One iteration, as frozen: no other sample or cap was tried.
