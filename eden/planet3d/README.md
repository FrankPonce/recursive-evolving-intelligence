# EDEN planet (track D of `docs/EDEN_BUILD.md`)

A Godot 4 project that replays an EDEN run directory on a small region of a miniature spherical planet. It is a
viewer and a body. The Python world (`exnihilo/eden/world.py`) stays authoritative and deterministic; this project
decides nothing and shows no behaviour that is not in the journal. Exploratory work, first run 2026-12-05 with
Godot 4.7.2-stable (official Windows build, standard non-.NET editor).

![follow camera, synthetic fixture](screenshots/follow_day.png)

## Open it

Godot is not installed system-wide. The copy used here was unzipped to
`<home>/AppData/Local/Temp/eden_godot_472/` (a temp folder, so it may disappear; the file is
`Godot_v4.7.2-stable_win64.exe.zip`, 86.0 MB, sha256 `731980f9…a1e953`, from the godotengine/godot GitHub release).

```
Godot_v4.7.2-stable_win64.exe --path planet              # run the scene
Godot_v4.7.2-stable_win64.exe --path planet -e           # open it in the editor
Godot_v4.7.2-stable_win64.exe --path planet -- --run=res://data/run_empty.json
```
Arguments after `--`: `--run=<file>` (default `res://data/run.json`), `--camera=free`, `--sun=<0..1>` (fixes the time
of day), `--shot=<png> --shot-ticks=<n>` (saves one frame and quits), and `--view=<node>` (starts the free camera
at a built site, e.g. `Atelier`, `ExperimentChamber`, `GroveCircle`, `Room_library`, `Monolith`). Real run:
`--run=res://data/run_rei_100.json`.
Keys: `C` follow or free camera, `Space` pause, `R` restart, `1 2 3 4` pace (x1, x2, x4, x16), right mouse + `WASD QE` for the free
camera, `Esc` quit.

The scene is built in code (`scripts/main.gd`, `scripts/terrain.gd`). Look, following `docs/EDEN_WORLD.md`
sections 6 and 8: one continuous low-poly landscape with flat-shaded faces, soft saturated colour fields and gentle
light, light ink outlines, a stylized sky and an atmosphere shell. Reused open-source code and CC0 models from
Kenney's Nature Kit are listed in `THIRD_PARTY.md`. Run `--headless --import` once after a fresh checkout so the
models and textures are imported.

![overview, day](screenshots/overview_day.png)

**In the journal replay** (`main.tscn`) REI's body (described below) does the following:
- It walks between places on `moved` events.
- It reaches at a panel or pushes at a mechanism while a recorded act is shown. An act is a journal `predicted`
  event, which track B writes after the world answered a `submit` or an `act`.
- The HUD shows each act's journal index, step and outcome.

The physics body of the replay core is unchanged.

![REI reaching at a panel, real run](screenshots/rei_body_reach.png)

**REI's body since 2026-12-06** is the Grab3D "Robot" (rigged, CC0), chosen by Frank from four candidates
(`screenshots/candidates/`). It is scaled to the body's height and driven as before:
- **Walk or run** from the body's measured speed.
- **Standing:** the walk clip held at its first frame, since the model has no idle clip.
- **Reach and push:** arm poses aimed at the body's forward direction, shown only on recorded acts and events.

`scripts/rei_body.gd` holds the body and `scripts/rei_pose.gd` the poses; `body_test.tscn` shows every state side by
side.

