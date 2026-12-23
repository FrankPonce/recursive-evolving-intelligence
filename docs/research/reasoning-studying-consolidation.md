# Proposal: separate reasoning, studying and consolidation modes (2026-12-18; research proposal, not implemented)

Origin: the advisor's (Astra's) review of LANG-1. 6 of 60 concepts that REI missed at her 10 s reasoning budget were
found when she was given 120 s. Every experiment so far has made REI *learn* each concept inside the same 10 s she has
to *apply* it. People do not learn mathematics that way.

## The three modes

| mode | budget | what REI does | when |
|---|---|---|---|
| **reasoning** | 10 s per task (unchanged) | solve with what she knows | every encounter |
| **studying** | extended (e.g. 120 s per unresolved experience), from a study budget she allocates | revisit *unresolved* episodes from her lineage: longer search, competing hypotheses, probes that separate them | between encounters (a "sleep") |
| **consolidation** | bounded | reorganize: canonicalize, merge duplicates, parameterize (multi-hole), re-derive contracts and inverses, archive or activate | after studying |

## What it needs (mostly existing pieces)

- **Unresolved experiences.** `Rei.observe` already records every attempt as a hash-chained episode in her lineage.
  Studying selects the failed or contested ones.
- **Study selection** is a learned policy: which episodes are worth more time. A first version prefers episodes whose
  visible cases are cheap and which recur in structure; MBX, kNN and bandits are candidates later.
- **Competing hypotheses.** decompose-v2 already collects alternative bodies and picks a consensus on probe points.
  Studying would keep the alternatives, not just one.
- **Concepts acquired while studying are applied at 10 s.** That is the point: invest once, benefit repeatedly.

## How to evaluate it honestly

- **Compute accounting.** Studying compute is counted and reported separately. "Extended search" is not an algorithmic
  efficiency gain.
- **Compute-matched baselines:**
  1. reasoning-only at 10 s (today's REI);
  2. reasoning-only at a budget equal to (10 s × tasks + study time) / tasks, so the same total compute is spent
     inline;
  3. reasoning (10 s) + studying + consolidation.

  The mode architecture is worth having only if (3) beats (2) on *later* tasks at 10 s. In other words: does studying
  once pay off repeatedly?
- **Measures:**
  - concept acquisition (LANG-1 style, `raw` and `wide`);
  - downstream L2/L3 at 10 s;
  - controls;
  - lifelong transfer (LIFE-style);
  - total compute.

## Relation to the long-term vision

This is the smallest concrete step toward REI directing part of her own development: she decides what to revisit,
for how long, and what to keep (metacognitive and strategic learning in `docs/inventory/LEARNING-MATRIX.md`). It also
matches the episodic → semantic/procedural consolidation path in the learning matrix's architectural principle.

Status: **proposal.** It is to be scheduled after the DEV-4 (decompose-v2) result and the next acquisition mechanisms.
