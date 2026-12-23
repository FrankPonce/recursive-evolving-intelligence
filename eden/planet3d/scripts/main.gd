extends Node3D
## The visible EDEN planet: a small region of a sphere under a starry sky, the places of an exported run, and one
## body that walks as the journal's `moved` events say. Everything is built in code from placeholders.
##
## What is decoration and carries no information about the organism: the sky, the day and night cycle, the terrain,
## regions, stream, paths, cables, trees, rocks and ruins, the look of panels, mechanisms and body, the pace of walking.
## What comes from the run: where places are, which place the body is at, and the order of its arrivals.
##
## User arguments (after `--`): --run=<file>  --camera=free  --sun=<0..1>  --shot=<png> --shot-ticks=<n>

const Sim := preload("res://scripts/sim.gd")
const R := Sim.RADIUS
const DAY_SECONDS := 90.0
const TOON := preload("res://shaders/toon.gdshader")
const Atmosphere := preload("res://addons/zylann.atmosphere/planet_atmosphere.tscn")
const Terrain := preload("res://scripts/terrain.gd")
const Robot := preload("res://scripts/rei_body.gd")
const Sites := preload("res://scripts/sites.gd")
const STONE_T := Color(0.93, 0.88, 0.78, 1)
const LEAF_T := Color(0.36, 0.62, 0.42, 1)
const KENNEY_SCALE := 0.55   ## the kit's models are about twice the size this scene needs

## First-garden palette (pale stone and teal) of docs/EDEN_WORLD.md section 6, designed for EDEN.
const STONE := Color(0.84, 0.81, 0.72)
const STONE_DARK := Color(0.55, 0.53, 0.48)
const TEAL := Color(0.16, 0.55, 0.56)
const TEAL_LIGHT := Color(0.45, 0.82, 0.78)
const GRASS := Color(0.47, 0.66, 0.48)
const GRASS_B := Color(0.62, 0.74, 0.52)
const LEAF := Color(0.18, 0.45, 0.42)
const LEAF_B := Color(0.32, 0.58, 0.46)
const OCHRE := Color(0.80, 0.55, 0.25)

var sim: Node3D
var run: Dictionary = {}
var run_path := "res://data/run.json"
var home := Vector3.RIGHT
var terrain: RefCounted
var recolour_cache := {}

var sun: DirectionalLight3D
var sky_material: ShaderMaterial
var environment: Environment
var sun_phase := 0.12
var sun_fixed := false

var follow_cam: Camera3D
var free_cam: Camera3D
var use_free := false
var looking := false

var hud: Label
var banner: Label
var last_arrival := ""
var last_act := ""
var robot: Node3D
var last_body_pos := Vector3.ZERO

var shot_path := ""
var shot_ticks := 400
var shot_taken := false
var frames := 0
var view_name := ""   ## --view=<node name>: start the free camera looking at a built site


func _ready() -> void:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--run="): run_path = a.trim_prefix("--run=")
		elif a.begins_with("--shot="): shot_path = a.trim_prefix("--shot=")
		elif a.begins_with("--shot-ticks="): shot_ticks = int(a.trim_prefix("--shot-ticks="))
		elif a.begins_with("--sun="):
			sun_phase = float(a.trim_prefix("--sun="))
			sun_fixed = true
		elif a == "--camera=free": use_free = true
		elif a.begins_with("--view="):
			view_name = a.trim_prefix("--view=")
			use_free = true
	if shot_path != "":   # screenshot runs never take keyboard focus, so typing elsewhere cannot reach this window
		get_window().unfocusable = true
	run = Sim.load_run(run_path)
	sim = Sim.new()
	sim.name = "Sim"
	sim.setup(run, false)
	add_child(sim)
	sim.arrived.connect(_on_arrived)
	sim.acted.connect(_on_acted)
	home = sim.dirs.get(String(run.get("start", "")), Vector3.RIGHT)
	_build_sky_and_sun()
	_build_planet()
	_build_places()
	_build_decor()
	_build_cables()
	_build_body()
	_build_cameras()
	_build_hud()
	if view_name != "":
		var n: Node3D = find_child(view_name, true, false)
		if n:
			var t := n.global_transform
			var up := t.basis.y.normalized()
			free_cam.look_at_from_position(t * Vector3(0, 3.2, -7.5), t.origin + up * 1.0, up)


