extends RefCounted
## The planet's landscape for the visible scene: a continuous low-poly surface with regions, a stream, paths and
## water. Deterministic (fixed seeds), decoration only: nothing here comes from the run except where the stations
## stand, and nothing here changes what the body does. The ring of stations sits on a flat garden at radius R, so the
## replay core (sim.gd), which walks on the bare sphere, stays exact.
##
## Directions are unit vectors. `around(a, b)` gives the direction at angular distance a (radians) from home on
## bearing b (radians). Regions are designed for EDEN (docs/EDEN_WORLD.md sections 6 and 8): each has one dominant
## colour; none copies another game's layout.

const Sim := preload("res://scripts/sim.gd")

var R: float
var home: Vector3
var tb: Basis
var noise := FastNoiseLite.new()

const GARDEN_FLAT := 0.150    ## radians of flat garden around home (stations are at about 0.105)
const GARDEN_BLEND := 0.050
const STREAM_A := 0.183       ## the stream's distance from home (radians)
const STREAM_HALF := 0.016    ## half width of the water channel
const STREAM_BANK := 0.030
const PATH_HALF := 0.0035     ## half width of a path (about 0.2 units)

const COL_GARDEN := Color(0.60, 0.76, 0.56)
const COL_PATH := Color(0.88, 0.83, 0.68)
const COL_BED := Color(0.42, 0.56, 0.58)
const COL_WILD := Color(0.55, 0.70, 0.50)

## name, angle from home (deg), bearing (deg), radius (deg), height, shape, ground colour, accent colour
var regions := [
	{"name": "grove", "a": 17.0, "b": 30.0, "r": 9.0, "h": 1.2, "shape": "hill", "col": Color(0.46, 0.64, 0.42), "accent": Color(0.24, 0.50, 0.36)},
	{"name": "foundry", "a": 21.0, "b": 95.0, "r": 7.5, "h": -3.0, "shape": "pit", "col": Color(0.80, 0.58, 0.38), "accent": Color(0.72, 0.42, 0.28)},
	{"name": "atelier", "a": 13.6, "b": 128.0, "r": 3.4, "h": 0.25, "shape": "flat", "col": Color(0.86, 0.82, 0.70), "accent": Color(0.84, 0.66, 0.44)},
	{"name": "tidal", "a": 17.0, "b": 165.0, "r": 8.0, "h": -0.7, "shape": "flat", "col": Color(0.38, 0.64, 0.62), "accent": Color(0.30, 0.55, 0.48)},
	{"name": "silent_city", "a": 17.0, "b": 215.0, "r": 6.0, "h": 1.2, "shape": "mound", "col": Color(0.84, 0.58, 0.46), "accent": Color(0.93, 0.85, 0.74)},
	{"name": "chamber", "a": 13.6, "b": 252.0, "r": 3.2, "h": 0.25, "shape": "flat", "col": Color(0.80, 0.80, 0.84), "accent": Color(0.80, 0.80, 0.84)},
	{"name": "expanse", "a": 29.0, "b": 292.0, "r": 11.0, "h": 0.5, "shape": "dunes", "col": Color(0.92, 0.82, 0.60), "accent": Color(0.86, 0.70, 0.48)},
	{"name": "astrarium", "a": 31.0, "b": 345.0, "r": 7.0, "h": 15.0, "shape": "peak", "col": Color(0.40, 0.42, 0.68), "accent": Color(0.86, 0.88, 0.95)},
]
var stream_pts: Array = []    ## polyline of unit directions
var paths: Array = []         ## [[p, q], ...] arcs


func _init(radius: float, home_dir: Vector3, station_dirs: Array) -> void:
	R = radius
	home = home_dir
	tb = Sim.surface_basis(home, Vector3.UP)
	noise.seed = 20261206
	noise.frequency = 1.0
	noise.fractal_octaves = 3
	for g: Dictionary in regions:
		g["dir"] = around(deg_to_rad(g["a"]), deg_to_rad(g["b"]))
	# stream: falls from the foot of the cliffs, bends round the garden, ends in the marsh
	var cl: float = deg_to_rad(285.0)
	var ma: float = deg_to_rad(160.0)
	for k in 9:
		stream_pts.append(around(lerpf(deg_to_rad(19.0), STREAM_A, k / 8.0), cl))
	for k in range(1, 41):
		stream_pts.append(around(STREAM_A, lerpf(cl, ma, k / 40.0)))
	for k in range(1, 9):
		stream_pts.append(around(lerpf(STREAM_A, deg_to_rad(15.0), k / 8.0), ma))
	# paths: home to every station, round the ring of stations, and out to every region
	for s: Vector3 in station_dirs:
		paths.append([home, s])
	for j in station_dirs.size():
		paths.append([station_dirs[j], station_dirs[(j + 1) % station_dirs.size()]])
	for g: Dictionary in regions:
		var edge: Vector3 = around(deg_to_rad(g["a"] - g["r"] * 0.55), deg_to_rad(g["b"]))
		paths.append([home, edge])


