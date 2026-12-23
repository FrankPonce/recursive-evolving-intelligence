# GUIDE-1 / NEURO-B status (2026-12-21)

**Built** (`rei/guidance/`):
- `properties.py`: the shared registry, version `guide1-props-v1`, 24 properties, values 0 N/A / 1 all true / 2 all
  false / 3 mixed;
- `search.py`: BUSTLE Algorithm 1 over REI's first-order operators, with an unguided path;
- `generate.py`: training examples from REI's own search traces, format `guide1-example-v1`;
- `train.py`: logistic regression plus a depth-3 tree, numpy;
- `score.py`: BUSTLE bins and the reweighting w' = w + 5 - delta.

**Smoke:** 2,400 records in about 1 s. Held-out AUC: logistic regression 0.986, tree 0.973.

**Offline evaluation** (`eval.py`): **not completed.** The local run (80 tasks × 2 arms × 15,000 candidates, Python)
exceeded a 50-minute timeout after training. Per-value Python inference is too slow at this scale, so NEURO-B needs
batched inference with an explicit charge (Astra's directive). Next: run it on Verda with a smaller budget, or batched.

**P3 (2026-12-21):** competent runtime and fair test: see PLAN-P3.md (profile, batched runtime 6x faster than v1 and
exact, Rust core native/guide_core, guide_infer charging, the REI stage, the frozen rule). The 50-minute timeout above was
mostly an infinite loop in eval.py's synthetic-task generator (budget 3000 never reaches weight 5), fixed.

**P3 result (Verda, 2026-12-21): KEEP OFF.** See RESULT-P3.md. Hidden-valid totals: BASE 266/20, GUIDED 265/19,
UNGUIDED 264/19; dev83 work 24 -> 23 (displacement of one late decompose solve). The runtime goal is met (Verda profile:
v1 33.4 s -> P3 3.0 s unprofiled on the same 33,546 values). Next role: scorer for the shared value pool (claude/scheduler2).
