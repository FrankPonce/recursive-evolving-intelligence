# Plan: making REI carry knowledge and logic across domains (2026-12-20)

**Status:** owner-requested plan. It builds on tonight's measured results, and every step ends in a decision.

## Where REI stands

| scope | evidence | result |
|---|---|---|
| Within one domain (same families, later levels) | CURRICULUM-1 | learning raises later solves from 8 to 107 of 477; frozen knowledge 5 → 85; about 15× less work per solve |
| Across families | LIFE-1, CARRY-1, CTX-1b; CONST-1 + B1 | negative or neutral; acquired knowledge can crowd out search (interference) |
| Across domains | none | not measured |

**Why transfer fails today.** REI's knowledge is stored as concrete programs over integer lists. Three things stop it
from moving:
- concrete programs are tied to one data type;
- retrieval matches surface I/O, not structure;
- a growing library interferes with search. Consolidation also silently drops abstractions built on recalled memories
  (STORE-GAP's second gap).

## The plan (five pieces, in order)

1. **One shared sequence representation** (now, in LANG-STR).
   - Strings, and later state traces, are sequences that REI's existing higher-order operators (map, filter, windows,
     scans, folds, slices) handle unchanged. Only truly domain-specific primitives are added.
   - A running-state, window or filter program learned on integers then applies to strings as-is. Without this,
     transfer is impossible by construction.
2. **Abstractions as typed schemas, not concrete programs** (ABSTRACT-1, new).
   - After solving, anti-unify similar solved programs into schemas with typed holes, for example
     `scan2(register, body)`, `window(k, combine)` or `filter(pred) ∘ map(f)`.
   - Lift constants and sub-bodies to parameters (CONST-1 already does this for constants).
   - Make the element type generic.
   - Store schemas separately from concrete entries. In a new domain REI instantiates a schema (fill the holes with
     LANG-2b's synthesizer and CONST-1's constraint solver) instead of searching from scratch.
3. **Retrieval by structure** (ABSTRACT-1).
   - Index schemas by domain-neutral behavior signatures: the length relation, positional dependence, monotonic or
     stateful behavior, and which visible cases share structure. These are the same features LANG-2b's induction
     already reads from the examples.
   - New-domain tasks retrieve schemas by signature, not by surface values.
4. **Keep knowledge from hurting.**
   - STORE-1 (built; now default) keeps what is learned.
   - CONSOLIDATE-MEM lets abstractions built on recalled memories reach the library.
   - A bounded, use-based library (LIB-BOUND) stops the interference seen with CONST-1 + B1, where more knowledge meant
     fewer exam solves.
   - Schemas compete for library slots by measured reuse.
5. **Measure transfer directly** (TRANSFER-1).
   - Learn a curriculum in domain A (integer lists, easy to hard). Then solve analogous tasks in domain B (strings;
     state machines) and compare with:
     - REI with no prior learning;
     - REI that learned an unrelated curriculum (a control for "any learning");
     - REI that learned in B itself (the ceiling).
   - Also run the reverse direction (B → A). The primary metric is solves and work per solve in B at equal compute.
   - A cross-domain curriculum (interleaved domains, easy to hard) comes next, if transfer exists.

## Sequencing and owners

- **Now:** LANG-STR implements strings as shared sequences (directive sent).
- **Next:**
  - ABSTRACT-1 (schemas plus structural retrieval): a new mechanism, built on the new defaults;
  - CONSOLIDATE-MEM and LIB-BOUND: MBX, after the defaults merge.
- **Then:**
  - TRANSFER-1, once strings exist. A dev run first, then a blind confirmation on custodian-authored material.
  - The same schemas feed the EXT-3 benchmark directly: fewer from-scratch searches means more solved problems at the
    same budget.