func around(a: float, b: float) -> Vector3:
	return (home * cos(a) + (tb.x * cos(b) + tb.z * sin(b)) * sin(a)).normalized()


## Angular distance from u to the great-circle arc p-q.
static func arc_dist(u: Vector3, p: Vector3, q: Vector3) -> float:
	var n := p.cross(q)
	if n.length() < 1e-9:
		return u.angle_to(p)
	n = n.normalized()
	var proj := (u - n * u.dot(n))
	if proj.length() < 1e-9:
		return minf(u.angle_to(p), u.angle_to(q))
	proj = proj.normalized()
	var span := p.angle_to(q)
	if proj.angle_to(p) <= span + 1e-6 and proj.angle_to(q) <= span + 1e-6:
		return u.angle_to(proj)
	return minf(u.angle_to(p), u.angle_to(q))


func stream_dist(u: Vector3) -> float:
	var d := 10.0
	for k in stream_pts.size() - 1:
		if u.dot(stream_pts[k]) < 0.9:   # cheap reject: more than about 25 degrees away
			continue
		d = minf(d, arc_dist(u, stream_pts[k], stream_pts[k + 1]))
	return d


func path_dist(u: Vector3) -> float:
	var d := 10.0
	for pq: Array in paths:
		d = minf(d, arc_dist(u, pq[0], pq[1]))
	return d


## Height above radius R and the ground colour at direction u.
func sample(u: Vector3) -> Array:
	var from_home := u.angle_to(home)
	var h := 0.0
	var col := COL_WILD
	# rolling wild land everywhere
	h += 0.55 + noise.get_noise_3dv(u * 6.0) * 1.3 + noise.get_noise_3dv(u * 17.0) * 0.35
	# regions
	var best := 0.0
	for g: Dictionary in regions:
		var d: float = rad_to_deg(u.angle_to(g["dir"])) / g["r"]
		if d > 1.6:
			continue
		var w: float
		match String(g["shape"]):
			"mesa": w = 1.0 - smoothstep(0.80, 0.92, d)
			"pit": w = 1.0 - smoothstep(0.35, 0.95, d)
			"peak": w = pow(maxf(0.0, 1.0 - d), 1.6)
			"flat": w = 1.0 - smoothstep(0.6, 1.0, d)
			"dunes": w = (1.0 - smoothstep(0.7, 1.0, d)) * (0.6 + 0.8 * absf(sin(u.dot(g["dir"].cross(home).normalized()) * 90.0)))
			_: w = 1.0 - smoothstep(0.0, 1.0, d)
		if String(g["shape"]) == "pit":   # a raised rim, terraces down to a dry floor
			var rim := 1.0 - smoothstep(0.85, 1.05, d)
			var pit := floorf((1.0 - smoothstep(0.15, 0.8, d)) * 4.0) / 4.0
			h += rim * 2.6 + pit * float(g["h"]) * 0.8
		else:
			h += w * float(g["h"])
		var cw := 1.0 - smoothstep(0.85, 1.25, d)
		if cw > best:
			best = cw
			col = COL_WILD.lerp(g["col"], cw)
	# the garden: flat at exactly R where the stations stand
	var gw := 1.0 - smoothstep(GARDEN_FLAT, GARDEN_FLAT + GARDEN_BLEND, from_home)
	h = lerpf(h, 0.0, gw)
	col = col.lerp(COL_GARDEN, gw)
	# stream channel
	var sd := stream_dist(u)
	if sd < STREAM_HALF + STREAM_BANK:
		var cut := 1.0 - smoothstep(STREAM_HALF, STREAM_HALF + STREAM_BANK, sd)
		h = lerpf(h, minf(h, -0.9), cut)
		if sd < STREAM_HALF:
			col = COL_BED
	# paths are separate ribbons (path_mesh): ground facets are too large to paint them
	return [h, col]