# ---------------------------------------------------------------- helpers

## A cel-shaded material (shaders/toon.gdshader). `_rough` is kept for call sites and ignored: the look is flat.
func _mat(color: Color, emission: float = 0.0, _rough: float = 0.9) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = TOON
	m.set_shader_parameter("albedo", color)
	m.set_shader_parameter("emission", emission)
	return m


func _mesh(parent: Node3D, mesh: Mesh, material: Material, pos: Vector3, rot_deg: Vector3 = Vector3.ZERO) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.mesh = mesh
	mi.material_override = material
	mi.position = pos
	mi.rotation_degrees = rot_deg
	parent.add_child(mi)
	return mi


func _box(size: Vector3) -> BoxMesh:
	var b := BoxMesh.new()
	b.size = size
	return b


func _cyl(top: float, bottom: float, height: float) -> CylinderMesh:
	var c := CylinderMesh.new()
	c.top_radius = top
	c.bottom_radius = bottom
	c.height = height
	c.radial_segments = 20
	return c


func _ball(radius: float, squash: float = 1.0) -> SphereMesh:
	var s := SphereMesh.new()
	s.radius = radius
	s.height = radius * 2.0 * squash
	s.radial_segments = 16
	s.rings = 8
	return s


## A node standing on the surface at unit direction `up`, facing the tangent direction nearest to `forward`.
func _anchor(up: Vector3, forward: Vector3, node_name: String) -> Node3D:
	var n := Node3D.new()
	n.name = node_name
	n.transform = Transform3D(Sim.surface_basis(up, forward), up * R)
	add_child(n)
	return n


## The unit direction at angular distance `a` (radians) from home, on bearing `b`.
func _around_home(a: float, b: float) -> Vector3:
	var tb := Sim.surface_basis(home, Vector3.UP)
	return (home * cos(a) + (tb.x * cos(b) + tb.z * sin(b)) * sin(a)).normalized()


# ---------------------------------------------------------------- world dressing

func _build_sky_and_sun() -> void:
	sky_material = ShaderMaterial.new()
	sky_material.shader = load("res://shaders/third_party/stylized_sky_eden.gdshader")
	sky_material.set_shader_parameter("up_dir", home)
	var sky := Sky.new()
	sky.sky_material = sky_material
	var env := Environment.new()
	env.background_mode = Environment.BG_SKY
	env.sky = sky
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.55, 0.62, 0.80)
	env.ambient_light_energy = 0.45
	env.tonemap_mode = Environment.TONE_MAPPER_LINEAR
	env.glow_enabled = true
	env.glow_intensity = 0.35
	env.fog_enabled = true
	env.fog_light_color = Color(0.78, 0.86, 0.86)
	env.fog_density = 0.006
	env.fog_sky_affect = 0.0
	environment = env
	var we := WorldEnvironment.new()
	we.environment = env
	add_child(we)
	sun = DirectionalLight3D.new()
	sun.name = "Sun"
	sun.light_color = Color(1.0, 0.95, 0.86)
	sun.light_energy = 1.4
	sun.shadow_enabled = true
	sun.directional_shadow_max_distance = 60.0
	add_child(sun)
	_place_sun()


func _sun_dir() -> Vector3:
	# The sun circles the planet's axis; phase 0.25 is noon over the home meridian, 0.75 is midnight.
	var tb := Sim.surface_basis(home, Vector3.UP)
	var a := sun_phase * TAU
	return (home * sin(a) + tb.x * cos(a) + tb.z * 0.3).normalized()


