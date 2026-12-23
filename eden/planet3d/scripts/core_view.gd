extends Node3D
## The EDEN planet drawn from the continuous world core (contract 4 of docs/EDEN_BUILD.md). The Python core is the
## only simulation; this scene draws its landscape and its snapshots and decides nothing. Godot physics is not used.
##
##   godot --path planet res://core.tscn                                   live: world server at 127.0.0.1:8766
##   godot --path planet res://core.tscn -- --history=res://data/core_history.jsonl [--speed=4]   recorded
## Other arguments: --url=http://host:port  --camera=free  --shot=<png> --shot-seconds=<s>
##
## Drawn from the core: terrain (its own formula), water level, every body (pose, shape, size, colour, state, marks),
## wires, beams, the sun and the clock. REI's robot stands on the body 'agent' and is animated from its measured speed,
## from whether it holds something (held_by), and from the core's `pushed` and `used` events.
## Added here, and only as pass-through scenery: the sky, flowers and grass, path ribbons, the look of each shape.

const Client := preload("res://scripts/core_client.gd")
const Robot := preload("res://scripts/rei_body.gd")
const Glyphs := preload("res://scripts/glyphs.gd")
const TOON := preload("res://shaders/toon.gdshader")
const Atmosphere := preload("res://addons/zylann.atmosphere/planet_atmosphere.tscn")

var client: Node
var land: Dictionary
var R := 200.0
var hills: Array = []          ## [[Vector3 centre, k, top_m]]
var lines: Array = []          ## river troughs: [[A_m, B_m, half_m, depth_m]] (A, B at sea level)
var walls_key := ""
var walls_node: Node3D
var bridges_key := ""
var bridges_node: Node3D
var base_m := 0.3

var sun: DirectionalLight3D
var sky_material: ShaderMaterial
var environment: Environment
var nodes: Dictionary = {}     ## body id -> Node3D
var looks: Dictionary = {}     ## body id -> "shape|colour" the node was built for
var mats: Dictionary = {}
var glyphs: RefCounted
var robot: Node3D
var agent_last := Vector3.ZERO
var gesture_kind := ""
var gesture_left := 0.0
var wires_node: MeshInstance3D
var beams_node: MeshInstance3D
var wires_key := ""
var beams_key := ""
var scenery_done := false
var arch_done := false
## Region colour fields (decoration): [centre direction, radius m, colour]. Centres are the mean positions of each
## group of the planet's places in the core (landscape()['places']), so colours follow the places wherever they stand.
var regions: Array = []
const MEADOW := Color(0.60, 0.78, 0.40)
const MEADOW_B := Color(0.74, 0.82, 0.42)
const REGION_COLOURS := {
	"sanctuary": [16.0, Color(0.76, 0.84, 0.66)],     # pale stone and teal
	"atelier": [11.0, Color(0.92, 0.70, 0.36)],       # ochre
	"chamber": [10.0, Color(0.78, 0.78, 0.90)],       # silver
	"grove": [24.0, Color(0.90, 0.54, 0.24)],         # autumn orange
	"silent_city": [18.0, Color(0.88, 0.50, 0.38)],   # terracotta and rust
	"astrarium": [30.0, Color(0.42, 0.44, 0.76)],     # indigo
	"art": [0.0, Color.WHITE],
}

var cam: Camera3D
var use_free := false
var free_yaw := 0.0
var free_pitch := -0.25
var looking := false
var orbit_yaw := 0.0
var orbit_dist := 4.2
var hud: Label
var note: Label
var events_shown: Array = []

var view_place := ""   ## --view=<place name from landscape()['places']>: free camera starts looking at it
## REI copy: --eye=WxH renders REI's first-person view (eye 1.5 m above her feet, along her heading, 120 degrees wide as
## her senses) and POSTs every --eye-every frames as PNG to <url>/api/eye; --eye-frames=N quits after N rendered frames
## and prints an EYE_STATS line (frames per second, frames sent). Presentation of the same snapshot; decides nothing.
var eye := Vector2i.ZERO
var eye_every := 10
var eye_frames := 0
var eye_count := 0
var eye_sent := 0
var eye_t0 := 0.0
var eye_req: HTTPRequest
var eye_on_request := false   ## --eye-on-request: render only when REI asks (/api/eye/request), at the asked tick
var eye_poll: HTTPRequest
var eye_poll_left := 0.0
var eye_pending: Dictionary = {}
var eye_last_id := 0
var eye_busy := false
var eye_threads := false       ## REI copy: --eye-threads=1: transfers run in their own thread, not once per drawn frame
const EYE_POST_TRIES := 4       ## REI copy: times one frame is offered to the server before the eye gives it up
const EYE_POST_MS := 2500       ## ... and how long each try may take, from its own start (drawing time is not in it)
var eye_posting := false       ## a drawn frame is being delivered (bounded by the two numbers above)
var eye_post_failures := 0     ## posts that failed or expired, since this renderer started
var eye_fail_posts := 0        ## --eye-fail-posts=N: test only, the first N posts are cut off at once
var eye_delivery := 1          ## REI copy: --eye-delivery=2: long-poll /api/eye/next (request + snapshot in one reply)
var eye_next: HTTPRequest
var eye_dirty := false         ## v2: a new snapshot waits to be drawn (otherwise the eye does no per-frame work)
var eye_t: Dictionary = {}     ## v2: stage times of the frame in progress (ms, this process's clock)
var eye_busy_since := 0
var eye_last_ask := 0
var eye_vp: SubViewport      ## REI copy: her eye renders offscreen at exactly the asked size (no window size limits)
var through_eyes := false     ## REI copy: key V, the spectator looks through REI's eyes (her 120 degree view)
var shot_path := ""
var shot_seconds := 4.0
var shot_taken := false
var elapsed := 0.0


func _ready() -> void:
	client = Client.new()
	client.name = "CoreClient"
	if OS.has_feature("web"):    # REI copy: in a browser tab, the world server is the page's own origin (tools/eden_ui.py)
		client.base_url = str(JavaScriptBridge.eval("window.location.origin"))
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--history="):
			client.mode = "recorded"
			client.history_path = a.trim_prefix("--history=")
		elif a.begins_with("--url="): client.base_url = a.trim_prefix("--url=")
		elif a.begins_with("--speed="): client.speed = float(a.trim_prefix("--speed="))
		elif a == "--camera=free": use_free = true
		elif a.begins_with("--view="):
			view_place = a.trim_prefix("--view=")
			use_free = true
		elif a.begins_with("--shot="): shot_path = a.trim_prefix("--shot=")
		elif a.begins_with("--shot-seconds="): shot_seconds = float(a.trim_prefix("--shot-seconds="))
		elif a.begins_with("--eye="):
			var wh := a.trim_prefix("--eye=").split("x")
			eye = Vector2i(int(wh[0]), int(wh[1]))
		elif a.begins_with("--eye-every="): eye_every = maxi(1, int(a.trim_prefix("--eye-every=")))
		elif a.begins_with("--eye-frames="): eye_frames = int(a.trim_prefix("--eye-frames="))
		elif a == "--eye-on-request": eye_on_request = true
		elif a.begins_with("--eye-fail-posts="): eye_fail_posts = int(a.trim_prefix("--eye-fail-posts="))
		elif a.begins_with("--eye-threads="): eye_threads = a.trim_prefix("--eye-threads=") == "1"
		elif a.begins_with("--eye-delivery="): eye_delivery = int(a.trim_prefix("--eye-delivery="))
	if shot_path != "":   # screenshot runs never take keyboard focus, so typing elsewhere cannot reach this window
		get_window().unfocusable = true
	client.landscape_ready.connect(_on_landscape)
	add_child(client)
	glyphs = Glyphs.new(32, 1206)   # shapes for the core's symbol numbers (0..31); the script itself is the core's
	_build_sky()
	_build_hud()
	cam = Camera3D.new()
	cam.fov = 62.0
	cam.far = 4000.0
	add_child(cam)
	cam.current = true
	if eye != Vector2i.ZERO:
		get_window().unfocusable = true
		get_window().borderless = true
		get_window().size = Vector2i(64, 64)
		get_window().position = Vector2i(-20000, -20000)   # REI copy: her eye's window stays off every screen
		get_viewport().disable_3d = true                   # the window draws nothing; the offscreen viewport is her eye
		eye_vp = SubViewport.new()
		eye_vp.size = eye
		eye_vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
		eye_vp.msaa_3d = Viewport.MSAA_2X   # as the window renderer of the judged visual run (project msaa_3d = 2); untested
		add_child(eye_vp)
		remove_child(cam)
		eye_vp.add_child(cam)
		cam.current = true
		cam.keep_aspect = Camera3D.KEEP_WIDTH
		cam.fov = 120.0
		cam.near = 0.1
		hud.visible = false
		note.visible = false
		eye_req = HTTPRequest.new()
		add_child(eye_req)
		if eye_on_request and eye_delivery == 2:
			Engine.max_fps = 60
			client.manual = true
			eye_vp.render_target_update_mode = SubViewport.UPDATE_DISABLED   # drawn once per request only
			eye_next = HTTPRequest.new()
			eye_next.timeout = 5.0
			eye_next.accept_gzip = false
			eye_next.use_threads = eye_threads
			eye_next.download_chunk_size = 1048576 if eye_threads else 65536
			add_child(eye_next)
			eye_next.request_completed.connect(_on_eye_next)
			call_deferred("_eye_ask")
		elif eye_on_request:
			Engine.max_fps = 30
			client.manual = true
			eye_poll = HTTPRequest.new()
			add_child(eye_poll)
			eye_poll.request_completed.connect(_on_eye_request)


