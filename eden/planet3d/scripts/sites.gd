extends RefCounted
## Built places of the first region of EDEN, after Astra's proposal of 2026-12-06 ("what I'd build first"): REI's
## Sanctuary at home, the Atelier, the experimental chamber, the Grove's stone circle, the Silent City, the Astrarium,
## and distant landmarks (Foundry, Tidal Gardens, Expanse, Monolith, the mouth of the Echoing Depths).
## All of it is decoration: static, designed for EDEN, and not part of the logical world. Nothing here moves or
## responds, because no journal event says it did; mechanisms, mirrors and levers are props until the logical world
## (track A) has them and the journal records their use.

const Sim := preload("res://scripts/sim.gd")
const Terrain := preload("res://scripts/terrain.gd")
const Glyphs := preload("res://scripts/glyphs.gd")

var m: Node3D          ## main.gd, for its mesh and material helpers
var terrain: RefCounted
var glyphs: RefCounted
var R: float
var home: Vector3

var ivory: Material
var stone: Material
var dark: Material
var roof: Material
var teal: Material
var ochre: Material
var glass: Material
var water: Material
var ink: Material
var glow: Material


func build(main: Node3D) -> void:
	m = main
	terrain = m.terrain
	R = m.R
	home = m.home
	glyphs = Glyphs.new()
	ivory = m._mat(Color(0.94, 0.92, 0.87))
	stone = m._mat(Color(0.82, 0.79, 0.71))
	dark = m._mat(Color(0.20, 0.21, 0.24))
	roof = m._mat(Color(0.30, 0.56, 0.58))
	teal = m._mat(Color(0.42, 0.78, 0.74), 0.3)
	ochre = m._mat(Color(0.84, 0.66, 0.44))
	glass = m._mat(Color(0.70, 0.90, 0.95), 0.4)
	water = m._mat(Color(0.42, 0.70, 0.80), 0.15)
	ink = m._mat(Color(0.25, 0.27, 0.32))
	glow = m._mat(Color(0.42, 0.98, 0.92), 1.4)
	sanctuary()
	atelier()
	chamber()
	grove_circle()
	silent_city()
	astrarium()
	foundry()
	tidal_gardens()
	expanse()
	monolith()
	depths()


# ---------------------------------------------------------------- helpers

func region(name: String) -> Dictionary:
	for g: Dictionary in terrain.regions:
		if g["name"] == name:
			return g
	return {}


func bearing_of(u: Vector3) -> float:
	return atan2(u.dot(terrain.tb.z), u.dot(terrain.tb.x))


## A node standing on the ground at direction u, its -Z facing `toward` (a direction on the sphere).
func site(u: Vector3, toward: Vector3, node_name: String, sink := 0.05) -> Node3D:
	var n := Node3D.new()
	n.name = node_name
	n.transform = Transform3D(Sim.surface_basis(u, toward - u), u * (terrain.radius_at(u) - sink))
	m.add_child(n)
	return n


func box(p: Node3D, size: Vector3, mat: Material, pos: Vector3, rot := Vector3.ZERO) -> MeshInstance3D:
	return m._mesh(p, m._box(size), mat, pos, rot)


func cyl(p: Node3D, r_top: float, r_bot: float, h: float, mat: Material, pos: Vector3, rot := Vector3.ZERO) -> MeshInstance3D:
	return m._mesh(p, m._cyl(r_top, r_bot, h), mat, pos, rot)


func ring(p: Node3D, inner: float, outer: float, mat: Material, pos: Vector3, rot := Vector3.ZERO) -> MeshInstance3D:
	var t := TorusMesh.new()
	t.inner_radius = inner
	t.outer_radius = outer
	t.rings = 24
	t.ring_segments = 8
	return m._mesh(p, t, mat, pos, rot)


func label(p: Node3D, text: String, pos: Vector3) -> void:
	var l := Label3D.new()
	l.text = text
	l.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	l.pixel_size = 0.0022
	l.font_size = 40
	l.outline_size = 8
	l.modulate = Color(1, 1, 0.94, 0.85)
	l.position = pos
	p.add_child(l)


