# LESSONS-3: lesson search (A) and counterexample retry (B) on 80 fresh concepts (plan, frozen before launch)

**Status:** plan, mechanisms, runner and tests, 2026-12-23. Frozen by the commit that adds this line; launched once by
the main session. Builder: neuro-a. Material and custody: mbx. Development evidence (same-vendor author).

## Why, from the LESSONS-2 trace (`../LESSONS-2/DIAGNOSIS.md`)

**The 30 missed concepts (SEEDED arm), by first failing step:**
- 19 not found in the work budget;
- 8 gate-rejected, the gate right every time;
- 3 final join.

**Two mechanisms, each aimed at one class.** Both are in `rei/lessons.py`, and each is off unless its arm asks for it:

**A. Lesson search** (aimed at "not found").
- On a taught step that has own pieces, a forward enumeration over REI's **full** operator table runs first. The
  step's own pieces are visible and seeded at level 0: its library pieces, and its procedures whose declared input type
  is the step's input type. The rest of the store stays hidden.
- It gets **5 of the step's 10 s** (`A_FRACTION = 0.5`), and today's solver gets the rest. The total work is the same.
- Steps with no own piece keep today's behavior.
- **Why half:** DIAGNOSIS-2's fast finds used an oracle vocabulary, so they do not give a defensible finer number.
  Half is the neutral split.
- **Reach:** of the 19 not-found first failures, 14 have an own piece (8 a procedure, 6 only library pieces). The other
  5 do not.

**B. Counterexample retry** (aimed at "gate-rejected").
- When the gate rejects a program, its failing cases join the visible cases and the step is searched again (with A if
  the arm has it).
- Each round is gated on **new** cases never shown: gate rounds 1 to 4. Rounds 3 and 4 are drawn from the custodian's
  `draw_hidden` with their own seeds, excluding every earlier input.
- **At most 3 retries, inside the step's own total of 10 + 5 s:** the first solve plus the one relearn the kill-test
  gate already allows.
- If the first program arrives late (say at 9 s), the retries share what is left (6 s, more than the 5 s relearn). A
  retry needs at least 0.5 s left.
- **The teacher's answers are counted** (`teacher_answers`): every gate case shown, counterexamples included. The
  teacher has the exact step function, so this is teacher help, and it is disclosed.