# ---------------------------------------------------------------- materials and shapes

func _mat(c: Color, emission: float = 0.0) -> ShaderMaterial:
	var key := "%s|%.2f" % [c.to_html(), emission]
	if not mats.has(key):
		var m := ShaderMaterial.new()
		m.shader = TOON
		m.set_shader_parameter("albedo", c)
		m.set_shader_parameter("emission", emission)
		mats[key] = m
	return mats[key]


func _mi(parent: Node3D, mesh: Mesh, mat: Material, pos := Vector3.ZERO, rot := Vector3.ZERO, scl := Vector3.ONE) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.mesh = mesh
	mi.material_override = mat
	mi.position = pos
	mi.rotation_degrees = rot
	mi.scale = scl
	parent.add_child(mi)
	return mi


func _cyl(top: float, bottom: float, h: float, seg := 8) -> CylinderMesh:
	var c := CylinderMesh.new()
	c.top_radius = top
	c.bottom_radius = bottom
	c.height = h
	c.radial_segments = seg
	c.rings = 1
	return c


func _box(s: Vector3) -> BoxMesh:
	var b := BoxMesh.new()
	b.size = s
	return b


func _ball(r: float) -> SphereMesh:
	var s := SphereMesh.new()
	s.radius = r
	s.height = r * 2.0
	s.radial_segments = 10
	s.rings = 5
	return s


func _kenney(model: String, height: float, tint: Color) -> Node3D:
	var n: Node3D = (load("res://assets/kenney_nature/%s.glb" % model) as PackedScene).instantiate()
	var box := _bounds(n)
	var s := height / maxf(box.size.y, 1e-6)
	n.scale = Vector3.ONE * s
	n.position.y = -box.position.y * s
	_recolour(n, tint)
	return n


func _bounds(n: Node) -> AABB:
	var out := AABB()
	var first := true
	var stack := [[n, Transform3D.IDENTITY]]
	while not stack.is_empty():
		var it: Array = stack.pop_back()
		var t: Transform3D = it[1]
		if it[0] is Node3D:
			t = t * (it[0] as Node3D).transform
		if it[0] is MeshInstance3D:
			var b := t * (it[0] as MeshInstance3D).get_aabb()
			out = b if first else out.merge(b)
			first = false
		for c in (it[0] as Node).get_children():
			stack.append([c, t])
	return out


func _recolour(n: Node, tint: Color) -> void:
	if n is MeshInstance3D:
		var mi := n as MeshInstance3D
		for s in mi.mesh.get_surface_count():
			var m := mi.get_active_material(s)
			var base := (m as BaseMaterial3D).albedo_color if m is BaseMaterial3D else Color(0.7, 0.7, 0.7)
			var green := base.g > base.r and base.g >= base.b
			mi.set_surface_override_material(s, _mat(base.lerp(tint, 0.8 if green else 0.7)))
	for c in n.get_children():
		_recolour(c, tint)