# ---------------------------------------------------------------- the Sanctuary

## REI's home: an open central chamber over `home`, and small rooms set between the paths to the stations, so the
## body's walks (straight lines from home) never pass through a wall. Never locked; nothing here is a puzzle.
func sanctuary() -> void:
	var start := String(m.run.get("start", ""))
	var bearings: Array = []
	for p: Dictionary in m.run.get("places", []):
		if String(p["id"]) != start:
			bearings.append(bearing_of(m.sim.dirs[String(p["id"])]))
	bearings.sort()
	var gaps: Array = []
	for k in bearings.size():
		var a: float = bearings[k]
		var b: float = bearings[(k + 1) % bearings.size()] + (TAU if k == bearings.size() - 1 else 0.0)
		gaps.append((a + b) * 0.5)
	# central chamber: columns between the paths, a roof ring open to the sky, a floor star
	var c := site(home, terrain.around(0.1, 0.0), "Sanctuary", 0.0)
	for g: float in gaps:
		var col_at := _local(home, terrain.around(1.45 / R, g))
		cyl(c, 0.09, 0.11, 1.9, ivory, col_at + Vector3(0, 0.95, 0))
	ring(c, 1.48, 1.62, roof, Vector3(0, 1.95, 0))
	ring(c, 1.55, 1.64, glow, Vector3(0, 1.88, 0))
	label(c, "Sanctuary", Vector3(0, 2.45, 0))
	var rooms := ["library", "study", "workshop", "garden", "gallery", "observatory", "communication", "terrace", "pond", "garden"]
	for k in gaps.size():
		var u: Vector3 = terrain.around(3.6 / R, gaps[k])
		room(rooms[k % rooms.size()], u, k)


func _local(origin: Vector3, u: Vector3) -> Vector3:
	var b := Sim.surface_basis(origin, terrain.around(0.1, 0.0) - origin)
	var w := u * R - origin * R
	return Vector3(w.dot(b.x), w.dot(b.y), w.dot(b.z))