func _place_sun() -> void:
	var d := _sun_dir()
	var up := Vector3.UP if absf(d.dot(Vector3.UP)) < 0.95 else Vector3.RIGHT
	sun.look_at_from_position(d * 200.0, Vector3.ZERO, up)
	var body_up: Vector3 = sim.u
	var height := d.dot(body_up)
	sun.light_energy = 1.05 * smoothstep(-0.08, 0.15, height)
	var day := smoothstep(-0.1, 0.5, height)
	sky_material.set_shader_parameter("day", day)
	environment.ambient_light_energy = lerpf(0.30, 0.55, day)
	environment.fog_light_color = Color(0.12, 0.12, 0.26).lerp(Color(0.78, 0.86, 0.86), day)


func _build_planet() -> void:
	var station_dirs: Array = []
	for p: Dictionary in run.get("places", []):
		if String(p["id"]) != String(run.get("start", "")):
			station_dirs.append(sim.dirs[String(p["id"])])
	terrain = Terrain.new(R, home, station_dirs)
	var ground := _mat(Color.WHITE)
	ground.set_shader_parameter("use_vertex_color", true)
	var mi := MeshInstance3D.new()
	mi.name = "Planet"
	mi.mesh = terrain.build_mesh(6)
	mi.material_override = ground
	add_child(mi)
	var paths := MeshInstance3D.new()
	paths.name = "Paths"
	paths.mesh = terrain.path_mesh()
	paths.material_override = ground
	paths.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(paths)
	# water: one flat-shaded shell just under the garden; it shows wherever the ground dips below it
	var water_mesh := SphereMesh.new()
	water_mesh.radius = R - 0.35
	water_mesh.height = (R - 0.35) * 2.0
	water_mesh.radial_segments = 96
	water_mesh.rings = 48
	var water := _mat(Color(0.42, 0.70, 0.80), 0.15)
	_mesh(self, water_mesh, water, Vector3.ZERO).name = "Water"
	# Atmosphere shell (third party: Zylann/godot_atmosphere_shader, MIT). Decoration.
	var atmo: Node3D = Atmosphere.instantiate()
	atmo.name = "Atmosphere"
	atmo.planet_radius = R
	atmo.atmosphere_height = R * 0.12
	add_child(atmo)
	atmo.sun_path = atmo.get_path_to(sun)
	atmo.set_shader_parameter(&"u_density", 0.2)
	# Light ink outlines over the whole frame (third party: EMBYRDEV/godot-toon-outline, MIT).
	var quad := QuadMesh.new()
	quad.size = Vector2(2, 2)
	quad.flip_faces = true
	var ink := ShaderMaterial.new()
	ink.shader = load("res://shaders/third_party/post_process_outline.gdshader")
	ink.set_shader_parameter("outlineColor", Color(0.12, 0.13, 0.18, 0.35))
	ink.render_priority = Material.RENDER_PRIORITY_MAX   # after the atmosphere, which is also transparent
	ink.set_shader_parameter("max_thickness", 1.2)
	ink.set_shader_parameter("max_distance", 30.0)
	ink.set_shader_parameter("normal_threshold", 1.2)   # facets of the low-poly ground are not outlined
	var outline := MeshInstance3D.new()
	outline.name = "InkOutline"
	outline.mesh = quad
	outline.material_override = ink
	outline.extra_cull_margin = 16384.0
	outline.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(outline)