## The look of one body, built in its local frame: y up, radius r across, height h. The shape names and sizes are the
## core's; how each shape looks is the planet's.
func _build_body(id: String, b: Dictionary) -> Node3D:
	var n := Node3D.new()
	n.name = id
	var r := float(b["radius"]) / 1000.0
	var h := float(b["height"]) / 1000.0
	var c := Color8(int(b["colour"][0]), int(b["colour"][1]), int(b["colour"][2]))
	var m := _mat(c)
	var dark := _mat(Color(0.20, 0.21, 0.24))
	match String(b["shape"]):
		"cone":
			# trees take their region's season: autumn in the Grove, rust by the Silent City, cool blue on the Astrarium
			var tint := c
			var dir := _v(b["pos"]).normalized()
			for rg: Array in regions:
				if dir.angle_to(rg[0]) * R < float(rg[1]):
					tint = (rg[2] as Color).lerp(Color(0.95, 0.38, 0.18), 0.35)   # the region's season, saturated
			var models := ["tree_pineRoundA", "tree_cone", "tree_pineTallA", "tree_default", "tree_oak", "tree_fat"]
			var pick: String = models[id.hash() % (6 if h < 7.0 else 3)]
			if h >= 9.0:
				pick = "tree_oak"   # a landmark tree
			n.add_child(_kenney(pick, h, tint))
		"boulder":   # a rock fitted to the core's radius and height, so what is drawn is what blocks
			var rock := _kenney(["rock_largeA", "rock_tallA", "rock_largeC"][id.hash() % 3] if h > 2.0 else "rock_largeA", h, c)
			var bb := _bounds(rock)
			var sx := (2.0 * r) / maxf(bb.size.x, 1e-6)   # bounds already include the rock's scale
			var sz := (2.0 * r) / maxf(bb.size.z, 1e-6)
			rock.scale = Vector3(rock.scale.x * sx, rock.scale.y, rock.scale.z * sz)
			n.add_child(rock)
		"slab":
			_mi(n, _cyl(r, r * 1.05, h, 7), m, Vector3(0, h * 0.5, 0))
		"menhir":   # REI copy: a standing stone (the visual lesson's stones)
			_mi(n, _cyl(r * 0.8, r, h, 9), m, Vector3(0, h * 0.5, 0))
		"column" when h > 10.0:   # a landmark tower: tapered, banded, a lit lantern room at the top
			_mi(n, _cyl(r * 0.7, r, h * 0.86, 10), m, Vector3(0, h * 0.43, 0))
			for k in 3:
				_mi(n, _cyl(r * (0.92 - 0.08 * k), r * (0.94 - 0.08 * k), h * 0.02, 10), _mat(c.darkened(0.25)), Vector3(0, h * (0.25 + 0.22 * k), 0))
			_mi(n, _cyl(r * 0.6, r * 0.6, h * 0.08, 10), _mat(Color(1.0, 0.86, 0.6), 1.2), Vector3(0, h * 0.9, 0))
			_mi(n, _cyl(0.0, r * 0.85, h * 0.1, 10), _mat(Color(0.36, 0.38, 0.66)), Vector3(0, h * 0.99, 0))
		"column":
			_mi(n, _cyl(r * 0.85, r, h * 0.92, 8), m, Vector3(0, h * 0.46, 0))
			_mi(n, _box(Vector3(r * 2.3, h * 0.08, r * 2.3)), m, Vector3(0, h * 0.96, 0))
		"cube":
			_mi(n, _box(Vector3(r * 1.6, h, r * 1.6)), m, Vector3(0, h * 0.5, 0))
		"sphere":
			_mi(n, _ball(r), m, Vector3(0, r, 0))
		"lectern":
			_mi(n, _box(Vector3(r * 1.2, h * 0.8, r * 0.8)), m, Vector3(0, h * 0.4, 0))
			_mi(n, _box(Vector3(r * 1.8, r * 0.12, r * 1.3)), _mat(c.lightened(0.3), 0.4), Vector3(0, h * 0.84, 0), Vector3(-25, 0, 0))
		"drum":
			_mi(n, _cyl(r, r, h, 9), m, Vector3(0, h * 0.5, 0))
			_mi(n, _cyl(r * 0.4, r * 0.4, h * 0.1, 6), dark, Vector3(0, h * 1.03, 0))
		"lever":
			_mi(n, _box(Vector3(r * 2.4, h * 0.15, r * 1.6)), dark, Vector3(0, h * 0.075, 0))
			var arm := Node3D.new()
			arm.name = "Arm"
			arm.position = Vector3(0, h * 0.15, 0)
			n.add_child(arm)
			_mi(arm, _box(Vector3(r * 0.35, h * 0.8, r * 0.35)), m, Vector3(0, h * 0.4, 0))
			_mi(arm, _ball(r * 0.45), m, Vector3(0, h * 0.82, 0))
		"lantern":
			_mi(n, _cyl(r * 0.25, r * 0.3, h * 0.8, 6), dark, Vector3(0, h * 0.4, 0))
			var lamp := _mi(n, _cyl(r * 0.6, r * 0.8, h * 0.22, 6), m, Vector3(0, h * 0.9, 0))
			lamp.name = "Glow"
		"beacon":
			_mi(n, _cyl(r * 0.5, r, h * 0.7, 6), dark, Vector3(0, h * 0.35, 0))
			_mi(n, _ball(r * 0.6), m, Vector3(0, h * 0.82, 0)).name = "Glow"
		"gate":
			for x in [-1.0, 1.0]:
				_mi(n, _box(Vector3(r * 0.2, h, r * 0.3)), m, Vector3(x * r, h * 0.5, 0))
			var leaf := Node3D.new()
			leaf.name = "Leaf"
			n.add_child(leaf)
			_mi(leaf, _box(Vector3(r * 1.8, h * 0.9, r * 0.12)), _mat(c.darkened(0.25)), Vector3(0, h * 0.45, 0))
		"eye":
			_mi(n, _cyl(r * 0.2, r * 0.25, h * 0.7, 6), dark, Vector3(0, h * 0.35, 0))
			_mi(n, _ball(r), m, Vector3(0, h * 0.78, 0))
			_mi(n, _ball(r * 0.4), dark, Vector3(0, h * 0.78, -r * 0.75))
		"bell":
			_mi(n, _box(Vector3(r * 2.2, h * 0.08, r * 0.3)), dark, Vector3(0, h, 0))
			_mi(n, _cyl(r * 0.45, r, h * 0.7, 8), m, Vector3(0, h * 0.55, 0))
		"panel":
			_mi(n, _cyl(r * 0.15, r * 0.2, h, 5), dark, Vector3(0, h * 0.5, 0))
			_mi(n, _box(Vector3(r * 2.0, r * 0.08, r * 1.4)), m, Vector3(0, h + 0.05, 0), Vector3(-30, 0, 0))
		"disc":
			_mi(n, _cyl(r, r, h, 12), m, Vector3(0, h * 0.5, 0))
		"reed":
			for k in 3:
				_mi(n, _cyl(r * 0.25, r * 0.3, h * (0.7 + 0.15 * k), 5), m, Vector3((k - 1) * r * 0.7, h * (0.35 + 0.075 * k), 0))
		"monolith":
			_mi(n, _box(Vector3(r * 1.6, h, r * 0.7)), m, Vector3(0, h * 0.5, 0))
		"pane":
			_mi(n, _box(Vector3(r * 0.25, h * 0.35, r * 0.25)), dark, Vector3(0, h * 0.17, 0))
			_mi(n, _box(Vector3(r * 2.0, h * 0.62, r * 0.08)), _mat(c, 0.25), Vector3(0, h * 0.66, 0))
		"tablet":
			_mi(n, _box(Vector3(r * 2.0, h, r * 0.4)), m, Vector3(0, h * 0.5, 0))
		# kinds added to the core for the planet's places (track B, 4f6d36a)
		"plinth":
			_mi(n, _box(Vector3(r * 1.6, h, r * 1.6)), m, Vector3(0, h * 0.5, 0))
			_mi(n, _box(Vector3(r * 1.9, h * 0.08, r * 1.9)), _mat(c.lightened(0.2)), Vector3(0, h, 0))
		"balance":
			_mi(n, _cyl(r * 0.25, r * 0.35, h, 6), dark, Vector3(0, h * 0.5, 0))
			var beam := Node3D.new()
			beam.name = "Beam"
			beam.position = Vector3(0, h, 0)
			n.add_child(beam)
			_mi(beam, _box(Vector3(r * 0.25, r * 0.25, 1.45)), m, Vector3.ZERO)
		"pan":
			_mi(n, _cyl(r, r * 0.8, h * 0.08, 10), m, Vector3(0, h * 0.62, 0))
			_mi(n, _cyl(0.02, 0.02, h * 0.6, 4), dark, Vector3(0, h * 0.3, 0))
		"crank":
			_mi(n, _cyl(r * 0.3, r * 0.4, h * 0.8, 6), dark, Vector3(0, h * 0.4, 0))
			var handle := Node3D.new()
			handle.name = "Spin"
			handle.position = Vector3(0, h * 0.85, 0)
			n.add_child(handle)
			_mi(handle, _box(Vector3(r * 1.6, r * 0.18, r * 0.25)), m, Vector3(r * 0.7, 0, 0))
			_mi(handle, _cyl(r * 0.12, r * 0.12, h * 0.3, 6), m, Vector3(r * 1.4, h * 0.12, 0))
		"gear":
			_mi(n, _cyl(r * 0.12, r * 0.12, h, 6), dark, Vector3(0, h * 0.5, 0))
			var wheel := Node3D.new()
			wheel.name = "Spin"
			wheel.position = Vector3(0, h * 0.8, 0)
			n.add_child(wheel)
			_mi(wheel, _cyl(r, r, h * 0.15, 16), m)
			for t in 12:
				var ang := TAU * t / 12.0
				_mi(wheel, _box(Vector3(r * 0.25, h * 0.15, r * 0.2)), m, Vector3(cos(ang), 0, sin(ang)) * r * 1.08, Vector3(0, -rad_to_deg(ang), 0))
			_mi(wheel, _box(Vector3(r * 0.2, h * 0.17, r * 0.5)), _mat(Color(0.95, 0.85, 0.55), 0.6), Vector3(0, 0, -r * 0.7))   # the notch
		"lens":
			_mi(n, _cyl(r * 0.12, r * 0.15, h * 0.6, 6), dark, Vector3(0, h * 0.3, 0))
			var ring := TorusMesh.new()
			ring.inner_radius = r * 0.8
			ring.outer_radius = r
			_mi(n, ring, dark, Vector3(0, h * 0.75, 0), Vector3(90, 0, 0))
			_mi(n, _cyl(r * 0.82, r * 0.82, r * 0.08, 16), _mat(Color(0.72, 0.90, 0.96), 0.35), Vector3(0, h * 0.75, 0), Vector3(90, 0, 0))
		"weight":
			_mi(n, _cyl(r, r, h * 0.85, 10), m, Vector3(0, h * 0.425, 0))
			_mi(n, _cyl(r * 0.3, r * 0.3, h * 0.2, 6), dark, Vector3(0, h * 0.9, 0))
		"screen":
			_mi(n, _box(Vector3(r * 2.2, h, r * 0.25)), _mat(Color(0.86, 0.84, 0.78)), Vector3(0, h * 0.5, 0))
			_mi(n, _box(Vector3(r * 1.8, h * 0.7, r * 0.05)), dark, Vector3(0, h * 0.55, -r * 0.14))
		"gnomon":
			_mi(n, _cyl(r, r * 1.05, h * 0.2, 16), m, Vector3(0, h * 0.1, 0))
			_mi(n, _box(Vector3(0.05, h * 0.8, r * 0.8)), dark, Vector3(0, h * 0.5, 0), Vector3(35, 0, 0))
		"monolith_tall":
			_mi(n, _box(Vector3(r * 2.0, h, r * 0.6)), _mat(Color(0.14, 0.14, 0.18)), Vector3(0, h * 0.5, 0))
		_:
			_mi(n, _cyl(r, r, h, 8), m, Vector3(0, h * 0.5, 0))
	if b.has("marks"):
		var ink := _mat(Color(0.24, 0.22, 0.20))
		var holder := Node3D.new()
		holder.position = Vector3(0, 0, -r * 0.21)
		holder.rotation.y = PI   # glyphs face the tablet's front (-Z)
		n.add_child(holder)
		var marks: Array = b["marks"]
		var size := minf(r * 1.6 / maxf(marks.size(), 1) / 1.35, h * 0.35)
		glyphs.add_row(holder, marks, Vector3(0, h * 0.6, 0), size, ink)
	# REI copy: a painted mark from the snapshot's 'paint' (images only; REI's structured senses never report it)
	var paint := str(b.get("paint", ""))
	if paint != "":
		var mark := paint.split("/")          # "ring", "slash", "cover", or with its size: "slash/<share of height>/<degrees>"
		var ink := _mat(Color(0.55, 0.08, 0.08)) if paint != "cover" else _mat(Color(0.82, 0.78, 0.66))
		var band_h := h * (0.10 if paint != "cover" else 0.42)
		var tilt := Vector3(0, 0, 38) if paint == "slash" else Vector3.ZERO
		if mark.size() == 5:                  # on one face only: "<mark>/<share of height>/<degrees>/<front|back>/<degrees to either side>"
			var patch := _mi(n, _patch(r, h, float(mark[1]), float(mark[2]), mark[3] == "back", float(mark[4])), ink)
			patch.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF   # paint has no thickness
			return n
		if mark.size() == 3:
			band_h = h * float(mark[1])
			tilt = Vector3(0, 0, float(mark[2]))
		_mi(n, _cyl(r * 1.04, r * 1.04, band_h, 16), ink, Vector3(0, h * 0.55, 0), tilt)
	return n


## REI copy: a band painted on one face of a menhir (radius r at the foot, 0.8 r at the top, height h), following its surface.
## The front is the side against the stone's heading (+Z here). Seen from its own side, a tilted band rises to the right.
func _patch(r: float, h: float, share: float, degrees: float, back: bool, half: float) -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var side := -1.0 if back else 1.0
	var slope := tan(deg_to_rad(degrees)) * r * 0.89
	var steps := 24
	for i in range(steps):
		var corners: Array[Vector3] = []
		var normals: Array[Vector3] = []
		for c in range(4):                 # lower left, lower right, upper right, upper left
			var a := deg_to_rad(lerpf(-half, half, float(i + (1 if c == 1 or c == 2 else 0)) / steps))
			var y := h * 0.55 + slope * sin(a) + h * share * (0.5 if c >= 2 else -0.5)
			var out := Vector3(side * sin(a), 0.0, side * cos(a))
			corners.append(out * (r * (1.0 - 0.2 * y / h) * 1.03) + Vector3(0.0, y, 0.0))
			normals.append(out)
		for k: int in [0, 1, 2, 0, 2, 3, 0, 2, 1, 0, 3, 2]:   # both windings: visible whichever way faces are culled
			st.set_normal(normals[k])
			st.add_vertex(corners[k])
	return st.commit()