func room(kind: String, u: Vector3, k: int) -> void:
	var r := site(u, home, "Room_" + kind, 0.0)
	var walled := kind in ["library", "study", "workshop", "gallery", "communication"]
	if walled:
		box(r, Vector3(1.5, 0.08, 1.3), stone, Vector3(0, 0.04, 0))
		box(r, Vector3(1.5, 1.15, 0.1), ivory, Vector3(0, 0.6, 0.6))
		box(r, Vector3(0.1, 0.55, 1.2), ivory, Vector3(-0.72, 0.3, 0.0))
		box(r, Vector3(0.1, 0.55, 1.2), ivory, Vector3(0.72, 0.3, 0.0))
		for x in [-0.68, 0.68]:
			cyl(r, 0.04, 0.05, 1.2, ivory, Vector3(x, 0.6, -0.6))
		box(r, Vector3(1.7, 0.08, 1.5), roof, Vector3(0, 1.24, 0), Vector3(-6, 0, 0))
		glyphs.add_glyph(r, k, Vector3(0, 1.0, 0.54), 0.22, ink)   # the room's sign, in EDEN's script
	match kind:
		"library":
			for row in 3:
				box(r, Vector3(1.2, 0.05, 0.24), stone, Vector3(0, 0.25 + row * 0.28, 0.42))
				for b in 9:
					var h := 0.14 + 0.06 * ((b * 7 + row * 3) % 3)
					var colr: Material = [ochre, roof, ivory, dark][(b + row) % 4]
					box(r, Vector3(0.09, h, 0.18), colr, Vector3(-0.5 + b * 0.12, 0.28 + row * 0.28 + h * 0.5, 0.42))
		"study":
			box(r, Vector3(0.8, 0.06, 0.45), ochre, Vector3(0, 0.5, 0.25))
			for x in [-0.35, 0.35]:
				box(r, Vector3(0.05, 0.48, 0.4), ochre, Vector3(x, 0.24, 0.25))
			cyl(r, 0.12, 0.12, 0.35, ochre, Vector3(0, 0.18, -0.15))
			cyl(r, 0.02, 0.05, 0.22, dark, Vector3(0.25, 0.64, 0.35))
			m._mesh(r, m._ball(0.06), glow, Vector3(0.25, 0.78, 0.35))
			glyphs.add_row(r, [3, 7, 11], Vector3(0, 0.85, 0.54), 0.1, ink)
		"workshop":
			box(r, Vector3(1.1, 0.08, 0.5), ochre, Vector3(0, 0.55, 0.3))
			box(r, Vector3(1.0, 0.5, 0.06), ochre, Vector3(0, 0.28, 0.5))
			_gear(r, Vector3(-0.3, 0.75, 0.3), 0.14, dark)
			box(r, Vector3(0.15, 0.15, 0.15), roof, Vector3(0.2, 0.67, 0.25))
			box(r, Vector3(0.1, 0.1, 0.1), ochre, Vector3(0.36, 0.64, 0.3))
		"gallery":
			# plinths stand empty: REI has not chosen to keep anything yet
			for x in [-0.45, 0.0, 0.45]:
				box(r, Vector3(0.26, 0.5, 0.26), stone, Vector3(x, 0.25, 0.2))
		"communication":
			ring(r, 0.36, 0.44, dark, Vector3(0, 0.62, 0.5), Vector3(90, 0, 0))
			m._mesh(r, m._cyl(0.36, 0.36, 0.02), dark, Vector3(0, 0.62, 0.53), Vector3(90, 0, 0))
		"observatory":
			cyl(r, 0.35, 0.45, 2.6, ivory, Vector3(0, 1.3, 0))
			m._mesh(r, m._ball(0.42, 1.0), roof, Vector3(0, 2.62, 0))
			cyl(r, 0.06, 0.09, 0.7, dark, Vector3(0, 2.9, -0.2), Vector3(-50, 0, 0))
			box(r, Vector3(0.12, 0.6, 0.02), dark, Vector3(0, 0.3, -0.44))   # door
		"garden":
			for f in 6:
				var a := TAU * f / 6.0
				m._kenney(["flower_yellowA", "flower_purpleA", "plant_bush"][f % 3], (u + Sim.surface_basis(u, home - u) * Vector3(cos(a), 0, sin(a)) * 0.012).normalized(), 1.6, a)
			m._kenney("tree_default", u, 2.0, 0.0, Color(0.95, 0.62, 0.62, 1))
		"terrace":
			box(r, Vector3(1.6, 0.1, 1.0), stone, Vector3(0, 0.05, 0))
			for x in [-0.4, 0.4]:
				box(r, Vector3(0.6, 0.08, 0.22), ochre, Vector3(x, 0.32, 0.25))
				box(r, Vector3(0.6, 0.25, 0.05), ochre, Vector3(x, 0.45, 0.36))
		"pond":
			cyl(r, 0.7, 0.72, 0.06, stone, Vector3(0, 0.03, 0))
			cyl(r, 0.62, 0.62, 0.08, water, Vector3(0, 0.05, 0))
			m._kenney("lily_large", u, 1.0, 0.4)


func _gear(p: Node3D, at: Vector3, radius: float, mat: Material, axis_rot := Vector3(90, 0, 0)) -> void:
	var g := Node3D.new()
	g.position = at
	g.rotation_degrees = axis_rot
	p.add_child(g)
	cyl(g, radius, radius, radius * 0.4, mat, Vector3.ZERO)
	for t in 10:
		var a := TAU * t / 10.0
		box(g, Vector3(radius * 0.3, radius * 0.4, radius * 0.3), mat, Vector3(cos(a), 0, sin(a)) * radius * 1.08, Vector3(0, -rad_to_deg(a), 0))


# ---------------------------------------------------------------- the first region

func _centre(name: String) -> Vector3:
	return region(name)["dir"]