func _build_places() -> void:
	var stone := _mat(STONE)
	var dark := _mat(STONE_DARK)
	var bronze := _mat(TEAL)
	var glow_panel := _mat(TEAL_LIGHT, 0.6)
	var glow_mech := _mat(OCHRE, 0.5)
	for p: Dictionary in run.get("places", []):
		var id := String(p["id"])
		var up: Vector3 = sim.dirs[id]
		var facing := home - up   # panels and mechanisms face the start place
		var a := _anchor(up, facing, "Place_" + id)
		if id != String(run.get("start", "")):
			a.position += a.transform.basis.z * 0.7   # 0.7 units beyond the place point, away from home
		match String(p["kind"]):
			"panel":
				_mesh(a, _box(Vector3(0.62, 0.12, 0.36)), stone, Vector3(0, 0.06, 0))
				_mesh(a, _box(Vector3(0.46, 0.78, 0.08)), dark, Vector3(0, 0.51, 0.1))
				_mesh(a, _box(Vector3(0.34, 0.5, 0.02)), glow_panel, Vector3(0, 0.55, 0.055))
			"mechanism":
				_mesh(a, _cyl(0.2, 0.27, 0.46), bronze, Vector3(0, 0.23, 0))
				var ring := TorusMesh.new()
				ring.inner_radius = 0.15
				ring.outer_radius = 0.22
				_mesh(a, ring, glow_mech, Vector3(0, 0.66, 0), Vector3(62, 0, 0))
				_mesh(a, _ball(0.07), bronze, Vector3(0, 0.66, 0))
			_:
				_mesh(a, _cyl(0.75, 0.8, 0.06), stone, Vector3(0, 0.03, 0))
				for k in 5:
					var ang := TAU * k / 5.0
					_mesh(a, _ball(0.09, 0.7), stone, Vector3(cos(ang) * 0.95, 0.04, sin(ang) * 0.95))
		var label := Label3D.new()
		label.text = String(p.get("label", id))
		label.billboard = BaseMaterial3D.BILLBOARD_ENABLED
		label.pixel_size = 0.0025
		label.font_size = 48
		label.outline_size = 10
		label.modulate = Color(0.95, 0.95, 0.9)
		label.position = Vector3(0, 1.2, 0)
		a.add_child(label)


## A Kenney Nature Kit model (CC0; planet/assets/kenney_nature) standing on the ground at direction `up`. Its
## colours go to the cel material; leafy (greenish) surfaces are pulled toward `tint` so each region keeps its colour.
func _kenney(model: String, up: Vector3, scale: float, yaw: float, tint: Color = Color(0, 0, 0, 0), sink := 0.0) -> Node3D:
	var scene: PackedScene = load("res://assets/kenney_nature/%s.glb" % model)
	var n: Node3D = scene.instantiate()
	var fwd := Sim.surface_basis(up, Vector3.UP) * Vector3(sin(yaw), 0, cos(yaw))
	var r: float = terrain.radius_at(up) - sink
	n.transform = Transform3D(Sim.surface_basis(up, fwd).scaled(Vector3.ONE * scale * KENNEY_SCALE), up * r)
	add_child(n)
	_recolour(n, tint)
	return n


func _recolour(n: Node, tint: Color) -> void:
	if n is MeshInstance3D:
		var mi := n as MeshInstance3D
		for s in mi.mesh.get_surface_count():
			var m := mi.get_active_material(s)
			var base := Color(0.7, 0.7, 0.7)
			if m is BaseMaterial3D:
				base = (m as BaseMaterial3D).albedo_color
			var key := "%s|%s" % [base.to_html(), tint.to_html()]
			if not recolour_cache.has(key):
				var c := base
				if tint.a > 0.0 and base.g > base.r and base.g >= base.b:
					c = base.lerp(tint, 0.75)
				elif tint.a > 0.0:
					c = base.lerp(tint, 0.25)
				recolour_cache[key] = _mat(c)
			mi.set_surface_override_material(s, recolour_cache[key])
	for c in n.get_children():
		_recolour(c, tint)


## True where nothing should be planted: on a path, in the stream, or close to a station.
func _keep_clear(u: Vector3, margin: float = 0.02) -> bool:
	if terrain.path_dist(u) < Terrain.PATH_HALF + margin or terrain.stream_dist(u) < Terrain.STREAM_HALF + margin:
		return true
	for d: Vector3 in sim.dirs.values():
		if u.angle_to(d) < 0.035:
			return true
	return false