## Visible state from the snapshot: a lever's pose, a gate open, a glow.
func _apply_state(n: Node3D, b: Dictionary) -> void:
	var st: Dictionary = b.get("state", {})
	var arm := n.get_node_or_null("Arm") as Node3D
	if arm:
		arm.rotation_degrees.x = -35.0 if st.get("on", false) else 35.0
	var leaf := n.get_node_or_null("Leaf") as Node3D
	if leaf:
		leaf.position.y = -float(b["height"]) / 1000.0 * 0.85 if st.get("open", false) else 0.0
	var beam := n.get_node_or_null("Beam") as Node3D
	if beam:
		beam.rotation_degrees.x = 10.0 * float(st.get("tilt", 0))
	var spin := n.get_node_or_null("Spin") as Node3D
	if spin:
		spin.rotation.y = TAU * float(st.get("angle", 0)) / 64.0
	var g := n.get_node_or_null("Glow") as MeshInstance3D
	if g:
		var c := Color8(int(b["colour"][0]), int(b["colour"][1]), int(b["colour"][2]))
		g.material_override = _mat(c, 2.2 if st.get("glow", false) else 0.0)


# ---------------------------------------------------------------- terrain from the core's formula

func _on_landscape(l: Dictionary) -> void:
	land = l
	R = float(l["radius"]) / 1000.0
	var unit := float(l["unit"])
	base_m = float(l["base"]) / 1000.0
	for hrow: Array in l["hills"]:
		var c := Vector3(float(hrow[0][0]), float(hrow[0][1]), float(hrow[0][2])) / unit
		hills.append([c, float(hrow[1]) / unit, float(hrow[2]) / 1000.0])
	for ln: Array in l.get("lines", []):
		var a := Vector3(float(ln[0][0]), float(ln[0][1]), float(ln[0][2])) / unit * R
		var b := Vector3(float(ln[1][0]), float(ln[1][1]), float(ln[1][2])) / unit * R
		lines.append([a, b, float(ln[2]) / 1000.0, float(ln[3]) / 1000.0])


## h(d) = base + sum over hills of top * (d.c - k) / (1 - k) where d.c > k (the core's own formula, in metres).
func height_at(d: Vector3) -> float:
	var h := base_m
	for hl: Array in hills:
		var x := d.dot(hl[0])
		if x > hl[1]:
			h += float(hl[2]) * (x - float(hl[1])) / (1.0 - float(hl[1]))
	if not lines.is_empty():   # troughs: depth * min(1, 2 (half - dist) / half), dist to the chord at sea level
		var p := d * R
		for ln: Array in lines:
			var a: Vector3 = ln[0]
			var ab: Vector3 = ln[1] - a
			var t := clampf((p - a).dot(ab) / maxf(ab.length_squared(), 1e-9), 0.0, 1.0)
			var dist := p.distance_to(a + ab * t)
			var half: float = ln[2]
			if dist < half:
				h += float(ln[3]) * minf(1.0, 2.0 * (half - dist) / half)
	return h


## Mean direction of each group of named places, for the colour fields.
func _find_regions() -> void:
	var sums := {}
	for name: String in land.get("places", {}):
		var group := name.split(".")[0]
		if not REGION_COLOURS.has(group) or float(REGION_COLOURS[group][0]) <= 0.0:
			continue
		var ids: Variant = land["places"][name]
		for id in (ids if ids is Array else [ids]):
			if client.cur.has(str(id)):
				var p := _v(client.cur[str(id)]["pos"]).normalized()
				if not sums.has(group):
					sums[group] = [Vector3.ZERO, 0]
				sums[group][0] += p
				sums[group][1] += 1
	for g: String in sums:
		regions.append([(sums[g][0] / float(sums[g][1])).normalized(), float(REGION_COLOURS[g][0]), REGION_COLOURS[g][1]])


## Soft saturated fields: meadow everywhere, each region's own colour around its places, sand at the water, pale
## stone on high ground. Decoration only; the heights are the core's.
func _ground_colour(h: float, d: Vector3) -> Color:
	var j := (fposmod(sin(d.x * 91.0 + d.y * 37.0 + d.z * 13.0) * 43758.5453, 1.0) - 0.5) * 0.04
	var patch := fposmod(sin(d.x * 7.1 + d.y * 5.3 + d.z * 3.7) * 43758.5453, 1.0)
	var c := MEADOW.lerp(MEADOW_B, smoothstep(0.45, 0.55, sin(d.x * 140.0) * sin(d.z * 120.0 + d.y * 90.0) * 0.5 + 0.5))
	for rg: Array in regions:
		var dist: float = d.angle_to(rg[0]) * R
		var w := 1.0 - smoothstep(float(rg[1]) * 0.7, float(rg[1]), dist)
		if w > 0.0:
			c = c.lerp(rg[2], w * 0.85)
	if h > 6.0:
		c = c.lerp(Color(0.86, 0.85, 0.92), smoothstep(6.0, 9.0, h))
	if h < 0.15:
		c = Color(0.93, 0.86, 0.64) if h > -0.05 else Color(0.80, 0.76, 0.58)
	return Color(c.r + j + (patch - 0.5) * 0.02, c.g + j, c.b + j)


func _build_ground() -> void:
	var t := (1.0 + sqrt(5.0)) / 2.0
	var verts: Array[Vector3] = []
	for v in [Vector3(-1, t, 0), Vector3(1, t, 0), Vector3(-1, -t, 0), Vector3(1, -t, 0), Vector3(0, -1, t), Vector3(0, 1, t),
			Vector3(0, -1, -t), Vector3(0, 1, -t), Vector3(t, 0, -1), Vector3(t, 0, 1), Vector3(-t, 0, -1), Vector3(-t, 0, 1)]:
		verts.append((v as Vector3).normalized())
	var faces := PackedInt32Array([0, 11, 5, 0, 5, 1, 0, 1, 7, 0, 7, 10, 0, 10, 11, 1, 5, 9, 5, 11, 4, 11, 10, 2, 10, 7, 6, 7, 1, 8,
		3, 9, 4, 3, 4, 2, 3, 2, 6, 3, 6, 8, 3, 8, 9, 4, 9, 5, 2, 4, 11, 6, 2, 10, 8, 6, 7, 9, 8, 1])
	for _l in 6:
		var cache := {}
		var nf := PackedInt32Array()
		for i in range(0, faces.size(), 3):
			var a := faces[i]
			var b := faces[i + 1]
			var c := faces[i + 2]
			var ab := _mid(verts, cache, a, b)
			var bc := _mid(verts, cache, b, c)
			var ca := _mid(verts, cache, c, a)
			nf.append_array([a, ab, ca, b, bc, ab, c, ca, bc, ab, bc, ca])
		faces = nf
	var pos := PackedVector3Array()
	pos.resize(verts.size())
	for i in verts.size():
		pos[i] = verts[i] * (R + height_at(verts[i]))
	var ov := PackedVector3Array()
	var on := PackedVector3Array()
	var oc := PackedColorArray()
	ov.resize(faces.size())
	on.resize(faces.size())
	oc.resize(faces.size())
	for i in range(0, faces.size(), 3):
		var p0 := pos[faces[i]]
		var p1 := pos[faces[i + 1]]
		var p2 := pos[faces[i + 2]]
		var n := (p1 - p0).cross(p2 - p0).normalized()
		if n.dot(p0) < 0.0:
			n = -n
		var m := (verts[faces[i]] + verts[faces[i + 1]] + verts[faces[i + 2]]).normalized()
		var c := _ground_colour(height_at(m), m)
		ov[i] = p0
		ov[i + 1] = p2
		ov[i + 2] = p1
		for k in 3:
			on[i + k] = n
			oc[i + k] = c
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = ov
	arrays[Mesh.ARRAY_NORMAL] = on
	arrays[Mesh.ARRAY_COLOR] = oc
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	var ground := _mat(Color.WHITE).duplicate()
	ground.set_shader_parameter("use_vertex_color", true)
	var mi := MeshInstance3D.new()
	mi.name = "Ground"
	mi.mesh = mesh
	mi.material_override = ground
	add_child(mi)
	var water := SphereMesh.new()   # water stands at radius R (the core's water level 0)
	water.radius = R
	water.height = R * 2.0
	water.radial_segments = 128
	water.rings = 64
	_mi(self, water, _mat(Color(0.42, 0.70, 0.84), 0.15)).name = "Water"
	var atmo: Node3D = Atmosphere.instantiate()
	atmo.planet_radius = R
	atmo.atmosphere_height = R * 0.1
	add_child(atmo)
	atmo.sun_path = atmo.get_path_to(sun)
	atmo.set_shader_parameter(&"u_density", 0.15)
	if RenderingServer.get_current_rendering_method() != "forward_plus":
		return   # REI copy: the ink outline needs Forward+'s normal-roughness buffer; Compatibility draws without it
	var quad := QuadMesh.new()
	quad.size = Vector2(2, 2)
	quad.flip_faces = true
	var ink := ShaderMaterial.new()
	ink.shader = load("res://shaders/third_party/post_process_outline.gdshader")
	ink.set_shader_parameter("outlineColor", Color(0.14, 0.15, 0.20, 0.22))
	ink.render_priority = Material.RENDER_PRIORITY_MAX
	ink.set_shader_parameter("max_thickness", 1.2)
	ink.set_shader_parameter("max_distance", 60.0)
	ink.set_shader_parameter("normal_threshold", 1.45)
	var outline := _mi(self, quad, ink)
	outline.extra_cull_margin = 16384.0
	outline.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF


