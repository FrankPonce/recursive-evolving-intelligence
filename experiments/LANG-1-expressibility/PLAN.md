# LANG-1: expressibility audit of the concepts REI misses (development diagnostic)

Written 2026-12-18, before the run. Requested by the advisor after ORACLE-1, which showed acquisition is the
bottleneck. The question is *why* a concept is missing.

## Method (`audit.py`, one process per family, run outside the repository with `python -I`)

For each of the 60 author concepts in the 10 development families (G0, J0-J2, K0-K2, M0-M2):
1. **`in_library`.** After REI (the default `Rei`) learns L0 → L2 as in ORACLE-1, does one of her entries equal the
   concept on 50 random inputs?
2. **`alone_10`.** Can a fresh REI with no library learn the concept *as a task by itself* (8 random visible cases;
   correct on 50 random hidden inputs) in her normal 10 s?
3. **`alone_120`.** The same with 120 s, if 10 s failed.

## Classification (fixed before the run)

| class | condition | failure type |
|---|---|---|
| **acquired** | `in_library` | — |
| **reachable, not acquired** | not in the library, but `alone_10` | an *extraction/induction* failure: she can find it, but her abstraction step does not keep it as a concept |
| **reachable with more search** | `alone_120` only | a *search* failure at her budget |
| **not found in 120 s** | neither | classified by hand from the concept's source, with one stated reason each: (a) **outside the language** (no operator or combination expresses it, e.g. a predicate needing a statistic of the whole list), or (b) **beyond practical search** (expressible, but the shortest program is too large) |

The concept sources stay outside the repository; only the classifications enter it.
