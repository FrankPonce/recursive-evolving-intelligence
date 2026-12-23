# eden/planet3d provenance

The Godot 4 project `planet/` of the local Ex Nihilo repository (`<home>\source\repos\ex nihilo`, never
modified), branch `explore/eden-planet` at 7009d5433186a8e89e0f9b9459d162da3b41d4b7, copied via `git archive`.
Left out: `screenshots/` (about 20 MB of images). Third-party assets and code keep their licences (THIRD_PARTY.md:
Zylann atmosphere addon, Kenney nature kit CC0, Grab3D robot CC0, the outline and sky shaders).

Changes in REI's copy (each marked `REI copy` in the code):
- `project.godot`: main scene `core.tscn` (the live viewer of the continuous core) instead of `main.tscn` (the old
  journal replay); Compatibility renderer (`gl_compatibility`), so the web export and software OpenGL (Mesa llvmpipe)
  run it;
- `scripts/core_view.gd`: in a browser the world server is the page's own origin; key `F` finds REI (follow camera
  behind her); the HUD shows REI's current activity from `/api/status`; `--eye=WxH` renders REI's first-person view
  and POSTs frames to `/api/eye` (step 2, see experiments/EDEN-3D);
- `scripts/core_view.gd` (EDEN-3D): a `menhir` shape; a body's `paint` drawn as a band (ring: level, slash: tilted, cover: a
  wider plain band); bodies that left the snapshot are removed (before, they stayed drawn); key `V` looks through REI's
  eyes; `--eye-on-request` renders only when REI asks, the snapshot of exactly the asked tick, and posts raw RGB8 pixels;
- `scripts/core_client.gd` (EDEN-3D): `manual` mode for REI's eye (no periodic polling; `poll_now()`); in that mode a
  snapshot of the same tick is applied (a lesson can change the world within a tick); `snap_count`;
- `scripts/core_view.gd` (item 3a, delivery v2, `--eye-delivery=2`): one long-poll (`/api/eye/next`) brings the request and
  the snapshot to draw; the idle eye does no per-frame work; the offscreen viewport renders once per request; each frame
  is posted by a fresh time-limited request with its stage times; a watchdog drops a frame stuck over 5 s and re-asks a
  lost long-poll. v1 stays for comparison;
- `.gitignore`: also `web/` (the export, built by tools/eden3d_export.py) and the generated `export_presets.cfg`.

The live data comes from `tools/eden_ui.py`, which serves the original world server's API (`/api/landscape`,
`/api/snapshot`, `/api/events`, `/api/status`) from REI's running life (rei/lifecycle.py), so the robot stands where
REI's body is. What is drawn vs what REI perceives: eden/planet/AUDIT.md; `core.tscn` draws every body of the core's
snapshot (so everything REI can perceive), plus scenery added here (sky, flowers, grass, paths, region colours).
The decorations of the old `main.tscn` (sites.gd: Sanctuary rooms and signs, Silent City, Foundry, Tidal Gardens,
Expanse, Echoing Depths) are not in the live view; they exist only in that renderer.