static func _mid(verts: Array[Vector3], cache: Dictionary, a: int, b: int) -> int:
	var key := (mini(a, b) << 20) | maxi(a, b)
	if cache.has(key):
		return cache[key]
	verts.append((verts[a] + verts[b]).normalized())
	cache[key] = verts.size() - 1
	return verts.size() - 1


# ---------------------------------------------------------------- pass-through scenery (planet only)

## Flowers and grass near home and path ribbons from home to each station. Nothing here is solid: the core has no
## collider for them and does not need one.
func _build_scenery() -> void:
	scenery_done = true
	var home := Vector3.RIGHT
	var solid: Array = []
	var stations: Array = []
	for b: Dictionary in client.cur.values():
		var p := _v(b["pos"]) / 1000.0
		solid.append([p, float(b["radius"]) / 1000.0])
		if String(b["shape"]) == "lectern":
			stations.append(p.normalized())
	# paths
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for s: Vector3 in stations:
		var n := int(home.angle_to(s) * R / 1.0) + 1
		for k in n:
			var u0 := home.slerp(s, float(k) / n)
			var u1 := home.slerp(s, float(k + 1) / n)
			var side := (u1 - u0).cross(u0).normalized() * 0.45
			var a0 := u0 * (R + maxf(height_at(u0), 0.0) + 0.05)
			var a1 := u1 * (R + maxf(height_at(u1), 0.0) + 0.05)
			st.set_normal(u0)
			for v in [a0 - side, a1 - side, a1 + side, a0 - side, a1 + side, a0 + side]:
				st.add_vertex(v)
	_mi(self, st.commit(), _mat(Color(0.88, 0.83, 0.68))).name = "Paths"
	# cables lying beside the paths, from the Sanctuary to every station (decoration; the core's own wires are drawn
	# from the snapshot)
	var cab := SurfaceTool.new()
	cab.begin(Mesh.PRIMITIVE_TRIANGLES)
	for s: Vector3 in stations:
		var n2 := int(home.angle_to(s) * R / 0.8) + 1
		for k in n2:
			var u0 := home.slerp(s, float(k) / n2)
			var u1 := home.slerp(s, float(k + 1) / n2)
			if u0.angle_to(home) * R < 4.5:
				continue
			var side := (u1 - u0).cross(u0).normalized()
			var a0 := u0 * (R + maxf(height_at(u0), 0.0) + 0.06) + side * 0.7
			var a1 := u1 * (R + maxf(height_at(u1), 0.0) + 0.06) + side * 0.7
			var w := side * 0.05
			cab.set_normal(u0)
			for v in [a0 - w, a1 - w, a1 + w, a0 - w, a1 + w, a0 + w]:
				cab.add_vertex(v)
	_mi(self, cab.commit(), _mat(Color(0.18, 0.19, 0.22))).name = "GroundCables"
	# walls count as solid for planting
	for w2: Dictionary in client.cur_meta.get("walls", []):
		var pts: Array = w2["points"]
		for q in range(pts.size() - 1):
			var a := _v(pts[q]) / 1000.0
			var b := _v(pts[q + 1]) / 1000.0
			for t in 6:
				solid.append([a.lerp(b, t / 5.0), 0.6])
	# flower fields and grass: patches in the meadow, knee-high at most, kept clear of every body and wall
	var rng := RandomNumberGenerator.new()
	rng.seed = 1206
	var bs := Sim_basis(home)
	var flowers := ["flower_yellowA", "flower_yellowB", "flower_redA", "flower_redB", "flower_purpleA", "flower_purpleB"]
	for patch in 44:
		var a0 := sqrt(rng.randf()) * 0.34
		var bear0 := rng.randf() * TAU
		var centre := (home * cos(a0) + (bs.x * cos(bear0) + bs.z * sin(bear0)) * sin(a0)).normalized()
		var kind := rng.randi_range(0, 2)   # 0 one colour of flowers, 1 mixed flowers, 2 tall grass
		var colour: String = flowers[rng.randi_range(0, flowers.size() - 1)]
		var cb := Sim_basis(centre)
		for k in 26:
			var r := sqrt(rng.randf()) * 4.0 / R
			var b := rng.randf() * TAU
			var u := (centre * cos(r) + (cb.x * cos(b) + cb.z * sin(b)) * sin(r)).normalized()
			var p := u * (R + height_at(u))
			var clear := height_at(u) > 0.15
			for so: Array in solid:
				if p.distance_to(so[0]) < float(so[1]) + 1.2:
					clear = false
					break
			if not clear:
				continue
			var model: String
			match kind:
				0: model = colour if k % 4 else "grass"
				1: model = flowers[k % flowers.size()] if k % 3 else "grass_leafsLarge"
				_: model = ["grass_large", "grass", "plant_flatShort", "grass_leafsLarge"][k % 4]
			var f := _kenney(model, rng.randf_range(0.25, 0.55), Color(0.50, 0.74, 0.36))
			var holder := Node3D.new()
			holder.transform = Transform3D(Sim_basis(u, rng.randf() * TAU), p)
			holder.add_child(f)
			add_child(holder)


func Sim_basis(up: Vector3, yaw := 0.0) -> Basis:
	var ref := Vector3.UP if absf(up.dot(Vector3.UP)) < 0.95 else Vector3.RIGHT
	var x := ref.cross(up).normalized()
	var z := x.cross(up).normalized()
	var b := Basis(x, up, z)
	return b * Basis(Vector3.UP, yaw)


# ---------------------------------------------------------------- per frame

func _v(a: Array) -> Vector3:
	return Vector3(float(a[0]), float(a[1]), float(a[2]))


## Basis standing on `up` with -Z along `heading` (the core's heading vector).
func _frame(up: Vector3, heading: Vector3) -> Basis:
	var f := (heading - up * heading.dot(up))
	if f.length() < 1e-6:
		return Sim_basis(up)
	f = f.normalized()
	return Basis(f.cross(up).normalized(), up, -f)


func _process(delta: float) -> void:
	elapsed += delta
	if client.cur.is_empty() or land.is_empty():
		_update_hud()
		return
	if not scenery_done:
		_find_regions()
		_build_ground()
		_build_scenery()
	if eye_delivery == 2 and eye_on_request and not eye_dirty:
		_eye_watchdog()        # REI copy: idle eye: no per-frame work until a request brings a snapshot
		return
	var k: float = 1.0 if eye != Vector2i.ZERO else client.blend()   # REI copy: her eye draws the snapshot itself
	var agent_pos := Vector3.ZERO
	var agent_basis := Basis.IDENTITY
	var holding := false
	for id: String in client.cur:
		var b: Dictionary = client.cur[id]
		if String(b["shape"]) in ["wall", "desk", "shelf", "bench", "deck"]:
			continue   # drawn from the snapshot's walls (by their shape) and bridges
		var a: Dictionary = client.prev.get(id, b)
		var p := (_v(a["pos"]).lerp(_v(b["pos"]), k)) / 1000.0
		var up := p.normalized()
		var hd := _v(a["heading"]).lerp(_v(b["heading"]), k)
		var basis := _frame(up, hd)
		if b.get("held_by") == "agent":
			holding = true
		if id == "agent":
			agent_pos = p
			agent_basis = basis
			continue
		var look := "%s|%s|%s|%s|%s" % [b["shape"], str(b["colour"]), str(b["radius"]), str(b["height"]), str(b.get("paint", ""))]
		if not nodes.has(id) or looks[id] != look:
			if nodes.has(id):
				nodes[id].queue_free()
			nodes[id] = _build_body(id, b)
			looks[id] = look
			add_child(nodes[id])
		var n: Node3D = nodes[id]
		n.transform = Transform3D(basis, p)
		_apply_state(n, b)
	# REI copy: a body that left the snapshot (removed or replaced) is no longer drawn
	for gone: String in nodes.keys().filter(func(i: String) -> bool: return not client.cur.has(i)):
		nodes[gone].queue_free()
		nodes.erase(gone)
		looks.erase(gone)
	# REI's robot on the agent body
	if robot == null:
		robot = Robot.new()
		robot.name = "REI"
		add_child(robot)
		robot.build(TOON, 1.6)
		agent_last = agent_pos
	var speed := agent_pos.distance_to(agent_last) / maxf(delta, 1e-6)
	agent_last = agent_pos
	robot.transform = Transform3D(agent_basis, agent_pos)
	for e: Dictionary in client.new_events:
		if e.get("body") == "agent" and e.get("e") in ["pushed", "used"]:
			gesture_kind = "push" if e["e"] == "pushed" else "reach"
			gesture_left = 0.8
		if e.get("e") != "contact":   # contacts are many and small; the HUD lists the rest
			events_shown.append(e)
	client.new_events.clear()
	while events_shown.size() > 6:
		events_shown.pop_front()
	gesture_left = maxf(0.0, gesture_left - delta)
	if holding:
		robot.drive(speed, "reach", 0.5)
	elif gesture_left > 0.0:
		robot.drive(speed, gesture_kind, 1.0 - gesture_left / 0.8)
	else:
		robot.drive(speed, "", 0.0)
	_draw_lines()
	_draw_structures()
	_place_sun(agent_pos)
	_place_camera(agent_pos, agent_basis, delta)
	_update_hud()
	if shot_path != "" and not shot_taken and elapsed > shot_seconds:
		shot_taken = true
		await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_png(shot_path)
		get_tree().quit()


