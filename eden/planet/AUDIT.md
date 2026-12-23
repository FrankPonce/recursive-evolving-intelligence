# EDEN world audit (EDEN-1 P0, 2026-12-21)

Sources: `explore/eden-w2` 4e58a6f (Python core, the only simulation by the owner's decision of 2026-12-06) and
`explore/eden-planet` 7009d54 (Godot 4 viewer).

**In the authoritative simulation** (`core.py`, perceivable through `senses.py`; 1034 bodies at seed 1):
- the landscape (`landscape.py`): faceted hills and basins over a 200 m sphere, a scattered first region (trees,
  rocks, boxes, crates, balls), a ruin ring of columns, ten stations, and W3 sites: cells, switch, lamp, photocell,
  chime, duskstone (a stone that hums in low light), with wires;
- the 122 planet places (`planet_places.json`, converted from Godot's PLACES_CORE.json): Sanctuary columns and walls,
  plinths, the inactive communication panel, the pond (`sanctuary.basin1`, a shallow terrain basin, enterable); the
  Atelier (weights, balance, switch, lamps, mirrors, lens, gear train, boxes, cell, bell); the experiment chamber
  (area, plate, crate, beacon, photocell, lamp, cell, gate); the Grove (rock, tree); the Astrarium (hill, gnomon); the
  tall monolith; a river and a bridge;
- every Godot placement maps to a core body: 18 pillars and 3 towers are core columns; 3 desks, 2 benches and 1 shelf
  are wall segments with the same footprint. The core adds cells, a bell, a gate, the river and the bridge.

**Only in the Godot renderer** (decoration REI cannot perceive; `planet/scripts/sites.gd`, PLACES_ART.json):
the Sanctuary's ring roof, room interiors and signs (library, study, workshop, garden, gallery, observatory,
communication, terrace, pond room), the Silent City's houses, murals and glyph lines, the Grove's seven glyph stones,
the Foundry, Tidal Gardens, the Expanse's obelisks / pyramid / cube, the mouth of the Echoing Depths, paths, station
cables drawn as art, region colours, the stream art, and the art pass (25 trees, 18 high rocks, 5 hills, 1 column).
The glyph script carries no meaning yet. The robot body (RobotExpressive / Grab3D Robot) is presentation: limbs move
only with the body's measured motion.

**Scripted vs agent behaviour.** In the source: the organism loop (`organism.py`: walk, panel, mechanism, refit,
consolidate) is a fixed TAUGHT procedure; `eden_world_serve.py --walker` drives a scripted walker; Godot replays
journals. In REI's EDEN-1 every trace line carries `by`: `agent` (REI chose the activity: scan or which object to
investigate, by hypothesis disagreement + unseen look + rarity - walking cost), `taught` (motor skills executing that
choice: approach, detour, settle, push, watch), `scripted` (owner placements, episode start / resume).

**What REI receives.** Only `ObserverS0` senses: relative positions, look (shape, colour, radius, height, visible
state), anonymous stable tokens, touch, directional hearing, light, ground heights, proprioception. Never the catalog
`phys` (mass, movable), place names, body ids, or the world's code.
