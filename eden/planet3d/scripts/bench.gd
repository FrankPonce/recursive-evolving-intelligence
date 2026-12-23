extends SceneTree
## Gate G3 benchmark, one headless world per process (docs/EDEN_E0A.md section 9). Driven by tools/eden_planet_g3.py.
##
##   godot --headless --fixed-fps 60 --path planet -s res://scripts/bench.gd -- --run=<file> --mode=a|b --out=<json>
##
## mode a: the body replays the journal's moved events (kinematic, no physics outcome involved).
## mode b: the same, with rigid crates under point gravity that the body pushes; their motion is the physics engine's.
## The output holds the logical events with their physics ticks, the final transforms and their sha256.

const Sim := preload("res://scripts/sim.gd")

var sim: Node3D
var out_path := ""
var mode := "a"
var started_usec := 0


func _initialize() -> void:
	var run_path := "res://data/run.json"
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--run="): run_path = a.trim_prefix("--run=")
		elif a.begins_with("--out="): out_path = a.trim_prefix("--out=")
		elif a.begins_with("--mode="): mode = a.trim_prefix("--mode=")
	var run := Sim.load_run(run_path)
	if run.is_empty():
		push_error("bench: no run at " + run_path)
		quit(2)
		return
	started_usec = Time.get_ticks_usec()
	sim = Sim.new()
	sim.settle_ticks = 180 if mode == "b" else 0
	sim.setup(run, mode == "b")
	root.add_child(sim)
	if sim.done:
		_finish()
	else:
		sim.finished.connect(_finish)


func _finish() -> void:
	var r: Dictionary = sim.result()
	r["mode"] = mode
	r["moves"] = sim.moves.size()
	r["replay_ms_in_engine"] = (Time.get_ticks_usec() - started_usec) / 1000.0
	r["static_memory_peak_bytes"] = OS.get_static_memory_peak_usage()
	r["static_memory_bytes"] = OS.get_static_memory_usage()
	r["godot"] = Engine.get_version_info()["string"]
	r["physics_engine"] = str(ProjectSettings.get_setting("physics/3d/physics_engine"))
	r["physics_ticks_per_second"] = Engine.physics_ticks_per_second
	var f := FileAccess.open(out_path, FileAccess.WRITE)
	if f == null:
		push_error("bench: cannot write " + out_path)
		quit(3)
		return
	f.store_string(JSON.stringify(r, " "))
	f.close()
	quit(0)