func atelier() -> void:
	var u := _centre("atelier")
	var a := site(u, home, "Atelier", 0.0)
	label(a, "Atelier", Vector3(0, 2.8, 0))
	box(a, Vector3(5.0, 0.1, 4.0), stone, Vector3(0, 0.05, 0))
	for x in [-2.3, 2.3]:
		for z in [-1.8, 1.8]:
			cyl(a, 0.07, 0.08, 2.2, ivory, Vector3(x, 1.1, z))
	for k in 7:   # a pergola of slats, so the workshop stays open to the light
		box(a, Vector3(0.12, 0.08, 4.2), ochre, Vector3(-2.4 + k * 0.8, 2.25, 0))
	box(a, Vector3(2.4, 0.1, 0.8), ochre, Vector3(0, 0.75, 1.2))   # workbench
	for x in [-1.1, 1.1]:
		box(a, Vector3(0.1, 0.7, 0.7), ochre, Vector3(x, 0.38, 1.2))
	# weights of three sizes
	for k in 3:
		cyl(a, 0.12 + k * 0.05, 0.12 + k * 0.05, 0.12 + k * 0.06, dark, Vector3(-0.8 + k * 0.4, 0.85 + k * 0.03, 1.2))
	# a balance
	box(a, Vector3(0.08, 0.7, 0.08), dark, Vector3(0.7, 1.15, 1.2))
	box(a, Vector3(0.9, 0.04, 0.05), dark, Vector3(0.7, 1.5, 1.2))
	for x in [0.3, 1.1]:
		cyl(a, 0.14, 0.12, 0.04, ochre, Vector3(x, 1.4, 1.2))
	# a lever on a fulcrum
	cyl(a, 0.0, 0.25, 0.3, stone, Vector3(-1.4, 0.25, -0.6))
	box(a, Vector3(1.6, 0.06, 0.12), ochre, Vector3(-1.4, 0.43, -0.6), Vector3(0, 0, 12))
	# two mirrors on stands and a lens
	for k in 2:
		var x := 0.6 + k * 1.0
		cyl(a, 0.03, 0.04, 0.9, dark, Vector3(x, 0.5, -0.8))
		box(a, Vector3(0.6, 0.5, 0.03), glass, Vector3(x, 1.1, -0.8), Vector3(0, 30 - k * 60, 0))
	ring(a, 0.16, 0.22, dark, Vector3(1.6, 1.0, 0.2), Vector3(90, 0, 0))
	m._mesh(a, m._cyl(0.17, 0.17, 0.03), glass, Vector3(1.6, 1.0, 0.2), Vector3(90, 0, 0))
	cyl(a, 0.03, 0.04, 0.85, dark, Vector3(1.6, 0.45, 0.2))
	# gears, a coil of wire, construction blocks
	_gear(a, Vector3(-1.9, 0.5, 0.7), 0.35, dark)
	_gear(a, Vector3(-1.35, 0.5, 0.95), 0.22, ochre)
	ring(a, 0.12, 0.2, roof, Vector3(1.4, 0.85, 1.2))
	for k in 6:
		box(a, Vector3(0.3, 0.3, 0.3), [ivory, roof, ochre][k % 3], Vector3(-0.4 + (k % 3) * 0.35, 0.25 + (k / 3) * 0.3, -1.4))