## Landscape, regions and the settings of stations. Fixed seed; never moves. Decoration only.
func _build_decor() -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = 7
	var start := String(run.get("start", ""))
	# each station gets a setting from where it stands: by the stream, in a ruin, among rocks, or in a grove
	var j := 0
	for p: Dictionary in run.get("places", []):
		var id := String(p["id"])
		if id == start:
			continue
		var u: Vector3 = sim.dirs[id]
		var out := (u - home).normalized()
		var side := u.cross(out).normalized()
		var behind := (u + out * 0.03).normalized()
		var setting: String = "stream" if terrain.stream_dist(u) < 0.095 else ["ruin", "rocks", "grove"][j % 3]
		j += 1
		match setting:
			"stream":
				_kenney("rock_largeA", (behind + side * 0.02).normalized(), 1.2, rng.randf() * TAU, Color(0.55, 0.62, 0.66, 1))
				_kenney("grass_large", (u - side * 0.018).normalized(), 1.4, rng.randf() * TAU)
			"ruin":
				_kenney("statue_columnDamaged", (behind + side * 0.022).normalized(), 1.6, rng.randf() * TAU, STONE_T)
				_kenney("statue_column", (behind - side * 0.024).normalized(), 1.6, rng.randf() * TAU, STONE_T)
				_kenney("statue_block", (u + side * 0.03).normalized(), 1.3, rng.randf() * TAU, STONE_T)
			"rocks":
				_kenney("rock_tallA", (behind + side * 0.015).normalized(), 1.8, rng.randf() * TAU, Color(0.62, 0.60, 0.70, 1))
				_kenney("rock_largeC", (behind - side * 0.02).normalized(), 1.3, rng.randf() * TAU, Color(0.62, 0.60, 0.70, 1))
			_:
				_kenney("tree_oak", (behind + side * 0.025).normalized(), 2.2, rng.randf() * TAU, LEAF_T)
				_kenney("tree_default", (behind - side * 0.03).normalized(), 2.0, rng.randf() * TAU, LEAF_T)
	# bridges where the paths to the regions cross the stream
	for g: Dictionary in terrain.regions:
		var b := deg_to_rad(float(g["b"]))
		var at: Vector3 = terrain.around(Terrain.STREAM_A, b)
		if terrain.stream_dist(at) < Terrain.STREAM_HALF:
			var along: Vector3 = terrain.around(Terrain.STREAM_A + 0.02, b) - at
			var n := _kenney("bridge_wood", at, 1.6, 0.0)
			n.transform = Transform3D(Sim.surface_basis(at, along).scaled(Vector3(1.2, 1.2, 2.6)), at * (R - 0.15))
	# the regions, each dressed in its own colour
	var counts := {"grove": 70, "foundry": 14, "atelier": 0, "tidal": 26, "silent_city": 10, "chamber": 0, "expanse": 10, "astrarium": 8}
	for g: Dictionary in terrain.regions:
		var c: Vector3 = g["dir"]
		var rad := deg_to_rad(float(g["r"]))
		var accent: Color = g["accent"]
		accent.a = 1.0
		for k in int(counts[String(g["name"])]):
			var u := _scatter(rng, c, rad * 0.95)
			if _keep_clear(u):
				continue
			var sc := rng.randf_range(0.0, 1.0)
			var yaw := rng.randf() * TAU
			match String(g["name"]):
				"grove":
					_kenney(["tree_default", "tree_oak", "tree_fat", "tree_tall", "tree_detailed", "rock_smallC"][k % 6], u, 2.0 + sc * 1.0, yaw, accent)
				"foundry":
					_kenney(["stone_largeA", "stone_largeB", "rock_largeB", "stone_tallA"][k % 4], u, 1.4 + sc * 1.2, yaw, accent)
				"tidal":
					_kenney(["lily_large", "grass_large", "plant_bushLarge", "lily_small", "stump_old"][k % 5], u, 1.4 + sc * 0.8, yaw, accent)
				"silent_city":
					_kenney(["statue_column", "statue_columnDamaged", "statue_block", "statue_obelisk"][k % 4], u, 1.6 + sc * 0.8, yaw, accent)
				"expanse":
					_kenney(["rock_tallB", "rock_largeD", "stone_tallB"][k % 3], u, 1.6 + sc * 1.2, yaw, accent)
				"astrarium":
					_kenney(["rock_largeD", "tree_pineRoundC"][k % 2], u, 1.6 + sc * 0.8, yaw, accent)
	Sites.new().build(self)
	# wild land between regions, and a few trees in the garden
	for k in 260:
		var u := _scatter(rng, home, deg_to_rad(42.0))
		var d := u.angle_to(home)
		var skip := rng.randf()
		var pick := rng.randf()
		var sc := rng.randf()
		var yaw := rng.randf() * TAU
		if d < Terrain.GARDEN_FLAT and skip < 0.8:
			continue
		if _keep_clear(u, 0.03) or _in_region(u):
			continue
		if pick < 0.45:
			_kenney(["tree_pineRoundA", "tree_cone", "tree_simple", "tree_tall"][k % 4], u, 1.8 + sc, yaw, LEAF_T)
		elif pick < 0.75:
			_kenney(["plant_bush", "plant_bushTriangle", "grass_large"][k % 3], u, 1.4 + sc * 0.6, yaw, LEAF_T)
		else:
			_kenney(["rock_smallA", "rock_largeA", "flower_yellowA"][k % 3], u, 1.2 + sc * 0.8, yaw)