## Walls as slabs along the core's polylines, and bridge decks, from the snapshot (they rarely change).
func _draw_structures() -> void:
	_draw_arch()
	var walls: Array = client.cur_meta.get("walls", [])
	var key := str(walls.size()) + str(walls.hash())
	if key != walls_key:
		walls_key = key
		if walls_node:
			walls_node.queue_free()
		walls_node = Node3D.new()
		walls_node.name = "Walls"
		add_child(walls_node)
		var stone := _mat(Color(0.92, 0.89, 0.82))
		for w: Dictionary in walls:
			var pts: Array = w["points"]
			for i in pts.size() - 1:
				var a := _v(pts[i]) / 1000.0
				var b := _v(pts[i + 1]) / 1000.0
				var mid := ((a + b) * 0.5).normalized()
				var ground := R + minf(height_at(a.normalized()), height_at(b.normalized()))
				var hgt := float(w["height"]) / 1000.0
				var along := (b - a)
				var len_m := along.length()
				var x := along.normalized()
				var up := mid
				var z := x.cross(up).normalized()
				var holder := Node3D.new()
				holder.transform = Transform3D(Basis(x, up, z), mid * ground)
				walls_node.add_child(holder)
				# open side of furniture faces home (the Sanctuary's rooms open towards it)
				var face := 1.0 if z.dot(Vector3.RIGHT - mid) < 0.0 else -1.0
				_wall_look(holder, String(w.get("shape", "wall")), len_m, hgt, float(w["thickness"]) / 1000.0, stone, face)
	var bridges: Array = client.cur_meta.get("bridges", [])
	var bkey := str(bridges.hash())
	if bkey != bridges_key:
		bridges_key = bkey
		if bridges_node:
			bridges_node.queue_free()
		bridges_node = Node3D.new()
		bridges_node.name = "Bridges"
		add_child(bridges_node)
		var wood := _mat(Color(0.74, 0.52, 0.34))
		for br: Dictionary in bridges:
			var pts: Array = br["points"]
			for i in pts.size() - 1:
				var a := _v(pts[i]) / 1000.0
				var b := _v(pts[i + 1]) / 1000.0
				var x := (b - a).normalized()
				var up := ((a + b) * 0.5).normalized()
				var z := x.cross(up).normalized()
				var mi := MeshInstance3D.new()
				mi.mesh = _box(Vector3(a.distance_to(b) + 0.4, 0.2, float(br["width"]) / 1000.0))
				mi.material_override = wood
				mi.transform = Transform3D(Basis(x, up, z), (a + b) * 0.5 - up * 0.1)
				bridges_node.add_child(mi)
				for side in [-1.0, 1.0]:   # rails
					var rail := MeshInstance3D.new()
					rail.mesh = _box(Vector3(a.distance_to(b) + 0.4, 0.08, 0.08))
					rail.material_override = wood
					rail.transform = Transform3D(Basis(x, up, z), (a + b) * 0.5 + up * 0.9 + z * side * float(br["width"]) / 2000.0)
					bridges_node.add_child(rail)


## The stone span of the cliff arch (PLACES_ART.json: art.rock_high1 and 2), drawn above head height between the two
## pillars once both exist in the core. Scenery: nothing walks on it, and it blocks nothing below 4 m.
func _draw_arch() -> void:
	if arch_done:
		return
	var names: Dictionary = land.get("places", {})
	if not (names.has("art.rock_high1") and names.has("art.rock_high2")):
		return
	var ids := []
	for nm in ["art.rock_high1", "art.rock_high2"]:
		var v: Variant = names[nm]
		ids.append(str(v[0]) if v is Array else str(v))
	if not (client.cur.has(ids[0]) and client.cur.has(ids[1])):
		return
	arch_done = true
	var a := _v(client.cur[ids[0]]["pos"]) / 1000.0
	var b := _v(client.cur[ids[1]]["pos"]) / 1000.0
	var h := float(client.cur[ids[0]]["height"]) / 1000.0
	var up := ((a + b) * 0.5).normalized()
	var x := (b - a).normalized()
	var z := x.cross(up).normalized()
	var span := MeshInstance3D.new()
	span.name = "ArchSpan"
	span.mesh = _box(Vector3(a.distance_to(b) + 3.0, 1.6, 2.4))
	span.material_override = _mat(Color(0.62, 0.58, 0.70))
	span.transform = Transform3D(Basis(x, up, z), (a + b) * 0.5 + up * (h + 0.6))
	add_child(span)


## The look of one wall segment by its shape, in a frame with x along the segment, y up, z across, origin at the
## ground in the middle. The collider is the core's slab of the same length, height and thickness.
func _wall_look(p: Node3D, shape: String, l: float, h: float, t: float, stone: Material, back := 1.0) -> void:
	var wood := _mat(Color(0.74, 0.54, 0.36))
	var dark := _mat(Color(0.30, 0.24, 0.20))
	match shape:
		"desk":
			_mi(p, _box(Vector3(l, 0.06, t)), wood, Vector3(0, h - 0.03, 0))
			for sx in [-1.0, 1.0]:
				for sz in [-1.0, 1.0]:
					_mi(p, _box(Vector3(0.06, h - 0.06, 0.06)), wood, Vector3(sx * (l * 0.5 - 0.06), (h - 0.06) * 0.5, sz * (t * 0.5 - 0.06)))
		"bench":
			_mi(p, _box(Vector3(l, 0.07, t)), wood, Vector3(0, h - 0.035, 0))
			for sx in [-1.0, 1.0]:
				_mi(p, _box(Vector3(0.08, h - 0.07, t * 0.8)), wood, Vector3(sx * (l * 0.5 - 0.1), (h - 0.07) * 0.5, 0))
		"shelf":
			_mi(p, _box(Vector3(l, h, 0.04)), wood, Vector3(0, h * 0.5, back * (t * 0.5 - 0.02)))
			for sx in [-1.0, 1.0]:
				_mi(p, _box(Vector3(0.04, h, t)), wood, Vector3(sx * (l * 0.5 - 0.02), h * 0.5, 0))
			var rows := 4
			for r in rows:
				var y := 0.1 + r * (h - 0.1) / rows
				_mi(p, _box(Vector3(l, 0.03, t)), wood, Vector3(0, y, 0))
				var n := int(l / 0.07)
				for k in n:
					if (k * 7 + r * 3) % 9 == 0:
						continue
					var bh := (h / rows) * (0.55 + 0.25 * ((k * 5 + r) % 3) / 2.0)
					var colr: Material = [_mat(Color(0.30, 0.56, 0.58)), _mat(Color(0.86, 0.62, 0.36)), _mat(Color(0.90, 0.88, 0.80)), dark][(k + r) % 4]
					_mi(p, _box(Vector3(0.05, bh, t * 0.7)), colr, Vector3(-l * 0.5 + 0.06 + k * 0.07, y + 0.015 + bh * 0.5, 0))
		_:
			_mi(p, _box(Vector3(l, h, t)), stone, Vector3(0, h * 0.5, 0))


## Wires between connected bodies (a slight sag) and light beams, from the snapshot.
func _draw_lines() -> void:
	var wires: Array = client.cur_meta.get("wires", [])
	var key := str(wires) + str(client.cur.size())
	if key != wires_key:
		wires_key = key
		var im := ImmediateMesh.new()
		im.surface_begin(Mesh.PRIMITIVE_LINES)
		for w: Array in wires:
			if not client.cur.has(w[0]) or not client.cur.has(w[1]):
				continue
			var a := _v(client.cur[w[0]]["pos"]) / 1000.0
			var b := _v(client.cur[w[1]]["pos"]) / 1000.0
			for i in 10:
				for t in [i / 10.0, (i + 1) / 10.0]:
					var q: Vector3 = a.lerp(b, t)
					im.surface_add_vertex(q + q.normalized() * (0.12 + sin(PI * t) * 0.25))
		im.surface_end()
		if wires_node == null:
			wires_node = _mi(self, im, _mat(Color(0.16, 0.15, 0.14)))
		else:
			wires_node.mesh = im
	var beams: Array = client.cur_meta.get("beams", [])
	var bkey := str(beams)
	if bkey != beams_key:
		beams_key = bkey
		var im2 := ImmediateMesh.new()
		var any := false
		for bm: Array in beams:
			if bm.size() < 2:
				continue
			if not any:
				im2.surface_begin(Mesh.PRIMITIVE_LINES)
				any = true
			for i in bm.size() - 1:
				im2.surface_add_vertex(_v(bm[i]) / 1000.0)
				im2.surface_add_vertex(_v(bm[i + 1]) / 1000.0)
		if any:
			im2.surface_end()
		if beams_node == null:
			beams_node = _mi(self, im2, _mat(Color(1.0, 0.62, 0.38), 3.0))
		else:
			beams_node.mesh = im2


