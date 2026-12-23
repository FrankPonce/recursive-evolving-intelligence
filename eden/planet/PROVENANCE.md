# eden/planet provenance

Copied read-only from the local Ex Nihilo repository (`<home>\source\repos\ex nihilo`, never modified), branch
`explore/eden-w2` at commit 4e58a6f3d8e00c4ff931ca1fe081f1fb57cdad25, via `git archive` into a scratch directory:

| file here | source path | changes |
|---|---|---|
| core.py | exnihilo/eden/core.py | none |
| senses.py | exnihilo/eden/senses.py | none |
| places.py | exnihilo/eden/places.py | none |
| planet_places.json | exnihilo/eden/planet_places.json (= explore/eden-planet planet/PLACES_CORE.json) | none |
| landscape.py | exnihilo/eden/landscape.py | the 10 logical-world stations are placed at the logical world's fixed ring positions computed in place, instead of importing exnihilo/eden/world.py + rules.py (which need engine modules REI's pinned engine lacks); only the evaluator-side station labels differ ('s0'..'s9') |

| core.py (EDEN-3D, marked `REI copy`) | | `snapshot()` carries a body's `paint` (drawn by renderers only; the senses never report it); a body whose private physics has `chime` rings (sound of that pitch, energy 3000, event `chimed`) when an agent walks into it |

New here: `serve.py` (the world's HTTP API for every renderer + REI's eye frame protocol), `eye.py` (REI's
sensory renderer: its own Godot process, event-driven frames), `adapter.py` (typed adapter: truth / agent observation / spectator kept apart, owner placements,
persistence). Audit of the world: `AUDIT.md`. The Godot planet (`explore/eden-planet` 7009d54) was read for the audit
only; nothing from it is copied.
