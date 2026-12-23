# CONSOLIDATE-MEM: library abstractions over procedural memories (preregistration DRAFT, 2026-12-20)

**Status: draft for Astra; not frozen; nothing implemented.** It follows STORE-1, per Astra's order of remedies:
translation, then stage-tagged storage, then activated-memory consolidation as its own experiment.

## The gap (STORE-GAP §2)

- **What happens.** Consolidation's type filter silently rejects library candidates that call an activated memory
  (`d_m…`): 16-64 per trajectory in the A0/S0 trunks. Activated memories are installed only while a task is solved,
  not at consolidation.
- **What survives.** The procedural store keeps each whole solution, with the memory as a private dependency.
- **What is lost.** An abstraction built on top of a recalled memory never enters the library vocabulary. So recursive
  abstraction stops at the memory boundary: library depth cannot grow through memories.

## Mechanism under test (switch, default off)

**Memory-dependent library candidates.** At consolidation, a candidate subtree that calls stored memories is
type-checked with exactly those memories installed (as `context.activated` installs them).
- If it passes, the library entry carries those memories as **private dependencies**, as `context.store` does for
  solutions. The memories become dependencies, never searchable operators by themselves.
- The entry enters the context vocabulary like any library entry.
- Unchanged: search, recall, the memory store and activation. No new operator. No global environment change.

## Arms

- **B0:** the incumbent.
- **C:** B0 + memory-dependent consolidation.

Optional, only if STORE-1 is adopted: **C+S**, with STORE-1 on in both arms' base.

Material: development rotations S0-S3 × 4 orders, 8 sessions, 10 reference seconds, native2, current accounting.

## Proposed gates (to freeze before any result)

**Integrity:**
- switch-off identity;
- determinism (fresh-process repeat);
- dependency completeness: every new entry's private dependencies resolve after a checkpoint restore, and the entry
  executes in the base stage;
- accounting: entries are charged their expanded execution, including the memories they call.

**Verdicts:**
- **inconclusive:** fewer than 5 memory-dependent library entries created in total.
- **fail:** exam hidden-valid solves C − B0 < 0 overall; or any stream more than 1 below; or controls lower by more
  than 1 per stream (crowding, as in LIFE-1 and ADMIT-1).
- **recursive-acquisition evidence:** C's maximum library depth > B0's, and ≥ 3 later hidden-valid solves call a
  memory-dependent entry, directly or transitively.
- **improvement:** recursive-acquisition evidence, and exam solves C − B0 ≥ +2.

**Measures:**
- memory-dependent entries created and used;
- library depth distribution;
- activation-slot composition (crowding);
- charged units;
- per family and stream.

## Open questions for Astra

1. **Bound the vocabulary growth.** For example: at most K memory-dependent entries per consolidation round, ranked by
   recurrence as today.
2. **Probation.** Should these entries pass ADMIT-1-style probation? ADMIT-1 found probation costly, so the default
   proposed here is none.
3. **Combined arm.** Should the C+S arm run only after STORE-1's verdict?