func chamber() -> void:
	var u := _centre("chamber")
	var c := site(u, home, "ExperimentChamber", 0.0)
	label(c, "Experiment chamber", Vector3(0, 3.0, 0))
	var w := 4.4
	box(c, Vector3(w, 0.12, w), m._mat(Color(0.78, 0.79, 0.84)), Vector3(0, 0.06, 0))
	box(c, Vector3(w, 2.0, 0.2), ivory, Vector3(0, 1.0, w * 0.5))
	box(c, Vector3(0.2, 2.0, w), ivory, Vector3(-w * 0.5, 1.0, 0))
	box(c, Vector3(0.2, 2.0, w), ivory, Vector3(w * 0.5, 1.0, 0))
	for x in [-1.45, 1.45]:   # front wall with a doorway facing home
		box(c, Vector3(1.5, 2.0, 0.2), ivory, Vector3(x, 1.0, -w * 0.5))
	box(c, Vector3(1.4, 0.5, 0.2), ivory, Vector3(0, 1.75, -w * 0.5))
	box(c, Vector3(w + 0.3, 0.15, 0.4), roof, Vector3(0, 2.05, w * 0.5))
	# inside: a pressure plate, a cube, an emitter and a receiver, and a reset panel
	box(c, Vector3(0.8, 0.04, 0.8), dark, Vector3(-1.0, 0.14, 0.8))
	box(c, Vector3(0.45, 0.45, 0.45), roof, Vector3(0.8, 0.35, -0.6))
	cyl(c, 0.12, 0.16, 0.6, dark, Vector3(1.6, 0.42, 1.5))
	m._mesh(c, m._ball(0.09), glow, Vector3(1.6, 0.8, 1.5))
	cyl(c, 0.12, 0.16, 0.6, dark, Vector3(-1.6, 0.42, -1.4))
	m._mesh(c, m._ball(0.09), dark, Vector3(-1.6, 0.8, -1.4))
	box(c, Vector3(0.6, 0.8, 0.08), dark, Vector3(1.0, 1.1, w * 0.5 - 0.15))
	glyphs.add_row(c, [5, 9], Vector3(1.0, 1.15, w * 0.5 - 0.2), 0.16, glow)


## The Grove's quiet mystery: a ring of standing stones, each with one glyph, around a low centre stone.
func grove_circle() -> void:
	var g := region("grove")
	var u: Vector3 = terrain.around(deg_to_rad(float(g["a"]) + 2.0), deg_to_rad(float(g["b"]) + 8.0))
	var c := site(u, home, "GroveCircle", 0.1)
	cyl(c, 0.55, 0.6, 0.35, stone, Vector3(0, 0.15, 0))
	for k in 7:
		var a := TAU * k / 7.0
		var s := Node3D.new()
		s.position = Vector3(cos(a), 0, sin(a)) * 2.1
		s.rotation.y = -a - PI * 0.5
		c.add_child(s)
		box(s, Vector3(0.45, 1.3 + 0.15 * (k % 3), 0.25), stone, Vector3(0, 0.6, 0))
		glyphs.add_glyph(s, k * 2 + 1, Vector3(0, 0.85, -0.14), 0.25, ink)


func silent_city() -> void:
	var g := region("silent_city")
	var rng := RandomNumberGenerator.new()
	rng.seed = 215
	var house_mat: Material = m._mat(Color(0.88, 0.70, 0.58))
	for k in 7:
		var u: Vector3 = terrain.around(deg_to_rad(float(g["a"]) + rng.randf_range(-3.5, 3.5)), deg_to_rad(float(g["b"]) + rng.randf_range(-9.0, 9.0)))
		if m._keep_clear(u, 0.01):
			continue
		var h := site(u, home, "CityHouse%d" % k, 0.1)
		var ht := rng.randf_range(1.2, 2.6)
		box(h, Vector3(2.2, ht, 0.25), house_mat, Vector3(0, ht * 0.5, 0.9))
		box(h, Vector3(0.25, ht * 0.7, 1.8), house_mat, Vector3(-1.0, ht * 0.35, 0))
		if k % 2 == 0:
			box(h, Vector3(0.25, ht * 0.45, 1.2), house_mat, Vector3(1.0, ht * 0.22, 0.3))
		# an inscription on the inner face, and on some houses a mural
		var row: Array = []
		for j in rng.randi_range(3, 5):
			row.append(rng.randi_range(0, 15))
		glyphs.add_row(h, row, Vector3(0, ht * 0.7, 0.76), 0.22, ink)
		if k % 3 == 0:
			_mural(h, Vector3(0, ht * 0.35, 0.77), rng)
	var gate := site(_centre("silent_city"), home, "CityGate", 0.1)
	for x in [-1.0, 1.0]:
		box(gate, Vector3(0.4, 3.2, 0.4), house_mat, Vector3(x, 1.6, -3.0))
	box(gate, Vector3(2.6, 0.4, 0.5), house_mat, Vector3(0, 3.3, -3.0))
	glyphs.add_row(gate, [0, 4, 8], Vector3(0, 3.3, -3.27), 0.26, ink)
	label(gate, "Silent City", Vector3(0, 4.2, -3.0))


