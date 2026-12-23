# P1 CANDIDATES: genuinely different explanations (frozen rule, committed before any result)

**Status:** frozen 2026-12-21, before any screen result. Owner / Astra recovery directive, P1. Branch
`claude/candidates-p1`, from main 3372035. Development material only (dev592, dev83 = EXT-3's 77 converted
development tasks, SM55); sealed material is never read.

## Mechanism (`rei/multihyp.py`, version `mh2`; single-shot extras `MH2` and `MH2V`)

Audit finding addressed: MH1 capped 8 *syntactically* distinct programs before behavioural grouping, and tried constant
substitutions before independent strategies, so behaviourally identical constant variants could crowd out a different
explanation.

1. **Candidate sources with reserved, reclaimable opportunities** (behaviour groups per source):

   | source | slots | how it produces candidates |
   |---|---|---|
   | incumbent | 1 | REI's first fit |
   | backward | 2 | the bidir component alone (forward + certified-witness backward search) |
   | decompose | 2 | REI-best's plan alone (decompose-v1), then deduce alone |
   | conditional | 2 | deduce alone with conditional body synthesis (`induce_cond`), then with divide-and-conquer synthesis (`cover`) |
   | composition | 2 | COMPOSE-1b's stage, twice (the second must differ from the first) |
   | constants | 1 | CONST-1's constraint stage and constant re-solves of the incumbent |
   | neural | 2 | no model yet: slots reclaimed |

   - Structural sources run first. When the incumbent uses at least 2 arbitrary constants, the constants source gets at
     most 10 % of what remains, so structural explanations get the time.
   - Component-alone runs bypass the CONST-1 and COMPOSE stage wrappers (`SKIP` flags), so each source runs its own
     search.
2. **Behavioural grouping before the cap.**
   - Signature on visible + probe inputs. Each group is represented by its simplest program, and the sources that
     produced it are recorded (agreement).
   - Cap: at most 8 groups — the incumbent's group, then each source's reserved slots, then the rest by simplicity.
3. **Probes aimed at disagreements** (type-valid; outputs never known): empty, singletons, duplicates, reversed order,
   negatives, both sides of every constant in the candidates (unexercised branches), repeated transitions, and text
   length / character-class variants. They are followed by REI's random probes, 32 in total.
4. **Selection.**
   - `MH2` (Occam): score = expanded nodes + 3 × arbitrary constants − 2 × (agreeing sources − 1). The incumbent is
     replaced only by a group at least 1.0 better.
   - `MH2V`: the P3 verifier (`rei/verifier.py`, model verifier-42afed287f85) reranks the kept groups, rerank only.
   - Neither ever abstains. The incumbent is kept on timeout: alternatives and selection run under a work limit 5 %
     below the solve's own.
5. **Records per task (`row['mh']`):** candidates, distinct syntax, distinct behaviours, kept / dropped groups, per-source
   yield, chosen group's sources, selection change.
   - **Oracle ceiling (`row['mh_oracle']`):** whether any group's program is hidden-valid. It is judged by the harness
     after the solve, outside the allowance, and recorded as counts only. Hidden information never enters selection.

## Run (Verda, launched by the main session; `experiments/CANDIDATES-P1/verda_candidates.sh`)

- **Setup:** single shot, work 10 s, fresh state, native3 backend, seq-8192 limits (the defaults at 3372035).
- **Arms:**
  - `B` = NEW+ALL+M2r+W2 (the single-shot default);
  - `MH2` = B + MH2;
  - `MH2V` = B + MH2V.
- **Sets:** dev592, dev83, SM55.

## Frozen adoption rule

A selector (MH2 or MH2V) is **adopted** if, against B, all of the following hold:
1. hidden-valid is **not lower on any set** (dev592, dev83, SM55);
2. hidden-valid is **higher in total**;
3. wrong fits (visible fit, hidden-wrong) are **not higher in total**.

If both pass, the one with more hidden-valid in total is adopted (ties: fewer wrong fits, then MH2).

**Reported regardless:** the candidate-set oracle ceiling per set (tasks with a hidden-valid candidate, and B's wrong
fits or unsolved tasks that had one), and the diversity statistics. These decide whether VERIFIER work resumes:
- a ceiling clearly above the selected answers means selection is the bottleneck, and VERIFIER resumes;
- a ceiling close to the selected answers means candidate generation is.
