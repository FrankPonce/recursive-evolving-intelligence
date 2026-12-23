# LESSONS-2: result (2026-12-23)

**Run:** freeze `20f71c2`, launched once by the main session together with SEEDED-1. Verda, AMD EPYC 9655, 4 vCPUs,
9 minutes, exit 0. Smoke first, no errors. Arms HIDDEN, VISIBLE and SEEDED; SEEDED joined because SEEDED-1 was net
positive.

**Material:** 40 fresh concepts (ids L01 to L40) from mbx, with witnesses exact for 40 of 40. Development evidence.
**Material limits** (from mbx):
- A blind same-vendor author wrote 70 concepts.
- mbx kept the first 40 that were fresh and had a witness of at most 28 nodes.
- 13 were dropped for having no compact witness, so the set leans toward what REI's language expresses compactly.
- mbx wrote the witnesses.

**Aggregates:** `results/run1/` (`summary.json`, and `rows.jsonl` with ids, flags and counts).

## Verdict under the frozen rule

**PROMISING (more concepts next, not a stop).** VISIBLE against HIDDEN, paired by concept:
- 4 wins (L01, L08, L10, L26), 0 losses, 0 extra concepts kept wrong. Net +4.
- One-sided sign test p = 0.0625. GO needed p < 0.05, which means 5 wins with 0 losses.

| arm | acquired (of 40) | concepts kept wrong |
|---|---|---|
| CONTROL (no lesson) | 0 | 0 |
| HIDDEN | 5 | 0 |
| VISIBLE | 9 | 0 |
| SEEDED | 10 | 0 |

**Also reported (same measure, not the primary comparison):**

| comparison | wins | losses | net | p (one-sided) |
|---|---|---|---|---|
| VISIBLE vs CONTROL | 9 | 0 | +9 | 0.002 |
| HIDDEN vs CONTROL | 5 | 0 | +5 | 0.031 |
| SEEDED vs HIDDEN | 5 | 0 | +5 | 0.031 |
| SEEDED vs VISIBLE | 1 (L32) | 0 | +1 | 0.5 |
| SEEDED vs CONTROL | 10 | 0 | +10 | 0.001 |

Every acquired concept's final program calls a kept piece in every arm.

## Steps (descriptive)

| | HIDDEN | VISIBLE | SEEDED |
|---|---|---|---|
| steps taught: outer / element | 153 / 101 | 153 / 101 | 153 / 101 |
| steps kept: outer / element | 53 / 58 | 69 / 66 | 71 / 68 |
| kept pieces wrong on hidden cases | 3 | 3 | 2 |
| kept steps calling an earlier piece / an offered piece | 35 / 0 | 67 / 41 | 71 / 45 |

- Steps skipped as bare: 131. Repeats: 9.
- Work: chains 1,638 / 1,515 / 1,462 reference s (HIDDEN / VISIBLE / SEEDED); controls 1,486.

## Why the other 30 concepts are not acquired (descriptive; first reading from the per-concept counts)

**For SEEDED (30 not acquired):**
- **27 have at least one inner step not kept:**
  - 6 miss exactly one inner step;
  - 6 miss two;
  - 15 miss three or more;
  - 5 kept no inner step at all.
- **3 kept every inner step, and the final step found nothing.**
- In none of the 30 did the final step find any program.
- **Inner steps:** 102 of 185 kept across the 30.
- **VISIBLE:** 31 not acquired, 2 with every inner step kept.

**What the rows cannot say:**
- They hold per-concept counts, not per-step order or outcome.
- So they cannot give the **first** step that fails, nor whether it was not found, rejected by the gate, or unreachable
  because an earlier piece was missing.

**Missing field and diagnostic:** a per-step trace. A traced replay of the VISIBLE and SEEDED chains on the same 40
concepts (now spent for development) records it: `trace2.py`, `verda_trace2.sh`, `DIAGNOSIS.md`. The replay is checked
against these rows.

## What this shows and what it does not

**Shows (development material, one run, a teacher with the reference program):**
- On 40 fresh concepts, the kill-test chain acquired 5 with hidden pieces and 9 with only the step's own pieces visible.
- VISIBLE won 4 and lost none against HIDDEN. No concept was kept wrong in any arm.
- The no-lesson control acquired none at the largest chain work.

**Does not show:**
- A significant VISIBLE effect: p = 0.0625 for the primary comparison.
- Harmlessness on the 724, which was not measured.
- Anything for independent material: the author is same-vendor, and the material leans toward compact witnesses.

## Annotation (2026-12-23): the hidden-helper fault

This is annotation only. The verdict and every number above are unchanged.

- **The fault:** this experiment solved with learned procedures hidden from ordinary search (rei/relevant.py
  `installed()`, `taught.HIDDEN`). Under that setting, a kept library entry (a list piece) that calls a learned procedure
  stops running, because its helper is hidden. sm0 found this; LESSONS-3 measured it.
- **What it means here:** where the run kept such pieces, results that depend on them may be understated, and a
  negative result may be more negative than the mechanism deserves. How much is not known: whether any kept piece here
  called a procedure is not recorded.
- **Since 2026-12-23**, rei/taught.py keeps such helpers visible by default (`taught.HELPERS`; see
  experiments/LESSONS-3/RESULT.md). The behavior is identical whenever no library entry calls a procedure.
  `REI_TAUGHT_HELPERS=0` restores the behavior this run had, for exact replays.
