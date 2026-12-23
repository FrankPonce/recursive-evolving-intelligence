extends Node3D
## The replay core, shared by the visible scene (main.gd) and the headless G3 benchmark (bench.gd).
##
## It moves one body between the places of an exported run, in the order of the journal's `moved` events and in no
## other way. Walking is a taught motor primitive: a fixed angle per physics tick along the great circle to the
## destination, then a fixed pause. The journal fixes the order of arrivals; the pace is the viewer's and means
## nothing. With an empty journal the body never moves.
##
## `pushables` exists for part (b) of the benchmark only. It adds rigid crates under point gravity that the body
## pushes. The visible scene never enables it, because what the crates do is not in the journal.

signal arrived(move_index: int, place_id: String, tick: int)
signal acted(act: Dictionary, tick: int)
signal finished

const RADIUS := 60.0          ## planet radius in scene units (30 until 2026-12-06)
const STEP_ANGLE := 0.0003    ## radians walked per physics tick (about 1.1 units per second at 60 ticks per second)
const DWELL_TICKS := 45       ## ticks the body waits at a place before the next journal move
const CRATE_COUNT := 6
const ACT_TICKS := 36          ## ticks one recorded act (reach or push) is shown
const ACT_GAP := 8
const CRATE_SIZE := 0.5
const CRATE_MOVED_AT := 0.3   ## displacement that counts as the logical event "crate moved"
const CHECKPOINT_EVERY := 120

var run: Dictionary = {}
var moves: Array = []
var acts: Array = []
var timeline: Array = []       ## moves and acts in journal order: [["move"|"act", index], ...]
var dirs: Dictionary = {}     ## place id -> unit Vector3
var pushables := false
var settle_ticks := 0         ## extra ticks after the last arrival before `finished`
var steps_per_tick := 1       ## visible scene only; forced to 1 with pushables
var paused := false

var body: AnimatableBody3D
var crates: Array = []
var crate_start: Array = []
var crate_moved: Array = []

var u := Vector3.RIGHT        ## body position on the unit sphere
var heading := Vector3.BACK   ## unit tangent the body faces
var at := ""
var tick := 0
var move_index := 0
var ti := 0                    ## position in the timeline
var act_index := 0
var acting := ""               ## "reach" or "push" while a recorded act is shown, else ""
var act_left := 0
var dwell := 0
var walking := false
var done := false
var settle_left := 0
var events: Array = []        ## logical events: arrivals, and crate_moved in part (b)
var checkpoints: Array = []   ## [tick, transform hash] every CHECKPOINT_EVERY ticks, to locate a first divergence


static func load_run(path: String) -> Dictionary:
	if not FileAccess.file_exists(path):
		return {}
	var parsed: Variant = JSON.parse_string(FileAccess.get_file_as_string(path))
	if typeof(parsed) != TYPE_DICTIONARY:
		return {}
	return parsed


static func latlon_dir(lat_deg: float, lon_deg: float) -> Vector3:
	var lat := deg_to_rad(lat_deg)
	var lon := deg_to_rad(lon_deg)
	return Vector3(cos(lat) * cos(lon), sin(lat), cos(lat) * sin(lon)).normalized()


## An orthonormal basis standing on the sphere at `up`, facing `forward` (-Z is forward, as for Godot cameras).
static func surface_basis(up: Vector3, forward: Vector3) -> Basis:
	var f := (forward - up * forward.dot(up))
	if f.length() < 1e-6:
		f = up.cross(Vector3.UP)
		if f.length() < 1e-6:
			f = up.cross(Vector3.RIGHT)
	f = f.normalized()
	return Basis(f.cross(up).normalized(), up, -f)


func setup(run_data: Dictionary, with_pushables: bool = false) -> void:
	run = run_data
	pushables = with_pushables
	moves = run.get("moves", [])
	acts = run.get("acts", [])
	var entries := []
	for k in moves.size():
		entries.append([int(moves[k].get("line", k)), "move", k])
	for k in acts.size():
		entries.append([int(acts[k].get("line", k)), "act", k])
	entries.sort_custom(func(x, y): return x[0] < y[0])
	for e in entries:
		timeline.append([e[1], e[2]])
	for p: Dictionary in run.get("places", []):
		dirs[String(p["id"])] = latlon_dir(float(p["lat"]), float(p["lon"]))
	_build_physics()
	reset()


func _build_physics() -> void:
	var ground := StaticBody3D.new()
	ground.name = "PlanetCollider"
	var gs := CollisionShape3D.new()
	var sphere := SphereShape3D.new()
	sphere.radius = RADIUS
	gs.shape = sphere
	ground.add_child(gs)
	add_child(ground)

	var area := Area3D.new()   # point gravity towards the planet's centre
	area.name = "PointGravity"
	area.gravity_space_override = Area3D.SPACE_OVERRIDE_REPLACE
	area.gravity_point = true
	area.gravity_point_center = Vector3.ZERO
	area.gravity_point_unit_distance = 0.0
	area.gravity = 9.8
	var ashape := CollisionShape3D.new()
	var asphere := SphereShape3D.new()
	asphere.radius = RADIUS * 3.0
	ashape.shape = asphere
	area.add_child(ashape)
	add_child(area)

	body = AnimatableBody3D.new()
	body.name = "Body"
	body.sync_to_physics = false
	var bs := CollisionShape3D.new()
	var capsule := CapsuleShape3D.new()
	capsule.radius = 0.2
	capsule.height = 0.6
	bs.shape = capsule
	bs.position = Vector3(0.0, 0.32, 0.0)
	body.add_child(bs)
	add_child(body)

	if pushables:
		_build_crates()