func _scatter(rng: RandomNumberGenerator, centre: Vector3, radius: float) -> Vector3:
	var bs := Sim.surface_basis(centre, Vector3.UP if absf(centre.dot(Vector3.UP)) < 0.9 else Vector3.RIGHT)
	var a := sqrt(rng.randf()) * radius
	var b := rng.randf() * TAU
	return (centre * cos(a) + (bs.x * cos(b) + bs.z * sin(b)) * sin(a)).normalized()


func _in_region(u: Vector3) -> bool:
	for g: Dictionary in terrain.regions:
		if rad_to_deg(u.angle_to(g["dir"])) < float(g["r"]):
			return true
	return false


## A tower on the observatory peak, visible from the garden: the region's landmark. Designed for EDEN.
func _build_observatory() -> void:
	var u: Vector3 = Vector3.ZERO
	for g: Dictionary in terrain.regions:
		if g["name"] == "observatory":
			u = g["dir"]
	var a := Node3D.new()
	a.name = "ObservatoryTower"
	a.transform = Transform3D(Sim.surface_basis(u, home - u), u * (terrain.radius_at(u) - 0.3))
	add_child(a)
	var wall := _mat(Color(0.86, 0.88, 0.95))
	var roof := _mat(Color(0.36, 0.38, 0.66))
	_mesh(a, _cyl(1.1, 1.4, 4.0), wall, Vector3(0, 2.0, 0))
	_mesh(a, _cyl(1.25, 1.25, 0.3), roof, Vector3(0, 4.1, 0))
	_mesh(a, _ball(1.1, 1.0), roof, Vector3(0, 4.3, 0))
	_mesh(a, _box(Vector3(0.3, 0.3, 1.6)), wall, Vector3(0, 4.9, -0.6), Vector3(-35, 0, 0))


## Cables from each station to the next round the ring, sagging a little. Decoration.
func _build_cables() -> void:
	var start := String(run.get("start", ""))
	var ids: Array = []
	for p: Dictionary in run.get("places", []):
		if String(p["id"]) != start:
			ids.append(String(p["id"]))
	var cable := _mat(Color(0.20, 0.22, 0.28))
	var tops: Array = []
	for id: String in ids:
		var p: Vector3 = sim.dirs[id]
		var post := Node3D.new()
		post.transform = Transform3D(Sim.surface_basis(p, home - p), p * R)
		add_child(post)
		_mesh(post, _cyl(0.03, 0.04, 1.0), cable, Vector3(0.45, 0.5, 0.0))
		tops.append(post.transform * Vector3(0.45, 1.0, 0.0))
	for k in tops.size():
		var a: Vector3 = tops[k]
		var b: Vector3 = tops[(k + 1) % tops.size()]
		var prev := a
		for s in range(1, 13):
			var t := s / 12.0
			var u := a.normalized().slerp(b.normalized(), t)
			var pt := u * (lerpf(a.length(), b.length(), t) - 0.35 * sin(PI * t))
			var mi := MeshInstance3D.new()
			mi.mesh = _cyl(0.018, 0.018, prev.distance_to(pt))
			mi.material_override = cable
			var y := (pt - prev).normalized()
			var x := y.cross(u).normalized()
			mi.transform = Transform3D(Basis(x, y, x.cross(y)), (prev + pt) * 0.5)
			add_child(mi)
			prev = pt


