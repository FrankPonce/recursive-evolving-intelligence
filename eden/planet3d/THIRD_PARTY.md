# Third-party code for the EDEN planet

Rules (Frank, relayed 2026-12-06):
- Permissive licences only: MIT, BSD, Apache, CC0 or Zlib.
- No assets from commercial games.
- Art direction: `docs/EDEN_WORLD.md` section 6 on `explore/eden`.
- Every fetch needs Frank's approval first.

## In use (fetched 2026-12-06 with Frank's approval; shallow clones of the commits below)

| repository | licence | commit | what is used | where | changed |
|---|---|---|---|---|---|
| https://github.com/EMBYRDEV/godot-toon-outline | MIT (Hannah Crawford, 2023) | eb5c63fc137b53bf9a3461ab9570880982f8dd98 | `post_process_outline.gdshader`: screen-space ink outlines from depth and normals | `shaders/third_party/post_process_outline.gdshader` | unchanged; parameters set in `main.gd` |
| https://github.com/anunknowperson/Godot4SimpleOutline | MIT (anunknowperson, 2023) | 478849398e3f8ca44a59e663ed94e96a5087efd9 | `outline.shader`: inverted-hull outline for a material's next pass | `shaders/third_party/hull_outline.gdshader` | renamed only; kept for objects the screen-space pass misses, not used yet |
| https://github.com/gdquest-demos/godot-4-stylized-sky | MIT for code; art CC-BY-NC-SA, **not used** | 8b7168395a3b09aa11e36394467cf627b5fd521d | sky gradient, horizon scatter, Voronoi stars (Voronoi by Inigo Quilez, MIT) | `shaders/third_party/stylized_sky_eden.gdshader` | clouds, shooting stars and sun sprite removed (they need the NC textures); planet "up"; day/night mix; EDEN palette |
| https://github.com/Zylann/godot_atmosphere_shader | MIT (Marc Gilleron, 2021) | d2a10da82f71e4788ad14de2a0dee92ed4b0611e | the `zylann.atmosphere` addon: atmosphere shell around the planet | `addons/zylann.atmosphere/` | `demo/` and `tools/` (editor plugin) left out; nothing else changed |

| Kenney, Nature Kit 2.1, https://kenney.nl/assets/nature-kit | CC0 1.0 | `kenney_nature-kit.zip`, 10,537,521 bytes, sha256 `fa7974a0d342bfe63c38664ba9f8ec1a4aab8ea25f099bdc56870e33588c4d9d`, downloaded 2026-12-06 | 53 of its 329 glTF models (45 on 2026-12-06 morning; 8 flowers and grasses added for the art pass): trees, rocks, stones, statues and columns, a wooden bridge, plants | `assets/kenney_nature/` (with `License.txt`) | none to the files; at run time materials are replaced by the cel material and green surfaces are tinted toward each region's colour |

| Grab3D, "Robot" (rigged version), https://grab3d.com/models/sci-fi/robot/ (file https://grab3d.com/dl/robot-rigged/robot-rigged.glb) | CC0 1.0 (stated on the page; no login) | 13,573,544 bytes, sha256 `f9d3629ed90cebbb81eb299b796b8fdf20709628e5cd8bc23fd28c6f53c8c12f`, downloaded 2026-12-06; chosen by Frank from four candidates | REI's body: 252,216 triangles, textured, 24-bone rig, clips walk and run | `assets/rei/robot-rigged.glb` | none to the file. Scaled to the body height and turned to face -Z at run time. Standing is the walk clip held at frame 0. Reach and push are aimed-arm poses written here (`scripts/rei_pose.gd`). Grab3D says its High Detail models start as AI-generated (Meshy) base meshes reworked in Blender. |
| (no longer used) Quaternius Animated Robot, RobotExpressive.glb (three.js repository), CC0 | | | REI's body until 2026-12-06 | removed from the project | |

Candidates looked at and not used: the Grab3D porcelain android (CC0) and Quaternius' Universal Base Characters with the
Universal Animation Library (CC0). They were downloaded to `<home>/AppData/Local/Temp/eden_android_candidates/` and are
not in the repository; their renders are in `screenshots/candidates/`.