func _build_sky() -> void:
	sky_material = ShaderMaterial.new()
	sky_material.shader = load("res://shaders/third_party/stylized_sky_eden.gdshader")
	var sky := Sky.new()
	sky.sky_material = sky_material
	environment = Environment.new()
	environment.background_mode = Environment.BG_SKY
	environment.sky = sky
	environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	environment.ambient_light_color = Color(0.55, 0.62, 0.80)
	environment.ambient_light_energy = 0.45
	environment.tonemap_mode = Environment.TONE_MAPPER_LINEAR
	environment.glow_enabled = true
	environment.glow_intensity = 0.35
	environment.fog_enabled = true
	environment.fog_density = 0.0011
	environment.fog_sky_affect = 0.0
	var we := WorldEnvironment.new()
	we.environment = environment
	add_child(we)
	sun = DirectionalLight3D.new()
	sun.light_energy = 1.0
	sun.shadow_enabled = true
	sun.directional_shadow_max_distance = 120.0
	add_child(sun)


## The sun is the core's: its direction comes with every snapshot.
func _place_sun(at: Vector3) -> void:
	var s := _v(client.cur_meta["sun"]).normalized()
	var ref := Vector3.UP if absf(s.dot(Vector3.UP)) < 0.95 else Vector3.RIGHT
	sun.look_at_from_position(s * 1000.0, Vector3.ZERO, ref)
	var up := at.normalized() if at != Vector3.ZERO else Vector3.RIGHT
	var height := s.dot(up)
	sun.light_energy = 1.35 * smoothstep(-0.08, 0.15, height)
	sun.light_color = Color(1.0, 0.86, 0.70).lerp(Color(1.0, 0.95, 0.86), smoothstep(0.1, 0.5, height))
	var day := smoothstep(-0.12, 0.3, height)
	sky_material.set_shader_parameter("day", day)
	sky_material.set_shader_parameter("up_dir", up)
	environment.ambient_light_energy = lerpf(0.30, 0.62, day)
	environment.ambient_light_color = Color(0.40, 0.44, 0.70).lerp(Color(0.80, 0.80, 0.74), day)
	environment.fog_light_color = Color(0.12, 0.12, 0.26).lerp(Color(0.86, 0.90, 0.92), day)


func _place_camera(agent_pos: Vector3, agent_basis: Basis, delta: float) -> void:
	if robot != null and eye == Vector2i.ZERO:
		robot.visible = not through_eyes
	if through_eyes and eye == Vector2i.ZERO:
		cam.keep_aspect = Camera3D.KEEP_WIDTH
		cam.fov = 120.0
		cam.global_transform = Transform3D(agent_basis, agent_pos + agent_pos.normalized() * 1.5)
		return
	if eye == Vector2i.ZERO:
		cam.keep_aspect = Camera3D.KEEP_HEIGHT
		cam.fov = 62.0
	if eye != Vector2i.ZERO:
		if robot != null:
			robot.visible = false
		cam.global_transform = Transform3D(agent_basis, agent_pos + agent_pos.normalized() * 1.5)
		if eye_on_request and eye_delivery == 2:
			_eye_serve_v2()
		elif eye_on_request:
			_eye_serve()
		else:
			_eye_frame()
		return
	if use_free:
		var v := Vector3.ZERO
		if Input.is_physical_key_pressed(KEY_W): v.z -= 1.0
		if Input.is_physical_key_pressed(KEY_S): v.z += 1.0
		if Input.is_physical_key_pressed(KEY_A): v.x -= 1.0
		if Input.is_physical_key_pressed(KEY_D): v.x += 1.0
		if Input.is_physical_key_pressed(KEY_E): v.y += 1.0
		if Input.is_physical_key_pressed(KEY_Q): v.y -= 1.0
		if cam.position == Vector3.ZERO:
			var target := agent_pos
			var ids: Variant = land.get("places", {}).get(view_place)
			var id: String = str(ids[0]) if ids is Array and not ids.is_empty() else str(ids) if ids != null else ""
			var tall := 0.0
			if id != "" and client.cur.has(id):
				target = _v(client.cur[id]["pos"]) / 1000.0
				tall = float(client.cur[id]["height"]) / 1000.0
			var up := target.normalized()
			var dist := 34.0 if view_place == "" else maxf(9.0, tall * 1.9)
			target += up * tall * 0.3
			var side := Sim_basis(up).z
			cam.look_at_from_position(target + up * dist * 0.8 + side * dist, target + up * 0.8, up)
		cam.translate_object_local(v * (40.0 if Input.is_physical_key_pressed(KEY_SHIFT) else 10.0) * delta)
		return
	var up2 := agent_pos.normalized()
	var back := agent_basis.z.rotated(up2, orbit_yaw)
	var want := agent_pos + up2 * (1.3 + orbit_dist * 0.18) + back * orbit_dist
	cam.position = want if cam.position == Vector3.ZERO else cam.position.lerp(want, 1.0 - exp(-3.0 * delta))
	cam.look_at(agent_pos + up2 * 1.15 - back * 2.0, up2)


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo:
		match (event as InputEventKey).physical_keycode:
			KEY_C:
				use_free = not use_free
				cam.position = Vector3.ZERO
			KEY_F:    # REI copy: find REI (back to the follow camera, placed behind her)
				use_free = false
				through_eyes = false
				cam.position = Vector3.ZERO
			KEY_V:    # REI copy: through REI's eyes and back
				through_eyes = not through_eyes
				cam.position = Vector3.ZERO
			KEY_ESCAPE: get_tree().quit()
	elif event is InputEventMouseButton:
		var mb := event as InputEventMouseButton
		if mb.button_index == MOUSE_BUTTON_RIGHT:
			looking = mb.pressed
			Input.mouse_mode = Input.MOUSE_MODE_CAPTURED if looking else Input.MOUSE_MODE_VISIBLE
		elif mb.pressed and mb.button_index == MOUSE_BUTTON_WHEEL_UP:
			orbit_dist = maxf(2.5, orbit_dist * 0.9)
		elif mb.pressed and mb.button_index == MOUSE_BUTTON_WHEEL_DOWN:
			orbit_dist = minf(200.0, orbit_dist * 1.1)
	elif event is InputEventMouseMotion and looking:
		var rel := (event as InputEventMouseMotion).relative
		if use_free:
			cam.global_rotate(cam.global_position.normalized(), -rel.x * 0.003)
			cam.rotate_object_local(Vector3.RIGHT, -rel.y * 0.003)
		else:
			orbit_yaw -= rel.x * 0.005


func _build_hud() -> void:
	var layer := CanvasLayer.new()
	add_child(layer)
	hud = Label.new()
	hud.position = Vector2(16, 12)
	hud.add_theme_font_size_override("font_size", 15)
	hud.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.9))
	layer.add_child(hud)
	note = Label.new()
	note.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_WIDE)
	note.offset_top = -60.0
	note.offset_bottom = -14.0
	note.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	note.vertical_alignment = VERTICAL_ALIGNMENT_BOTTOM
	note.add_theme_font_size_override("font_size", 17)
	note.add_theme_color_override("font_color", Color(1.0, 0.85, 0.4))
	note.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.9))
	layer.add_child(note)


func _update_hud() -> void:
	var src: String = "recorded history " + client.history_path if client.mode == "recorded" else "live world server " + client.base_url
	var t := "EDEN, continuous world core   source: %s\n" % src
	if client.error != "":
		t += client.error + "\n"
	elif not client.cur_meta.is_empty():
		var tick := int(client.cur_meta["tick"])
		var day := int(client.cur_meta.get("day", 24000))
		var hr := fposmod(float(tick % day) / day * 24.0 + 12.0, 24.0)
		t += "day %d   %02d:%02d   tick %d   bodies %d   wires %d   beams %d\n" % [tick / day + 1, int(hr), int(fmod(hr, 1.0) * 60.0),
			tick, client.cur.size(), client.cur_meta.get("wires", []).size(), client.cur_meta.get("beams", []).size()]
		var ev := []
		for e: Dictionary in events_shown:
			ev.append("%s %s" % [e.get("e"), e.get("thing", e.get("body", ""))])
		t += "recent world events: %s\n" % (", ".join(ev) if not ev.is_empty() else "none")
	t += "camera: %s [C]   find REI [F]   REI's eyes [V]   right mouse: look   wheel: distance   free camera: WASD QE, Shift faster\n" % ("REI's eyes" if through_eyes else "free" if use_free else "follow")
	t += "Everything solid is drawn from the core's snapshot. Sky, flowers, grass and paths are scenery added here."
	hud.text = t
	var agent: String = str(client.status.get("agent", ""))
	note.text = ("Agent body: %s" % agent) if agent != "" else ""
	var act: Variant = client.status.get("activity")    # REI copy: REI's current activity from tools/eden_ui.py
	if act is Dictionary and act.get("kind") != null:
		note.text = "REI: %s %s" % [str(act.get("kind")), str(act.get("phase")) if act.get("phase") != null else ""]