![REI's body](screenshots/rei_body_follow.png)

**Built places** of the first region, after Astra's proposal of 2026-12-06 (`scripts/sites.gd`, all static):
- **Sanctuary** at `home`: an open central chamber of columns under a ring roof. Ten small rooms sit between the
  paths to the stations, so no walk passes through a wall: library, study, workshop, garden, gallery (its plinths are
  empty, because REI has kept nothing), observatory tower, communication chamber (inactive), terrace, pond, and a
  second garden. Each room has a sign in EDEN's script.
- **Atelier:** an open workshop under a pergola, with a bench, weights, a balance, a lever, mirrors, a lens, gears,
  wire and blocks.
- **Experiment chamber:** a walled room with a doorway facing home. Inside are a pressure plate, a cube, an emitter
  and receiver, and a reset panel.
- **Grove:** a dense forest with a ring of seven standing stones, each carrying one glyph.
- **Silent City:** ruined houses with glyph inscriptions and murals, and a gate.
- **Astrarium:** an observatory tower on the peak, with a sundial and an armillary.
- **Distant landmarks:** the Foundry (chimney and gears), the Tidal Gardens (gates and platforms), the Expanse
  (three obelisks in a line that points at the Astrarium, a pyramid and a cube), the Monolith, and the mouth of the
  Echoing Depths.
- **EDEN's script** (`scripts/glyphs.gd`): glyphs of two to four strokes on a 3 by 3 grid. They carry no meaning yet.

None of these places responds or moves, because no journal event says it did. Levers, mirrors and plates are props
until the logical world (track A) has them and the journal records their use.

![Silent City, Sanctuary and Atelier](screenshots/sanctuary.png)

The landscape (all decoration, fixed seeds, designed for EDEN, not copied from any game):
- **Garden:** flat, at exactly the planet radius, around `home`. The stations of `places.json` stand here, each in a
  setting taken from where it is (by the stream, in a small ruin, among rocks, or in a grove). Paths run from home to
  every station and round the ring, and cables run from each station's post to the next.
- **Stream:** falls from the foot of the cliffs, bends round the garden and ends in the marsh. Wooden bridges carry
  the paths to the regions across it.
- **Eight regions, each with one dominant colour,** named after Astra's proposal:
  - Grove: deep green forest;
  - Foundry: ochre and rust pit;
  - Atelier: pale terrace;
  - Tidal Gardens: teal, flooded;
  - Silent City: terracotta mound;
  - experiment chamber: grey terrace;
  - Expanse: sand dunes;
  - Astrarium: an indigo peak.
- **Wild land** in between: rolling, with pines, bushes and rocks.

## The continuous world core (current direction, 2026-12-06)

Frank decided that the Python core (`exnihilo/eden/core.py`, contract 4, on `explore/eden-w2` and
`claude/eden-loop-d1460c`) is the only simulation, and that this project is its viewer. The scene `core.tscn` draws
it; Godot physics decides nothing there.

```
python tools/eden_world_serve.py --walker --places --port 8766    # in a checkout of explore/eden-w2 (4e58a6f or later)
Godot_v4.7.2-stable_win64.exe --path planet res://core.tscn       # live: polls /api/landscape, /api/snapshot, /api/events, /api/status
Godot_v4.7.2-stable_win64.exe --path planet res://core.tscn -- --history=res://data/core_history.jsonl --speed=2
```

**What it draws:**
- The terrain, computed from the core's own height formula on a flat-shaded icosphere, with water at the core's level.
- Every body in the snapshot, with its pose, shape, size, colour and state: a lever's pose, a gate open, a lamp or
  beacon glowing.
- Marks on tablets, drawn as glyph shapes for the core's symbol numbers.
- Wires, light beams, the sun and the clock.
- REI's robot on the body `agent`. It walks or runs from its measured speed. It holds a reach pose while a body's
  `held_by` is the agent, and pushes or reaches for 0.8 s on the core's `pushed` and `used` events.
- Pass-through scenery added here: the sky, flowers, grass, and path ribbons from home to the stations.

**Recorded mode:** `tools/eden_core_record.py --core <checkout> --walker` writes a history, one snapshot every 2 ticks
stored as deltas, with every event in between. `data/core_history.jsonl` holds two minutes of seed 100 with the
server's scripted walker, from core commit 7f3eeb3. The scripted walker is demo motion, not an organism, and the
scene says so.

**Events:** live mode fetches every event since the last one it saw from `/api/events?since=T` (server 4e58a6f), so
no push, use or ring is missed between polls. On an older server without that endpoint it falls back to the
snapshot's last-tick events. Recorded histories keep every event.

**Screenshot runs** (`--shot=`) make their window unfocusable, so typing in another window cannot reach it.

**The places, now in the core (track B, `claude/eden-loop-d1460c` 4f6d36a):** `PLACES_CORE.json` (122 places) is
loaded by `World.make(seed, places=exnihilo.eden.places.planet_spec())`. `data/core_history_places.jsonl` records two
minutes of that world with the scripted walker (`tools/eden_core_record.py --places`).
- `core.tscn` draws walls as slabs from `snapshot()['walls']` (not their collider posts) and bridges from
  `['bridges']`.
- The river trough is drawn from `landscape()['lines']`, with the core's formula.
- The new shapes have their own looks: plinth, balance (beam tilts with `tilt`), pan, crank and gear (turn with
  `angle`, 1/64 turn), lens, weight, screen, gnomon and monolith_tall.
- `--view=<place name>` (for example `atelier.balance1`) starts the free camera at a place, using
  `landscape()['places']`.

![places in the core](screenshots/core_places_overview.png)

**Art pass (2026-12-06, after Frank's yes):** before and after shots are in `screenshots/artpass/`.
- **Colour:** soft saturated colour fields. A warm meadow, and around each group of places its own colour: pale stone
  and teal for the Sanctuary, ochre for the Atelier, silver for the chamber, autumn orange for the Grove (its trees too),
  terracotta for the Silent City, indigo for the Astrarium.
- **Light:** brighter, warmer daylight and lighter fog.
- **Scenery:** flower fields and tall grass, at most knee-high, kept clear of every body and wall, plus cables lying
  beside the paths.
- **Robot:** lighter ink outlines, and a lower, closer follow camera so the robot reads as a figure.
- **Solid additions** go to the core and are not drawn until track B adds them: `PLACES_ART.json`
  (`tools/eden_planet_art_places.py`) has a great tree, a tall tower, a cliff arch whose stone span the planet draws as
  scenery, two orchards, four rock outcrops, terraces and two framing hills. Clearance is checked against the recorded
  world.

![after](screenshots/artpass/after_overview.png)

**The hand-built places, before they were in the core:** `PLACEMENTS.json` (from `tools/eden_planet_placements.py`) lists every solid or acting
part of them in the core's frame, for track B to add as components. Each entry has a kind, latitude and longitude,
size and behaviour. The old scene `main.tscn` still shows them as static decoration over the
journal replay of `world.py`.

![core, recorded](screenshots/core_follow.png)

## Export a run

```
python tools/eden_planet_export.py <run_dir> -o planet/data/run.json
```
Use Python 3.10 or later (plain `python` on this machine is 3.7). The script reads `places.json`, `journal.jsonl` and,
if present, `state.json` of a run directory (contract 2). It never reads `world.json`, so no rule reaches the viewer.
It copies `moved` events in journal order, counts the other events, and refuses a move to an unknown place.

**Open point in contract 2:** the contract does not name the field that holds the destination of a `moved` event.
The script accepts `to`, then `at`, then `place`. Whoever writes the journal (track B) should fix one name.

The committed `data/run.json` comes from `fixtures/run_synthetic/`: the places of `make_world(100)` and twelve
`moved` events **written by hand**. It is synthetic and the scene says so on screen. `data/run_empty.json` is the
same world with an empty journal: the body stands at `home` and the scene says no organism has run.

## What the scene does

- Places are put on the sphere from their latitude and longitude. The radius is 60 units (it was 30 until
  2026-12-06), so the ring of places is about 6 units from `home`.
- The body starts at the start place and walks to the destination of each `moved` event, in order, along the great
  circle, at a fixed angle per physics tick, and waits 45 ticks between moves. This is the taught motor primitive
  "walk to a place" and the HUD labels it as taught. The pace is the viewer's; journal step numbers are shown, not
  used for timing.
- With no `moved` events the body never moves.
- `scripts/sim.gd` holds all of this and is shared with the benchmark. `scripts/main.gd` adds only what is seen.

## What is placeholder

Everything visible, although it already uses the intended style. Panels (a slab with a lit face), mechanisms (a
pedestal with a ring), the home disc and the body (a capsule with a visor and a lamp) are primitive meshes. Trees,
rocks, columns and bridges are CC0 models, recoloured toward each region's colour. They carry no information:
a panel's face does not show its rows, a mechanism does not show its state, and the body shows no observation,
prediction or learning, because the viewer reads only `moved`. The sky, the 90-second day and night cycle and the
landscape are decoration and are labelled so in the HUD. Stations do not yet control anything visible (gates,
bridges, lights), because no journal event says what a station did; that waits for track B's events. The terrain has
no collider (the body is kinematic and walks only on the flat garden). There is no sound, no animation, no glyphs. Gravity in the visible scene is nominal: the body is placed on the surface kinematically.

## Gate G3 benchmark (this machine only)

Replays of a real run, added 2026-12-06: track B's development run of REI on world 100
(`results/eden-live-100/rei` on `claude/eden-loop-d1460c`) has 245 moves and 555 acts. Exported to
`data/run_rei_100.json`, it replayed identically 5 of 5 times under each engine (800 logical events, 94,084 ticks).
One headless world took 7.6 s wall time (median) under GodotPhysics3D and 24.6 s under Jolt Physics. Results are in
`results/eden-planet-g3-rei100-2026-12-06/`.

```
python tools/eden_planet_g3.py --godot <path>/Godot_v4.7.2-stable_win64.exe --replays 20
```
One headless process per replay, one at a time (`scripts/bench.gd`, `--headless --fixed-fps 60`). Each replay writes
its logical events with the physics tick of each, the final transforms and their sha256. Results of 2026-12-05 (radius 30)
are in `results/eden-planet-g3-2026-12-05/`. Results of 2026-12-06 (radius 60, after the landscape) are in
`results/eden-planet-g3-2026-12-06/`. Each has `summary.json` and 80 replay files, with commit and binary hash inside.

2026-12-06, radius 60 (current):

| condition | replays identical | logical events | ticks | wall per world, median | peak working set |
|---|---|---|---|---|---|
| (a) body only, Jolt Physics | 20 of 20 | 12 arrivals | 3934 | 0.98 s | 93 MB |
| (b) body pushes 6 crates, Jolt Physics | 20 of 20 | 12 arrivals + 6 crate_moved | 4114 | 1.41 s | 93 MB |
| (a) body only, GodotPhysics3D | 20 of 20 | 12 arrivals | 3934 | 0.59 s | 90 MB |
| (b) body pushes 6 crates, GodotPhysics3D | 20 of 20 | 12 arrivals + 6 crate_moved | 4114 | 0.68 s | 90 MB |

2026-12-05, radius 30:

| condition | replays identical | logical events | ticks | wall per world, median | peak working set |
|---|---|---|---|---|---|
| (a) body only, Jolt Physics | 20 of 20 | 12 arrivals | 2239 | 1.29 s | 92 MB |
| (b) body pushes 6 crates, Jolt Physics | 20 of 20 | 12 arrivals + 6 crate_moved | 2419 | 1.35 s | 93 MB |
| (a) body only, GodotPhysics3D | 20 of 20 | 12 arrivals | 2239 | 0.81 s | 90 MB |
| (b) body pushes 6 crates, GodotPhysics3D | 20 of 20 | 12 arrivals + 6 crate_moved | 2419 | 0.90 s | 90 MB |

"Identical" means the same sequence of events with the same ticks and the same sha256 over the exact bytes of the
final transforms of the body and every crate.

What this does and does not show:
- On this machine, with this binary, replays were identical, including the crates' final transforms. An earlier
  full run the same day gave the same hashes, and three replays of (b) at real-time pacing (without `--fixed-fps`,
  40 s each) gave the same hashes too.
- Part (a) cannot fail in an interesting way: the body is kinematic, and its arrivals are arithmetic on a tick
  counter. Only part (b) involves the physics engine's own results.
- The two physics engines disagree with each other in (b) (different crate ticks and transforms). So a control
  world must pin the engine as well as the binary.
- **G3 also asks for the same result across machines. That is not tested.** Nothing here supports a claim about
  another computer, operating system, CPU or Godot build. G3 is not passed.
- The test is small: one fixture, 6 crates, 40 seconds of simulated time, sphere and box shapes. Stacking, many
  bodies, long runs and joints are untested.
- Cost: wall times moved with machine load. The first full run, with less load, had medians of 0.76 s (Jolt) and
  0.47 to 0.60 s (GodotPhysics3D); the committed run is about 1.7 times slower, and two replays in the first run took
  7.9 s and 11.2 s for a reason not found. Most of the time is process start, not the replay (0.2 to 0.8 s inside
  the engine for about 2,300 ticks). Memory was stable at 90 to 93 MB per process.
- Jolt prints `Jolt Physics job system exceeded the maximum number of jobs` once at start on this 20-core machine.
  Replays were still identical. Not investigated.

## Browser export (not done)

Nothing was exported, hosted or published. A browser build would need:
- Godot's export templates for 4.7.2 (a separate download, to be approved by the owner with name, source and size).
- The Compatibility renderer (WebGL 2). The project is set to Forward+; the sky shader, glow and shadows need
  checking there.
- A choice between the threaded web template, which needs cross-origin isolation headers from the host, and the
  single-threaded one.
- Another way to pick the run: user arguments do not exist in a browser, and `res://data/run.json` is packed at
  export time. The page would have to fetch the exported JSON (for example with `HTTPRequest`).
- A host. Publishing needs the owner's explicit approval. The wasm download is tens of megabytes.
- The G3 numbers do not transfer to a browser: it is a different build of the engine.

## Files

```
planet/project.godot, main.tscn      the project and its one scene
planet/scripts/sim.gd                replay core (shared by scene and benchmark)
planet/scripts/main.gd               sky, sun, places, landscape dressing, body, cameras, HUD
planet/scripts/terrain.gd            low-poly terrain, regions, stream, paths
planet/assets/kenney_nature/         CC0 models (Kenney Nature Kit)
planet/addons/                       third-party addon (atmosphere)
planet/scripts/bench.gd              headless benchmark world
planet/shaders/                      sky and ground shaders
planet/data/                         exported runs the scene loads
planet/fixtures/                     synthetic run directories (marked by a SYNTHETIC file)
tools/eden_planet_export.py          run directory -> planet/data/*.json
tools/eden_planet_g3.py              benchmark driver
```
