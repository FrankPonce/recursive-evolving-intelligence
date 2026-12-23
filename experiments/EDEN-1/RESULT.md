# EDEN-1 (2026-12-21): REI in the original Ex Nihilo world, persistent life, simple UIs, concept transfer

**P0, world recovered.** The continuous world of `explore/eden-w2` (core, senses, landscape, the planet's 122 places)
now lives in `eden/planet/` (PROVENANCE.md, AUDIT.md: what is simulated vs Godot-only decoration, what is scripted).
`eden/planet/adapter.py` keeps truth / REI's observations / the spectator view apart. REI's side, `rei/inhabit.py`,
is environment-independent (egocentric object percepts in, verbs out) and learns from its own observations: its turn
rate (exact, 256 steps per turn), object permanence (beliefs carried by a rigid fit of the scene's motion, falling
back to its self-model when the fit is ill-conditioned; belief error over 300 acts at most 0.56 m), and a push rule
from competing COVER hypotheses, choosing what to push by hypothesis disagreement + unseen look + rarity.
Acceptance (results/demo/transcript.txt, 600 acts, 43 s): an unfamiliar torus placed at the pond is noticed at 29 m,
lost behind a sanctuary column and re-found where REI predicted (90 mm error), three more times behind columns and a
wall (109-285 mm), and pushed; the push rule went from a constant through revisions to "moves iff height <= 500" over
12 experiments (consistent with all; not yet tested on a big low rock, which it would get wrong). No scripted screen
was needed (`demo.py --screen` adds one). Known limit: after ~800 ticks out of view one re-find was off by 34 m
(accumulated drift of the belief).

**P1 / P3.** `rei/lifecycle.py`: persistent headless life (`experiments/EDEN-1/live.py`), CPU budget (duty cycle),
journal in the Observatory schema (`by`: agent / taught / scripted on every line), checkpoints every 50 acts, resume
cuts the journal back to the checkpoint and continues deterministically (tested). `rei/checkpoint.py`: versioned,
hashed, transactional checkpoints (temp dir + atomic rename + atomic CURRENT), fallback to the newest intact one,
single-writer lock with stale-lock recovery, forks under `forks/`, zip export / import.

**UI.** `tools/eden_ui.py`: the owner's page (top-down map, REI's activity, current hypothesis, evidence, next
experiment, prior knowledge, journal, place an object) and REI's panel (her egocentric senses and beliefs about
unseen things). Generated from REI's state; no LLM.

**Concept transfer** (`transfer.py`, frozen RULE-TRANSFER.md). REI lives mechanism A (switch toggles a state that opens
distant gates) once, abstracts its own model into typed relations with codes erased (`worldmodel.extract_schema`:
entering one code changes a state by an operation; a state swaps two cell codes; reaching one code is the goal), and
its hypothesis generator instantiates those templates over a new world's codes (operation as learned first, then as a
hole). Mechanism B: a plate LATCHES a state that raises a distant bridge over a water channel (new roles, codes,
action ids, geometry, update rule). Families 61-72, budget 60:

| | median M (interactions to identify B's mechanism; 61 = never) | M <= fresh | goal | transfer goal | median I (whole model) |
|---|---|---|---|---|---|
| KNOWING | 16.5 (never-censored) | 12 / 12 | 12 | 12 | 27 |
| FRESH | 28 (5 of 12 never) | | 12 | 12 | 26.5 |

Rule PASS (all four criteria; determinism reruns identical). The schema speeds identifying the mechanism; it does not
speed whole-model identification (movement and blocking dominate it; 2 families slower: 62 27 vs 25, 67 24 vs 18).
The relation vocabulary (the world model's own component types) is fixed; which relations hold and their operations
are learned from A.