func radius_at(u: Vector3) -> float:
	return R + float(sample(u.normalized())[0])


## A flat-shaded icosphere of `level` subdivisions, displaced and coloured per face.
func build_mesh(level: int) -> ArrayMesh:
	var t := (1.0 + sqrt(5.0)) / 2.0
	var verts: Array[Vector3] = []
	for v in [Vector3(-1, t, 0), Vector3(1, t, 0), Vector3(-1, -t, 0), Vector3(1, -t, 0), Vector3(0, -1, t), Vector3(0, 1, t),
			Vector3(0, -1, -t), Vector3(0, 1, -t), Vector3(t, 0, -1), Vector3(t, 0, 1), Vector3(-t, 0, -1), Vector3(-t, 0, 1)]:
		verts.append((v as Vector3).normalized())
	var faces := PackedInt32Array([0, 11, 5, 0, 5, 1, 0, 1, 7, 0, 7, 10, 0, 10, 11, 1, 5, 9, 5, 11, 4, 11, 10, 2, 10, 7, 6, 7, 1, 8,
		3, 9, 4, 3, 4, 2, 3, 2, 6, 3, 6, 8, 3, 8, 9, 4, 9, 5, 2, 4, 11, 6, 2, 10, 8, 6, 7, 9, 8, 1])
	for _l in level:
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
	var cols := PackedColorArray()
	pos.resize(verts.size())
	cols.resize(verts.size())
	for i in verts.size():
		var s := sample(verts[i])
		pos[i] = verts[i] * (R + float(s[0]))
		cols[i] = s[1]
	var out_v := PackedVector3Array()
	var out_n := PackedVector3Array()
	var out_c := PackedColorArray()
	out_v.resize(faces.size())
	out_n.resize(faces.size())
	out_c.resize(faces.size())
	for i in range(0, faces.size(), 3):
		var p0 := pos[faces[i]]
		var p1 := pos[faces[i + 1]]
		var p2 := pos[faces[i + 2]]
		var n := (p1 - p0).cross(p2 - p0).normalized()
		if n.dot(p0) < 0.0:
			n = -n
		var c0 := cols[faces[i]]
		var c1 := cols[faces[i + 1]]
		var c2 := cols[faces[i + 2]]
		# one colour per face: the majority of its corners, so paths and banks keep clean edges
		var c := c0 if (c0.is_equal_approx(c1) or c0.is_equal_approx(c2)) else (c1 if c1.is_equal_approx(c2) else (c0 + c1 + c2) / 3.0)
		var jitter := 1.0 + (fposmod(sin(float(i) * 12.9898) * 43758.5453, 1.0) - 0.5) * 0.05
		c = Color(c.r * jitter, c.g * jitter, c.b * jitter)
		# Godot's front faces are clockwise seen from outside
		out_v[i] = p0
		out_v[i + 1] = p2
		out_v[i + 2] = p1
		for k in 3:
			out_n[i + k] = n
			out_c[i + k] = c
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = out_v
	arrays[Mesh.ARRAY_NORMAL] = out_n
	arrays[Mesh.ARRAY_COLOR] = out_c
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return mesh


## Paths as flat ribbons lying on the ground, one per arc; they stop at the stream (bridges cross it).
func path_mesh() -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	st.set_color(COL_PATH)
	var half := PATH_HALF * R
	for pq: Array in paths:
		var p: Vector3 = pq[0]
		var q: Vector3 = pq[1]
		var n := maxi(2, int(p.angle_to(q) * R / 0.5))
		for k in n:
			var u0 := p.slerp(q, float(k) / n)
			var u1 := p.slerp(q, float(k + 1) / n)
			var um := (u0 + u1).normalized()
			if stream_dist(um) < STREAM_HALF + 0.004:
				continue
			var side := (u1 - u0).cross(um).normalized() * half
			var a0 := u0 * (radius_at(u0) + 0.04)
			var a1 := u1 * (radius_at(u1) + 0.04)
			st.set_normal(um)
			for v in [a0 - side, a1 - side, a1 + side, a0 - side, a1 + side, a0 + side]:
				st.add_vertex(v)
	return st.commit()


static func _mid(verts: Array[Vector3], cache: Dictionary, a: int, b: int) -> int:
	var key := (mini(a, b) << 20) | maxi(a, b)
	if cache.has(key):
		return cache[key]
	verts.append((verts[a] + verts[b]).normalized())
	cache[key] = verts.size() - 1
	return verts.size() - 1