## A mural: simple pictograms (a sun, three figures, waves) above a glyph line. Original; carries no meaning yet.
func _mural(p: Node3D, at: Vector3, rng: RandomNumberGenerator) -> void:
	var paint: Material = m._mat(Color(0.30, 0.46, 0.52))
	ring(p, 0.12, 0.16, paint, at + Vector3(-0.6, 0.15, 0), Vector3(90, 0, 0))
	for k in 3:
		m._mesh(p, m._ball(0.06), paint, at + Vector3(-0.15 + k * 0.25, 0.2, 0))
		box(p, Vector3(0.05, 0.22, 0.03), paint, at + Vector3(-0.15 + k * 0.25, 0.04, 0))
	for k in 4:
		box(p, Vector3(0.22, 0.04, 0.03), paint, at + Vector3(-0.6 + k * 0.32, -0.18, 0), Vector3(0, 0, 20 if k % 2 == 0 else -20))


func astrarium() -> void:
	var u := _centre("astrarium")
	var a := site(u, home, "Astrarium", 0.3)
	var wall: Material = m._mat(Color(0.86, 0.88, 0.95))
	var top: Material = m._mat(Color(0.36, 0.38, 0.66))
	cyl(a, 1.1, 1.4, 4.0, wall, Vector3(0, 2.0, 0))
	cyl(a, 1.25, 1.25, 0.3, top, Vector3(0, 4.1, 0))
	m._mesh(a, m._ball(1.1, 1.0), top, Vector3(0, 4.3, 0))
	cyl(a, 0.15, 0.22, 1.8, wall, Vector3(0, 4.9, -0.6), Vector3(-55, 0, 0))
	# a sundial and an armillary of three rings beside the tower
	cyl(a, 0.9, 0.95, 0.12, wall, Vector3(2.6, 0.06, 0))
	box(a, Vector3(0.05, 0.6, 0.5), top, Vector3(2.6, 0.35, 0), Vector3(35, 0, 0))
	for k in 12:
		var ang := TAU * k / 12.0
		box(a, Vector3(0.04, 0.02, 0.18), top, Vector3(2.6 + cos(ang) * 0.75, 0.13, sin(ang) * 0.75), Vector3(0, -rad_to_deg(ang), 0))
	for k in 3:
		ring(a, 0.62, 0.68, top, Vector3(-2.4, 1.2, 0.4), Vector3(90 * (k % 2), 60 * k, 30 * k))
	cyl(a, 0.05, 0.08, 1.2, top, Vector3(-2.4, 0.6, 0.4))
	label(a, "Astrarium", Vector3(0, 6.4, 0))


func foundry() -> void:
	var u := _centre("foundry")
	var f := site(u, home, "Foundry", 0.0)
	var rust: Material = m._mat(Color(0.66, 0.38, 0.26))
	cyl(f, 0.5, 0.7, 6.0, rust, Vector3(2.0, 3.0, 1.5))
	cyl(f, 0.56, 0.56, 0.3, dark, Vector3(2.0, 6.0, 1.5))
	_gear(f, Vector3(-1.5, 2.2, 1.0), 1.6, rust, Vector3(90, 0, 15))
	_gear(f, Vector3(0.9, 1.4, 1.4), 0.9, dark, Vector3(90, 0, 0))
	for k in 3:
		box(f, Vector3(0.25, 0.25, 4.0), dark, Vector3(-2.5 + k * 0.4, 0.4, -1.0))
	label(f, "Foundry", Vector3(0, 7.0, 0))


