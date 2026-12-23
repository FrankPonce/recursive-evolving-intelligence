# TEXTBOOK-3: the textbook last (FROZEN 2026-12-23, before any run)

**Question:** TEXTBOOK-2's PICK6 gained +17 on F0-F7, but wrong answers rose from 16 to 29 and the median solve took 2.99 s instead of 1.13 s. Does the same textbook, offered only after REI's
ordinary stages found nothing, keep the gain with fewer losses and less time?

Taught knowledge, development evidence. Work, reasons and estimates: `PLAN-DRAFT.md`. Where the two differ, this file holds. The commit that adds this file is the freeze.

## Arms

| arm | what it is |
|---|---|
| BASE | REI's single-shot default, no textbook |
| PICK6 | TEXTBOOK-1's arm, unchanged: picker and six functions before the solve |
| LAST | the same picker, textbook and charges (`experiments/TEXTBOOK-1/offer.py`, `textbook.py`, unedited), after the ordinary stages (`last.py`) |

Work budget 10 s, seq-8192, native3, one exam per task, all three from the freeze commit. The engine, `rei/` and `native/` are main `968a739`, unedited; `bench_mode.py` gained one switch, `REI_TEXTBOOK_PLACE`.

## How LAST splits the 10 s

| part | gets |
|---|---|
| 1. BASE's stages | today's caps, unchanged; stopped at **8 s** if still at work |
| 2. A program fits: check of alternatives | as today, up to 10 s. The textbook has no turn |
| 3. Nothing fits: picker, then COMPOSE-1 with the six functions | 2 s for both, COMPOSE-1 at most 1 s of it. A textbook answer then goes through the check of alternatives too |
| 4. Still nothing: NEURO-C2, without the functions | what is left |

**BASE's answer stays when BASE answers.** Two things can still take one away, both by the work limit: an ordinary stage that would have answered after 8 s, and NEURO-C2, which now runs later and
with less. Both are listed one by one, with stage and time.

**Changed from the draft while building:**
- **The last stage is stopped at 8 s; its cap is not lowered.** Until 8 s everything is then exactly BASE. A lower cap could have changed what the stage tries before 8 s.
- **No reserve in the check of alternatives.** Otherwise the check of a BASE answer would have been shorter than BASE's.
- **Tasks the picker or COMPOSE-1 cannot take** (anything but lists of integers in and out) get no reserve and no picker. LAST is BASE there.

## Tasks

- **The 724 development tasks** (dev592, dev83, sm55), as in TEXTBOOK-1. The verdict comes from these.
- **CTX-1b's F0-F7**, 1,184 single-shot tasks, as in TEXTBOOK-2. **Reused, and it can only warn:** I saw F's counts by BASE and PICK6 answer before and while designing LAST. The files stay on the machine; ids, flags, counts and
  properties come back.

AB-1's and AB-2's files are not used (not approved).

## Rule

Score = extra right - 2 x extra wrong. p: one-sided paired sign test over the tasks that change between right and not right. On the 724:

1. **LAST against BASE:** score above 0 and p < 0.05, otherwise **LAST ENDS**.
2. **LAST against PICK6,** the same score directly between the two: above 0, **LAST IS THE CANDIDATE**. Otherwise **PICK6 STAYS THE CANDIDATE** and LAST is kept as the faster option.
3. **F:** a score of LAST against BASE that is not above 0 is reported as a WARNING next to the verdict. A good F result confirms nothing.

No change after the run and no second variant. No default follows from it: the default gate is a separate decision of the main session.

## Checks; if one fails there is no verdict

- A row for every task in every arm, no error.
- Where the textbook had no turn, every row of LAST equals BASE's in all fields but the clock and the two records of the textbook's turn. Where it had one, BASE has no answer, or NEURO-C2's, or one from a stage that was
  still at work at 8 s.
- LAST on a quarter of the tasks, in reverse order and with another hash seed: every row equal.
- Textbook, picker and charges are TEXTBOOK-1's files.

## Wrong answers

On F, answers with a textbook function on tasks without a BASE answer stood at 51 right and 11 wrong. The result counts right and wrong for PICK6 and LAST by these properties: number of examples, different outputs, program
size, number of functions, fixed k, rank in the picker, behaviors among the fits, values shown per program node, work used, and stage. **Exploratory:** it can suggest a guard, but any guard it suggests must be tested on other tasks, because
F is then used up for it. A guard pays only where fewer than two thirds of the refused answers are right.

## Time

Every sixth of the 724, one run at a time, with clocks around the picker, COMPOSE-1's call and the functions. One call from Rust into Python and back is measured apart, as an upper bound.
**The operators go to Rust if they and those calls make up at least a third of LAST's extra time over BASE.** Otherwise the largest other part comes first. Aim: a median wall time of at most 1.2 times BASE's.

## Run

`verda_textbook3.sh`: one machine with 8 vCPU, `SMOKE=1` first. Expected from TEXTBOOK-1 and 2 on 8 vCPU: smoke 4 minutes, full run about 35 minutes. Staged: `data/dev`, `data/ext3/dev_native_all.jsonl`, `data/fam`.

**My estimate, before the run:** on the 724 a score of +22 to +38 against BASE (PICK6 had +37), so probably not above PICK6. On F +12 to +25 (PICK6 had +17).