## Delivery v2: one long-poll returns the next request together with the snapshot to draw.
func _eye_ask() -> void:
	if eye_next == null or eye_next.get_http_client_status() != HTTPClient.STATUS_DISCONNECTED:
		return
	eye_last_ask = Time.get_ticks_msec()
	eye_next.request(client.base_url + "/api/eye/next?after=%d&wait=1.0" % eye_last_id)


func _on_eye_next(result: int, code: int, _h: PackedStringArray, body: PackedByteArray) -> void:
	if result != HTTPRequest.RESULT_SUCCESS or code != 200:
		get_tree().create_timer(0.2).timeout.connect(_eye_ask)
		return
	var r: Variant = JSON.parse_string(body.get_string_from_utf8())
	if r is Dictionary and r.has("id") and int(r["id"]) > eye_last_id and eye_pending.is_empty() and r.has("snapshot"):
		eye_t = {"g_recv": Time.get_ticks_msec()}
		var snap: Dictionary = r["snapshot"]
		client._set_snapshot(snap, snap["bodies"])
		client.snap_count += 1
		eye_t["g_applied"] = Time.get_ticks_msec()
		r.erase("snapshot")
		eye_pending = r
		eye_dirty = true
		return                 # the next ask follows the posted frame
	call_deferred("_eye_ask")


## Delivery v2: draw the applied snapshot once, post its pixels with a fresh time-limited request, ask again.
func _eye_serve_v2() -> void:
	if eye_pending.is_empty() or eye_busy:
		return
	eye_busy = true
	eye_busy_since = Time.get_ticks_msec()
	eye_dirty = false
	var req := eye_pending
	eye_vp.render_target_update_mode = SubViewport.UPDATE_ONCE
	await RenderingServer.frame_post_draw
	if not eye_busy:           # reset by the watchdog meanwhile
		return
	var img := eye_vp.get_texture().get_image()
	eye_t["g_rendered"] = Time.get_ticks_msec()
	img.convert(Image.FORMAT_RGB8)
	eye_t["g_posted"] = Time.get_ticks_msec()
	var url: String = client.base_url + "/api/eye/frame?id=%d&tick=%d&w=%d&h=%d&g_recv=%d&g_applied=%d&g_rendered=%d&g_posted=%d" % [
		int(req["id"]), int(client.cur_meta["tick"]), img.get_width(), img.get_height(), int(eye_t.get("g_recv", 0)),
		int(eye_t.get("g_applied", 0)), int(eye_t["g_rendered"]), int(eye_t["g_posted"])]
	eye_posting = true
	var accepted: bool = await _eye_post(url, img.get_data(), int(req["id"]))
	eye_posting = false
	if accepted:               # only now is the frame delivered; otherwise the request stays open on the server
		eye_last_id = int(req["id"])
		eye_count += 1
	eye_pending = {}
	eye_busy = false
	_eye_ask()


## Offer one drawn frame to the server until it accepts it (HTTP 200), at most EYE_POST_TRIES times, always the same bytes.
## Each try has its own wall clock: HTTPRequest's timeout would count the long frame just drawn and expire at once.
func _eye_post(url: String, data: PackedByteArray, id: int) -> bool:
	for attempt in range(1, EYE_POST_TRIES + 1):
		var post := HTTPRequest.new()
		post.timeout = 0.0
		post.accept_gzip = false
		post.use_threads = eye_threads
		add_child(post)
		var answer: Array = []     # [result, http code] once the request completed
		post.request_completed.connect(func(r: int, c: int, _hh: PackedStringArray, _b: PackedByteArray) -> void: answer.append_array([r, c]))
		var limit := EYE_POST_MS
		if eye_fail_posts > 0:
			eye_fail_posts -= 1
			limit = 0
		var started := Time.get_ticks_msec()
		var err := post.request_raw(url + "&g_try=%d&g_post_failures=%d" % [attempt, eye_post_failures],
			PackedStringArray(["Content-Type: application/octet-stream"]), HTTPClient.METHOD_POST, data)
		while err == OK and answer.is_empty() and Time.get_ticks_msec() - started < limit:
			await get_tree().process_frame
		var took := Time.get_ticks_msec() - started
		if answer.is_empty():
			post.cancel_request()
		post.queue_free()
		if err == OK and answer.size() == 2 and int(answer[0]) == HTTPRequest.RESULT_SUCCESS and int(answer[1]) == 200:
			return true
		eye_post_failures += 1
		print("EYE_POST_FAILED id ", id, " try ", attempt, " of ", EYE_POST_TRIES, " after ", took, " ms, error ", err,
			", answer ", answer if not answer.is_empty() else ["expired"])
		await get_tree().process_frame
	print("EYE_POST_GAVE_UP id ", id)
	return false


## Delivery v2: never stay stuck: a frame in progress for over 5 s is dropped; a lost long-poll is re-asked.
func _eye_watchdog() -> void:
	var now := Time.get_ticks_msec()
	if eye_posting:            # delivery bounds itself (EYE_POST_TRIES x EYE_POST_MS)
		return
	if eye_busy and now - eye_busy_since > 5000:
		print("EYE_WATCHDOG reset a frame stuck for ", now - eye_busy_since, " ms, id ", int(eye_pending.get("id", -1)))
		eye_busy = false
		eye_pending = {}
		_eye_ask()
	elif not eye_busy and eye_pending.is_empty() and now - eye_last_ask > 3000:
		_eye_ask()


func _on_eye_request(result: int, code: int, _h: PackedStringArray, body: PackedByteArray) -> void:
	if result != HTTPRequest.RESULT_SUCCESS or code != 200:
		return
	var r: Variant = JSON.parse_string(body.get_string_from_utf8())
	if r is Dictionary and r.has("id") and int(r["id"]) > eye_last_id and eye_pending.is_empty():
		eye_pending = r
		eye_pending["_after"] = client.snap_count   # draw only a snapshot fetched after this request
		client.poll_now()


## On request: once the snapshot of the asked tick is drawn, send that frame's pixels (RGB8 rows, top first).
func _eye_serve() -> void:
	var now := Time.get_ticks_msec() / 1000.0
	if eye_pending.is_empty():
		eye_poll_left -= get_process_delta_time()
		if eye_poll_left <= 0.0 and eye_poll.get_http_client_status() == HTTPClient.STATUS_DISCONNECTED:
			eye_poll_left = 0.02
			eye_poll.request(client.base_url + "/api/eye/request")
		return
	if eye_busy:
		return
	if int(client.cur_meta.get("tick", -1)) < int(eye_pending["tick"]) or client.snap_count <= int(eye_pending.get("_after", -1)):
		client.poll_now()
		return
	eye_busy = true
	var req := eye_pending
	await RenderingServer.frame_post_draw
	var img := (eye_vp.get_texture() if eye_vp != null else get_viewport().get_texture()).get_image()
	img.convert(Image.FORMAT_RGB8)
	var url: String = client.base_url + "/api/eye/frame?id=%d&tick=%d&w=%d&h=%d" % [int(req["id"]), int(client.cur_meta["tick"]), img.get_width(), img.get_height()]
	while eye_req.get_http_client_status() != HTTPClient.STATUS_DISCONNECTED:
		await get_tree().process_frame
	eye_req.request_raw(url, PackedStringArray(["Content-Type: application/octet-stream"]), HTTPClient.METHOD_POST, img.get_data())
	eye_last_id = int(req["id"])
	eye_pending = {}
	eye_busy = false
	eye_count += 1


func _eye_frame() -> void:
	if eye_count == 0:
		eye_t0 = Time.get_ticks_msec() / 1000.0
	eye_count += 1
	if eye_count % eye_every == 0 and eye_req.get_http_client_status() == HTTPClient.STATUS_DISCONNECTED:
		var img := (eye_vp.get_texture() if eye_vp != null else get_viewport().get_texture()).get_image()
		if img != null:
			eye_req.request_raw(client.base_url + "/api/eye", PackedStringArray(["Content-Type: image/png"]),
				HTTPClient.METHOD_POST, img.save_png_to_buffer())
			eye_sent += 1
	if eye_count % 100 == 0 or (eye_frames > 0 and eye_count >= eye_frames):
		var dt := Time.get_ticks_msec() / 1000.0 - eye_t0
		print("EYE_STATS ", JSON.stringify({"frames": eye_count, "seconds": snappedf(dt, 0.01),
			"fps": snappedf(eye_count / maxf(dt, 1e-6), 0.1), "sent": eye_sent, "size": [eye.x, eye.y],
			"renderer": RenderingServer.get_video_adapter_name()}))
	if eye_frames > 0 and eye_count >= eye_frames:
		get_tree().quit()