func _build_body() -> void:
	# REI's body (rei_body.gd); the physics body of the replay core is unchanged
	robot = Robot.new()
	robot.name = "Robot"
	sim.body.add_child(robot)
	robot.build(TOON)
	last_body_pos = sim.body.global_position
	var label := Label3D.new()
	label.text = "REI"
	label.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	label.pixel_size = 0.0035
	label.font_size = 48
	label.outline_size = 10
	label.position = Vector3(0, 1.3, 0)
	sim.body.add_child(label)


# ---------------------------------------------------------------- cameras and HUD

func _build_cameras() -> void:
	follow_cam = Camera3D.new()
	follow_cam.name = "FollowCamera"
	follow_cam.fov = 60.0
	add_child(follow_cam)
	follow_cam.global_position = _follow_target_position()
	_aim_follow()
	free_cam = Camera3D.new()
	free_cam.name = "FreeCamera"
	free_cam.fov = 60.0
	add_child(free_cam)
	var b := Sim.surface_basis(home, Vector3.UP)
	free_cam.look_at_from_position(home * (R + 16.0) + b.z * 22.0, home * R, home)
	_set_camera()


func _set_camera() -> void:
	free_cam.current = use_free
	follow_cam.current = not use_free


func _follow_target_position() -> Vector3:
	var back: Vector3 = -sim.heading
	return sim.u * (R + 2.6) + back * 4.2


func _aim_follow() -> void:
	follow_cam.look_at(sim.u * (R + 0.6), sim.u)


func _build_hud() -> void:
	var layer := CanvasLayer.new()
	add_child(layer)
	hud = Label.new()
	hud.position = Vector2(16, 12)
	hud.add_theme_font_size_override("font_size", 15)
	hud.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.9))
	layer.add_child(hud)
	banner = Label.new()
	banner.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_WIDE)
	banner.grow_vertical = Control.GROW_DIRECTION_BEGIN
	banner.offset_top = -90.0
	banner.offset_bottom = -22.0
	banner.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	banner.vertical_alignment = VERTICAL_ALIGNMENT_BOTTOM
	banner.add_theme_font_size_override("font_size", 20)
	banner.add_theme_color_override("font_color", Color(1.0, 0.85, 0.4))
	banner.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.9))
	layer.add_child(banner)
	var lines: Array[String] = []
	if run.is_empty():
		lines.append("No run file at %s. Export one with tools/eden_planet_export.py." % run_path)
	else:
		if bool(run.get("synthetic", false)):
			lines.append("SYNTHETIC FIXTURE: hand-written test data, not the record of any organism.")
		if sim.moves.is_empty():
			lines.append("No organism has run: the journal has no moved events. The body stands at '%s'." % sim.at)
	banner.text = "\n".join(lines)


func _on_acted(act: Dictionary, tick: int) -> void:
	last_act = "%s at %s: %s (journal i=%s step=%s, outcome %s, viewer tick %d)" % [
		act["kind"], act["place"], act["thing"], _num(act.get("i")), _num(act.get("step")), str(act.get("outcome")), tick]


func _on_arrived(move_index: int, place_id: String, tick: int) -> void:
	last_arrival = "arrived at %s (move %d, viewer tick %d)" % [place_id, move_index + 1, tick]


func _num(v: Variant) -> String:
	return "-" if v == null else str(int(v))