## Crates sit on the paths of the first journal moves, slightly off the line so that contacts are oblique.
func _build_crates() -> void:
	var from: Vector3 = dirs.get(String(run.get("start", "")), Vector3.RIGHT)
	var n: int = mini(CRATE_COUNT, moves.size())
	for k in n:
		var to: Vector3 = dirs[String(moves[k]["to"])]
		var mid := (from + to).normalized()
		var along := (to - from).normalized()
		var side := mid.cross(along).normalized()
		var offset := 0.12 if k % 2 == 0 else -0.12
		var c := RigidBody3D.new()
		c.name = "Crate%d" % k
		c.mass = 1.0
		var cs := CollisionShape3D.new()
		var box := BoxShape3D.new()
		box.size = Vector3.ONE * CRATE_SIZE
		cs.shape = box
		c.add_child(cs)
		var up := (mid * RADIUS + side * offset).normalized()
		c.transform = Transform3D(surface_basis(up, along), up * (RADIUS + CRATE_SIZE * 0.5 + 0.01))
		add_child(c)
		crates.append(c)
		crate_start.append(c.transform.origin)
		crate_moved.append(false)
		from = to


func reset() -> void:
	at = String(run.get("start", ""))
	u = dirs.get(at, Vector3.RIGHT)
	heading = surface_basis(u, Vector3.UP) * Vector3.FORWARD
	tick = 0
	move_index = 0
	ti = 0
	act_index = 0
	acting = ""
	act_left = 0
	dwell = DWELL_TICKS if not timeline.is_empty() else 0
	walking = false
	done = timeline.is_empty()
	settle_left = settle_ticks
	events.clear()
	checkpoints.clear()
	_apply()


func _physics_process(_delta: float) -> void:
	if paused:
		return
	var n: int = 1 if pushables else steps_per_tick
	for _k in n:
		step()


## One logical tick. Nothing here depends on wall time or on the frame rate.
func step() -> void:
	if done:
		return
	tick += 1
	if pushables:
		_watch_crates()
		if tick % CHECKPOINT_EVERY == 0:
			checkpoints.append([tick, transform_hash()])
	if ti >= timeline.size():
		walking = false
		if settle_left > 0:
			settle_left -= 1
			return
		done = true
		finished.emit()
		return
	if dwell > 0:
		dwell -= 1
		return
	if timeline[ti][0] == "act":
		var act: Dictionary = acts[timeline[ti][1]]
		if acting == "":
			acting = String(act["kind"])
			act_left = ACT_TICKS
			events.append({"event": acting, "act": act_index, "thing": act["thing"], "tick": tick})
			acted.emit(act, tick)
		act_left -= 1
		if act_left <= 0:
			acting = ""
			ti += 1
			act_index += 1
			dwell = ACT_GAP
		_apply()
		return
	var to_id := String(moves[move_index]["to"])
	var target: Vector3 = dirs[to_id]
	var angle := u.angle_to(target)
	if angle <= STEP_ANGLE:
		u = target
		at = to_id
		walking = false
		events.append({"event": "arrived", "move": move_index, "to": to_id, "tick": tick})
		arrived.emit(move_index, to_id, tick)
		move_index += 1
		ti += 1
		dwell = DWELL_TICKS
	else:
		var axis := u.cross(target)
		if axis.length() < 1e-9:
			axis = u.cross(Vector3.UP)
		axis = axis.normalized()
		heading = axis.cross(u).normalized()
		u = u.rotated(axis, STEP_ANGLE).normalized()
		walking = true
	_apply()


func _apply() -> void:
	body.transform = Transform3D(surface_basis(u, heading), u * RADIUS)


func _watch_crates() -> void:
	for k in crates.size():
		if not crate_moved[k] and (crates[k] as RigidBody3D).transform.origin.distance_to(crate_start[k]) > CRATE_MOVED_AT:
			crate_moved[k] = true
			events.append({"event": "crate_moved", "crate": k, "tick": tick})


## sha256 over the exact bytes of the body's and every crate's transform.
func transform_hash() -> String:
	var bytes := var_to_bytes(body.transform)
	for c: RigidBody3D in crates:
		bytes.append_array(var_to_bytes(c.transform))
	var ctx := HashingContext.new()
	ctx.start(HashingContext.HASH_SHA256)
	ctx.update(bytes)
	return ctx.finish().hex_encode()


func result() -> Dictionary:
	var finals: Array = [var_to_str(body.transform)]
	for c: RigidBody3D in crates:
		finals.append(var_to_str(c.transform))
	return {
		"ticks": tick,
		"events": events,
		"events_hash": JSON.stringify(events).sha256_text(),
		"final_transform_hash": transform_hash(),
		"final_transforms": finals,
		"checkpoints": checkpoints,
		"crates": crates.size(),
	}
