# COMPOSE-1b local smoke (2026-12-20, after the freeze, before the custodian F screen)

**Setup:** mechanics only, development material (secondary). Laptop, 2 workers, Python, 2 s allowance, every 16th task
(37), accounting v7. Nothing here is a gate result: the primary screen is spent F, run by the custodian.

**Implementation** (`rei/compose1.py`, switch `partial`, default off), as frozen in compose-1b-prereg §2 with Astra's
corrections:
- **Per candidate branch A** (interleaved with the complement lookup for the same A, so that the witness fallback cannot
  starve it), for each body in max, min and ·:
  - per-position constraints (forced, free, or reject); multiplication splits on a_i = 0;
  - an inverted index (case, position, value) → entries, intersected rarest posting list first;
  - free-position checks, then kernel verification.
- **No forced position:** A itself is verified (`partial-self`).
- **Recorded:** posting-list cardinalities, entries read, survivors, comparisons, index entries, and the worst case
  (|same|²) per run; tracemalloc and peak RSS per row.

**Unit checks** (`tests/test_const_compose.py`, 10 OK):
- the constraint table, including Astra's counterexample (A = y gives free positions, not a skip of B), the
  zero-product rules and inexact division;
- max(x, reverse(x)) found by the `partial` route, with posting reads ≤ the worst case;
- min(sort(x), x) and tail(x) · delta(x) found by `partial` (synthetic). tail · delta has zeros, which COMPOSE-1's
  complement lookup could not handle.

**Smoke integrity:** OFF ≡ B0 on 37/37; exam fingerprints unchanged; overshoot within bound; determinism replicate P-1b
19/19 identical; memory: P-1b median tracemalloc peak 3.1 MB vs B0's 3.3 MB, peak RSS 61 MB vs 57 MB (recorded only).

**Smoke counts (37 tasks, decide nothing):**
- B0 6, B1 6, P-SW 8, P-1b 8, P-SWP 8, B1+P-1b 8. WF 0 everywhere.
- No partial-route solve in this sample: 44 candidate A had forced positions, and every rarest posting list was empty.
- `gates_1b.py` ran end to end on these outputs, reporting each binding gate and the descriptive records.