func _update_hud() -> void:
	var t := "EDEN planet   run: %s   places: %d   journal events: %s\n" % [
		run.get("source", "none"), sim.dirs.size(), _num(run.get("journal_events", 0))]
	t += "Body of REI (provisional name). It is moved by `moved` events only; walking is a taught motor primitive.\n"
	if sim.moves.is_empty():
		t += "at %s, standing still\n" % sim.at
	elif sim.move_index < sim.moves.size():
		var m: Dictionary = sim.moves[sim.move_index]
		t += "move %d/%d   journal i=%s step=%s period=%s provenance=%s   %s -> %s   %s\n" % [
			sim.move_index + 1, sim.moves.size(), _num(m.get("i")), _num(m.get("step")), _num(m.get("period")),
			str(m.get("provenance")), sim.at, m["to"], "walking" if sim.walking else "waiting"]
	else:
		t += "all %d moved events replayed; at %s, standing still\n" % [sim.moves.size(), sim.at]
	if last_arrival != "":
		t += last_arrival + "\n"
	if sim.acting != "" and last_act != "":
		t += last_act + "\n"
	elif not sim.acts.is_empty():
		t += "acts replayed: %d of %d\n" % [sim.act_index, sim.acts.size()]
	t += "camera: %s [C]   %s [Space]   restart [R]   pace x%d [1 2 3]   free camera: right mouse + WASD QE\n" % [
		"free" if use_free else "follow", "paused" if sim.paused else "playing", sim.steps_per_tick]
	t += "Landscape, buildings, props, sky and daylight are decoration: only the body's moves and acts come from the journal."
	hud.text = t


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo:
		match (event as InputEventKey).physical_keycode:
			KEY_C:
				use_free = not use_free
				_set_camera()
			KEY_SPACE: sim.paused = not sim.paused
			KEY_R:
				sim.reset()
				last_arrival = ""
			KEY_1: sim.steps_per_tick = 1
			KEY_2: sim.steps_per_tick = 2
			KEY_3: sim.steps_per_tick = 4
			KEY_4: sim.steps_per_tick = 16
			KEY_ESCAPE: get_tree().quit()
	elif event is InputEventMouseButton and (event as InputEventMouseButton).button_index == MOUSE_BUTTON_RIGHT:
		looking = (event as InputEventMouseButton).pressed
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED if looking else Input.MOUSE_MODE_VISIBLE
	elif event is InputEventMouseMotion and looking and use_free:
		var rel := (event as InputEventMouseMotion).relative
		free_cam.global_rotate(free_cam.global_position.normalized(), -rel.x * 0.003)
		free_cam.rotate_object_local(Vector3.RIGHT, -rel.y * 0.003)


func _process(delta: float) -> void:
	frames += 1
	# the robot is driven by what the replay core did, measured: speed from position, acts from the journal
	var pos: Vector3 = sim.body.global_position
	var body_speed := pos.distance_to(last_body_pos) / maxf(delta, 1e-6)
	last_body_pos = pos
	var progress := 1.0 - float(sim.act_left) / float(Sim.ACT_TICKS) if sim.acting != "" else 0.0
	robot.drive(body_speed, sim.acting, progress)
	if sim.acting != "":
		var out: Vector3 = (sim.u - home)
		var face := Sim.surface_basis(sim.u, out if out.length() > 1e-6 else Vector3.UP)
		robot.global_basis = face
	else:
		robot.basis = Basis.IDENTITY
	if not sun_fixed:
		sun_phase = fposmod(sun_phase + delta / DAY_SECONDS, 1.0)
	_place_sun()
	follow_cam.global_position = follow_cam.global_position.lerp(_follow_target_position(), 1.0 - exp(-2.5 * delta))
	_aim_follow()
	if use_free:
		var v := Vector3.ZERO
		if Input.is_physical_key_pressed(KEY_W): v.z -= 1.0
		if Input.is_physical_key_pressed(KEY_S): v.z += 1.0
		if Input.is_physical_key_pressed(KEY_A): v.x -= 1.0
		if Input.is_physical_key_pressed(KEY_D): v.x += 1.0
		if Input.is_physical_key_pressed(KEY_E): v.y += 1.0
		if Input.is_physical_key_pressed(KEY_Q): v.y -= 1.0
		var speed := 12.0 if Input.is_physical_key_pressed(KEY_SHIFT) else 4.0
		free_cam.translate_object_local(v * speed * delta)
	_update_hud()
	if shot_path != "" and not shot_taken and (sim.tick >= shot_ticks or (sim.moves.is_empty() and frames > 90)):
		shot_taken = true
		await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_png(shot_path)
		get_tree().quit()