**On the toys** (builder's own, `toys/`, 2 s steps): A found a step program for T1. B turned two threshold concepts
(T2, T3) from missed into acquired, after 2 counterexample rounds each. SEEDED alone missed both.

## Material

80 fresh concepts from mbx, staged by the main session at `D:/Repos/rei-build/lessons3/material/` (never opened by the
builder). SHA-256:
- concepts.json `d27acc9ea832d96d26484255d09bc47decc00ded3a387ac8f79c8950b2182de5`
- concepts.py `ae68ba95e8b8ea8d30ec7f309a46f2adcb6363fededd01e150de13cae2121727`
- witnesses.json `b2cbcc0be3723491d7a8a8a079c459d6bd10ea03f3741799016a8b32b00d7e53`

**Limits from mbx:**
- Of 138 written, 26 were dropped for having no compact witness, 5 for exceeding the kernel's limits, and 26 as not
  fresh.
- Some kept concepts are close relatives of the first batch.
- mbx wrote the witnesses.
- 8 witnesses are exact only within a bound.

## Arms (the same 80 concepts; each concept and arm in its own process)

| arm | what it is |
|---|---|
| CONTROL | no lesson, at the largest chain work among the concept's arms (cap 300 s) |
| HIDDEN | the kill-test chain, procedures hidden (sl1) |
| VISIBLE | the step's own procedure pieces visible (LESSONS-2) |
| SEEDED | VISIBLE, and those pieces seeded at level 0 of BIDIR (LESSONS-2) |
| SEEDED+A | SEEDED, and the lesson search first on steps with own pieces |
| SEEDED+A+B | SEEDED+A, and counterexample retries |

HIDDEN, VISIBLE and SEEDED run LESSONS-2's code path unchanged: `killtest.learn` for every step.

**Development check in the same job, on LESSONS-2's 40 (spent) concepts:** SEEDED+A and SEEDED+A+B, paired against
LESSONS-2's committed SEEDED rows. **Development only, not part of any rule.**

## Rule (written before the run)

**Measure for every comparison, paired by concept** (as in LESSONS-2):

  net = wins − losses − 2 × (extra concepts kept wrong)

The p-value is the one-sided sign test over the concepts that differ.

**(1) The fix:** SEEDED+A+B against SEEDED, **on the 80 alone**.

| verdict | condition |
|---|---|
| **GO** | net > 0 and p < 0.05 |
| **PROMISING** | net > 0, not significant |
| **NOT POSITIVE** | net ≤ 0 |

SEEDED+A against SEEDED is reported to split the credit between A and B, outside the rule.

**(2) Visibility:**
- **(2a) Confirmation:** VISIBLE against HIDDEN **on the 80 alone**. CONFIRMED if net > 0 and p < 0.05; PROMISING if
  net > 0 otherwise.
- **(2b) Pooled:** VISIBLE against HIDDEN pooled with LESSONS-2's 40, **labeled as pooled after a PROMISING first look**.
- **Correction for looks:** VISIBLE against HIDDEN is looked at twice: LESSONS-2's 40, then the pool of 120. The pooled
  test is judged at **α = 0.025**, Bonferroni for two looks. (2a) is a new, separate sample and keeps α = 0.05. (1)
  and (2a) are distinct questions declared now, each at 0.05.

**INVALID:** any row error, or a witness not exact on its concept's cases.

**Also reported:**
- every arm against CONTROL;
- SEEDED+A+B against SEEDED+A;
- SEEDED against VISIBLE;
- per arm: acquired, kept wrong, steps kept, A finds, A seeds, B rounds, steps retried, teacher answers, work.

**What GO would not show:** harmlessness on the 724, which needs its own frozen check before any default. It also says
nothing for independent material.

## Budget and run

- **Estimate:** LESSONS-2 took 9 minutes for 40 concepts × 4 arms (with control) on 4 vCPUs. LESSONS-3 runs 80 × 6
  arms, plus 40 × 2 development cells.
  - About 3.5 times LESSONS-2's work, and slower in wall time where A or seeds run BIDIR on the Python enumerator.
  - **Expect 35 to 50 minutes on 4 vCPUs, or about 20 to 30 on 8** (`WORKERS=8`; work budgets keep results unchanged).
- **Smoke:** `SMOKE=1` on `toys/`, all arms, 2 s steps. It fails (exit 3) unless A finds at least one step and B makes at
  least one round.
- **Command:**
  `MATERIAL=D:/Repos/rei-build/lessons3/material MATERIAL40=<LESSONS-2's staged dir> bash experiments/LESSONS-3/verda_lessons3.sh`
- **Files:** `lessons3.py`, `verda_lessons3.sh`, `toys/`, `../../rei/lessons.py`, `tests/test_lessons3.py`.

## Second freeze (2026-12-23): helpers stay visible (H), before anything has run

**Nothing ran at the first freeze (179a393).** No machine was in stock, and the main session stopped the launcher. The
80 concepts are unspent. This section replaces the arms and rule (1) above. Everything not named here stays as frozen.

**Why:** sm0 found a fault in LESSONS-2's chain (tests/test_compound.py on claude/compound-1, 6e1ec11).
- A kept list piece (a library entry, visible to every stage) may call a learned number procedure.
- While rei/relevant.py hides the store and `taught.visible` offers only the step's own procedures, that helper is
  hidden. So the list piece fails one step after it was kept.
- **Confirmed on this code path:** every arm calls `stones.solve`, which hides the store. `rei/lessons.py`'s
  `_store_hidden_except(procs)` (A) and the final step offer only `procs` the same way.
  - `tests/test_lessons_h.py` reproduces it with the real `Rei._named` and `taught.HIDDEN`. A step whose correct
    program calls such a list piece does not evaluate without H, and does with H.
  - The same file shows the stored piece runs outside the lesson in a fresh REI holding the saved store (library plus
    procedures), and does not run if the procedure is left behind.
- **How much it cost LESSONS-2 cannot be told from tr2's trace.** The trace records each step's store kind and child
  counts, but not whether a kept list piece calls a procedure, nor which children a step has.
  - The new counter `lib_calls_proc` (kept list pieces whose program calls a kept procedure) records it from now on.
  - The HIDDEN arms of sl1 and LESSONS-2 carried the same fault: the hiding was the same.

**H:** `rei/lessons.py helpers_closure` and `visible_helpers` (own switch, used only by the H arms).
- Every learned procedure that a visible piece calls, directly or through other pieces (procedure helpers included),
  joins the offered set. The H arms therefore see the step's own procedures plus those helpers.
- Seeds stay the step's own procedures only.
- It has the same semantics as COMPOUND-1's `procedure.called` (sm0). It is written once in `rei/`, so both
  experiments can import one version; COMPOUND-1 is not merged yet.

**Arms (second freeze):** CONTROL, HIDDEN, VISIBLE, SEEDED, **SEEDED+H**, **SEEDED+H+A**, **SEEDED+H+A+B**. SEEDED+A and
SEEDED+A+B without H are dropped: without H, A and B would be judged on top of the fault.

**Rule (1), replaced:** the candidate is **SEEDED+H+A+B against SEEDED**, on the 80 alone, paired by concept.
- **GO** if net > 0 and the one-sided sign test gives p < 0.05.
- **PROMISING** if net > 0 otherwise.
- **NOT POSITIVE** if net ≤ 0.

**Credit arms, no verdict:** SEEDED+H against SEEDED, SEEDED+H+A against SEEDED+H, SEEDED+H+A+B against SEEDED+H+A.

**Rule (2) is unchanged:** VISIBLE against HIDDEN on the 80 at α 0.05, and pooled with LESSONS-2's 40 at α 0.025.

**Development check on the 40 (spent), in the same job:** SEEDED+H, SEEDED+H+A and SEEDED+H+A+B, paired against
LESSONS-2's committed rows. Development only.

**Smoke:** the builder's toys now include T4. Its root needs a list piece whose body is a number procedure kept one step
earlier, so it is the H case. The smoke still fails unless A finds a step and B makes a round. It also prints the
helpers H made visible.

**The witness risk is settled:** mbx ran the runner's own witness command, 80 of 80 exact.

**Estimate:** 80 × 7 arms plus 40 × 3 development cells. About 40 to 55 minutes on 4 vCPUs, or 22 to 32 with
`WORKERS=8`.

**On the toys at 2 s steps (local, Python backend):**
- T4 is missed by SEEDED (its list piece kept, the root not found) and acquired by SEEDED+H, with 1 helper made
  visible.
- SEEDED+H+A+B missed T4. The lesson search took half of the middle step's 2 s and found nothing, and the solver missed
  it in the other half.
- So A can cost a step that the solver alone would get: A's share is taken from the solver. This is a known risk of A,
  stated before the run.

## History after the second freeze

- **d2532d1 (main session):** the second freeze's Verda script (dca7b73) did not parse, because of an apostrophe inside
  a `${MATERIAL40:?...}` message in double quotes. The first launch stopped before the smoke, and no material was read.
  The main session changed that message text only (no arm, rule or budget) and launched from d2532d1.
- **9b13967:** `tests/test_verda_scripts_parse.py` (bash -n over every Verda script) was added after this fault. It is
  not part of the run.