func tidal_gardens() -> void:
	var g := region("tidal")
	var rng := RandomNumberGenerator.new()
	rng.seed = 165
	for k in 4:
		var u: Vector3 = terrain.around(deg_to_rad(float(g["a"]) + rng.randf_range(-3.0, 4.0)), deg_to_rad(float(g["b"]) + rng.randf_range(-12.0, 12.0)))
		var s := site(u, home, "TidalGate%d" % k, 0.3)
		for x in [-0.9, 0.9]:
			box(s, Vector3(0.25, 2.0, 0.25), stone, Vector3(x, 0.9, 0))
		box(s, Vector3(2.1, 0.25, 0.3), stone, Vector3(0, 1.95, 0))
		box(s, Vector3(1.55, 1.0, 0.08), roof, Vector3(0, 0.7, 0))
		box(s, Vector3(1.0, 0.12, 1.0), ochre, Vector3(2.0, 0.05, 0.8))   # a floating platform
	label(site(_centre("tidal"), home, "TidalLabel"), "Tidal Gardens", Vector3(0, 3.0, 0))


## Monuments of the Expanse: three obelisks on one line that points at the Astrarium, a pyramid and a cube.
func expanse() -> void:
	var g := region("expanse")
	var c: Vector3 = g["dir"]
	var target := _centre("astrarium")
	for k in 3:
		var u := c.slerp(target, -0.08 + 0.08 * k)
		var o := site(u, target, "Obelisk%d" % k, 0.2)
		cyl(o, 0.0, 0.5, 4.5 - k * 0.6, stone, Vector3(0, 2.2 - k * 0.3, 0))
	var p := site(terrain.around(deg_to_rad(float(g["a"]) + 4.0), deg_to_rad(float(g["b"]) - 9.0)), home, "Pyramid", 0.2)
	m._mesh(p, m._cyl(0.0, 2.4, 2.6), m._mat(Color(0.90, 0.78, 0.56)), Vector3(0, 1.3, 0)).mesh.radial_segments = 4
	var q := site(terrain.around(deg_to_rad(float(g["a"]) - 3.0), deg_to_rad(float(g["b"]) + 10.0)), home, "Cube", 0.2)
	box(q, Vector3(2.0, 2.0, 2.0), m._mat(Color(0.88, 0.74, 0.52)), Vector3(0, 1.0, 0), Vector3(0, 30, 0))
	label(site(c, home, "ExpanseLabel"), "Expanse", Vector3(0, 3.0, 0))


## The Monolith: far out in the Expanse, tall and dark, with one line of glyphs near its top. Its purpose is not shown.
func monolith() -> void:
	var u: Vector3 = terrain.around(deg_to_rad(38.0), deg_to_rad(298.0))
	var mo := site(u, home, "Monolith", 0.3)
	box(mo, Vector3(2.4, 10.0, 0.8), m._mat(Color(0.14, 0.14, 0.18)), Vector3(0, 5.0, 0))
	glyphs.add_row(mo, [12, 2, 12], Vector3(0, 8.6, -0.42), 0.5, glow)
	label(mo, "Monolith", Vector3(0, 11.0, 0))


## The mouth of the Echoing Depths at the foot of the Astrarium's peak. The caves themselves are not built yet.
func depths() -> void:
	var u: Vector3 = terrain.around(deg_to_rad(24.5), deg_to_rad(322.0))
	var d := site(u, home, "DepthsMouth", 0.2)
	var rock: Material = m._mat(Color(0.42, 0.42, 0.52))
	box(d, Vector3(0.7, 2.4, 1.2), rock, Vector3(-1.2, 1.2, 0))
	box(d, Vector3(0.7, 2.4, 1.2), rock, Vector3(1.2, 1.2, 0))
	box(d, Vector3(3.1, 0.7, 1.3), rock, Vector3(0, 2.6, 0))
	box(d, Vector3(1.8, 2.3, 0.1), m._mat(Color(0.05, 0.05, 0.08)), Vector3(0, 1.15, 0.3))
	for k in 3:
		m._mesh(d, m._ball(0.12), glow, Vector3(-0.5 + k * 0.5, 0.3 + 0.2 * (k % 2), -0.3))
	label(d, "Echoing Depths", Vector3(0, 3.4, 0))