Licence texts are next to the files (`shaders/third_party/LICENSE.*`, `addons/zylann.atmosphere/LICENSE.md`). The clones
are outside the repository in `<home>/AppData/Local/Temp/eden_third_party/`, and the Nature Kit zip in
`<home>/AppData/Local/Temp/eden_kenney_nature/`.

Written here (no maintained Godot 4 version found): the light ramp and flat shading of `shaders/toon.gdshader`, and the
low-poly terrain of `scripts/terrain.gd`.

## Candidates considered (searched on GitHub 2026-12-06; the four marked take or used above were fetched)

"Size" is GitHub's repository size, which comes close to the size of a shallow clone at that commit.

| need | repository | licence | commit | Godot | size | activity | verdict |
|---|---|---|---|---|---|---|---|
| ink outline (inverted hull, next pass) | https://github.com/anunknowperson/Godot4SimpleOutline | MIT | 478849398e | 4 | 3 KB | 14 stars, 2023 | **take** |
| ink outline (screen space, depth and normal) | https://github.com/EMBYRDEV/godot-toon-outline | MIT | eb5c63fc13 | 4 | 6 KB | 114 stars, 2023 | **take**, compare with the line above |
| stylized day and night sky | https://github.com/gdquest-demos/godot-4-stylized-sky | MIT for code; art is CC-BY-NC-SA | 8b7168395a | 4.7 | 0.9 MB | 311 stars, updated 2026-12-05 | **take the shader code only**; copy no texture or model |
| full day and night system (sun, moon, stars, clouds, fog) | https://github.com/TokisanGames/Sky3D | MIT | b6c3928858 | 4.3+ | 14.6 MB | 975 stars, updated 2026-12-05 | alternative; realistic look, heavier, and assumes a flat ground |
| atmosphere around a small planet (curved horizon) | https://github.com/Zylann/godot_atmosphere_shader | MIT | d2a10da82f | 4.3 | 0.5 MB | 153 stars, 2026-04 | optional, for views from above |
| cel light ramp | https://github.com/EXPWorlds/Godot-Cel-Shader | MIT | b21ac8ac2c | **3** | 3.1 MB | 247 stars, 2020 | reference only; needs a port to Godot 4 |
| free camera | https://github.com/adamviola/simple-free-look-camera | MIT | 78109db3bc | 4 | 11 KB | 105 stars, 2024 | skip: the planet already has one, and this one assumes a fixed world up |
| radial gravity character | https://github.com/dumbasaroc/godot-planets | MIT | 1c235c68a0 | 4.2 | 12 KB | 1 star, 2024 | reference only, if any |
| radial gravity character | https://github.com/kazeraniman/GalaxyGravity | MIT | c4cbb32ca7 | 4.1 | 164 MB | 3 stars, 2023 | skip: too large for what it gives |
| character controller | https://github.com/expressobits/character-controller | MIT | ec8c43c3c4 | 4 | 1.9 MB | 440 stars, 2026-03 | skip for now: flat gravity, and REI's body is moved by the journal, not by input |

## Excluded

| repository | reason |
|---|---|
| https://github.com/gdquest-demos/godot-4-3d-third-person-controller | its art is CC-BY-NC-SA (non-commercial); its code alone is MIT but built around that art |
| https://github.com/frankschoeman/Godot-ComicShader | no licence |
| https://github.com/paddy-exe/GodotStylizedSkyShader | no licence |
| https://github.com/lyuma/SCSS-Godot | archived; Godot 3 |
| https://github.com/Jummit/Godot-Gravity-Objects | Godot 3 |
| https://github.com/mlm-games/plutonic | GPL-3.0 |

## Gaps (nothing maintained found; write these here)

- **Radial gravity for a walking body.** Godot already has point gravity (`Area3D.gravity_point`, used now). A body
  that walks under it needs about 30 lines: a `CharacterBody3D` whose `up_direction` is set every tick to the
  normal at its position.
- **Cel light ramp for Godot 4.** A `light()` function with a stepped ramp, a few lines. EXPWorlds (above) can serve
  as a reference.
- **Paper grain, region palettes, the glyph script.** They are EDEN's own and must be original anyway.
- **Fog.** Godot's built-in depth fog and volumetric fog are enough.
