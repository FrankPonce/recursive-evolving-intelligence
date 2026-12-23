extends Node3D
## Development scene: shows candidate bodies for REI side by side on a patch of the planet's meadow, each scaled to
## 1.6 m, feet on the ground, playing a chosen clip frozen at a chosen time. Models load at run time from absolute
## paths (GLTFDocument), so candidates stay outside the project until one is chosen.
##
##   godot --path planet res://candidates.tscn -- --model=<path>|<label>|<clip>|<time>[|<anim library path>] ... --shot=<png>
## An optional anim library is a second glTF whose AnimationPlayer clips are added to the model's (same skeleton).

const TOON := preload("res://shaders/toon.gdshader")
const SHELL := Color(0.94, 0.92, 0.87)
const JOINT := Color(0.20, 0.21, 0.24)
const VISOR := Color(0.42, 0.98, 0.92)

var shot_path := ""
var specs: Array = []
var frames := 0
var tint_mannequin := true


func _ready() -> void:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--model="): specs.append(a.trim_prefix("--model=").split("|"))
		elif a.begins_with("--shot="): shot_path = a.trim_prefix("--shot=")
		elif a == "--raw": tint_mannequin = false
	if shot_path != "":
		get_window().unfocusable = true
	_stage()
	var spacing := 2.1
	for i in specs.size():
		var x := (i - (specs.size() - 1) * 0.5) * spacing
		_place(specs[i], Vector3(x, 0, 0))
	var cam := Camera3D.new()
	cam.fov = 40.0
	add_child(cam)
	cam.look_at_from_position(Vector3(0.3, 1.5, 3.0 + specs.size() * 1.55), Vector3(0, 0.9, 0), Vector3.UP)
	cam.current = true


func _stage() -> void:
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.70, 0.82, 0.90)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.80, 0.80, 0.74)
	env.ambient_light_energy = 0.6
	env.tonemap_mode = Environment.TONE_MAPPER_LINEAR
	var we := WorldEnvironment.new()
	we.environment = env
	add_child(we)
	var sun := DirectionalLight3D.new()
	sun.light_color = Color(1.0, 0.93, 0.82)
	sun.light_energy = 1.3
	sun.shadow_enabled = true
	sun.rotation_degrees = Vector3(-48, 35, 0)
	add_child(sun)
	var ground := MeshInstance3D.new()
	var cyl := CylinderMesh.new()
	cyl.top_radius = 6.0
	cyl.bottom_radius = 6.0
	cyl.height = 0.1
	cyl.radial_segments = 24
	ground.mesh = cyl
	var m := ShaderMaterial.new()
	m.shader = TOON
	m.set_shader_parameter("albedo", Color(0.62, 0.78, 0.42))
	ground.material_override = m
	ground.position.y = -0.05
	add_child(ground)


func _load(path: String) -> Node:
	var doc := GLTFDocument.new()
	var state := GLTFState.new()
	if doc.append_from_file(path, state) != OK:
		push_error("cannot load " + path)
		return null
	return doc.generate_scene(state)


func _place(spec: PackedStringArray, at: Vector3) -> void:
	var model: Node3D = _load(spec[0])
	if model == null:
		return
	var holder := Node3D.new()
	holder.position = at
	add_child(holder)
	holder.add_child(model)
	var anim: AnimationPlayer = model.find_child("AnimationPlayer", true, false)
	if spec.size() > 4 and spec[4] != "":
		var lib_scene: Node = _load(spec[4])
		var lib_player: AnimationPlayer = lib_scene.find_child("AnimationPlayer", true, false)
		if anim == null:
			anim = AnimationPlayer.new()
			model.add_child(anim)
		# the library's tracks address its own scene root; point the model's player at the model's root
		anim.root_node = anim.get_path_to(model)
		var lib := AnimationLibrary.new()
		for nm in lib_player.get_animation_list():
			lib.add_animation(nm, lib_player.get_animation(nm))
		anim.add_animation_library("ual", lib)
		lib_scene.queue_free()
	if spec[0].contains("FullBody") and tint_mannequin:
		_android(model)
	var clip := spec[2] if spec.size() > 2 else ""
	if anim and clip != "":
		var name := clip
		if not anim.has_animation(name) and anim.has_animation("ual/" + clip):
			name = "ual/" + clip
		if anim.has_animation(name):
			anim.play(name)
			anim.seek(float(spec[3]) if spec.size() > 3 else 0.3, true)
			anim.pause()
	# scale to 1.6 m with feet on the ground, from the posed bounds
	await get_tree().process_frame
	var box := _bounds(model)
	var sk: Skeleton3D = model.find_child("*", true, false) as Skeleton3D
	for c in model.find_children("*", "Skeleton3D", true, false):
		sk = c
	if sk and spec.size() > 5 and spec[5] == "bones":   # skinned meshes with odd bind spaces: use the bones
		var lo := INF
		var hi := -INF
		for i in sk.get_bone_count():
			var y := (sk.global_transform * sk.get_bone_global_pose(i).origin).y - model.global_position.y
			lo = minf(lo, y)
			hi = maxf(hi, y)
		box = AABB(Vector3(0, lo, 0), Vector3(0, (hi - lo) * 1.06, 0))
	var s := 1.6 / maxf(box.size.y, 1e-6)
	model.scale = Vector3.ONE * s
	model.position.y = -box.position.y * s
	var label := Label3D.new()
	label.text = spec[1] if spec.size() > 1 else spec[0].get_file()
	label.font_size = 32
	label.pixel_size = 0.0035
	label.width = 520.0
	label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	label.outline_size = 8
	label.position = Vector3(0, 1.85, 0)
	holder.add_child(label)


## The mannequin as an android: face, eyes and brows hidden; ivory shell, graphite hands and feet are not separable
## on this mesh, so the whole body is ivory with the toon light.
func _android(n: Node) -> void:
	if n is MeshInstance3D:
		var mi := n as MeshInstance3D
		var nm := String(mi.name).to_lower()
		if nm.contains("eye") or nm.contains("brow") or nm.begins_with("face"):
			mi.visible = false
		else:
			var m := ShaderMaterial.new()
			m.shader = TOON
			m.set_shader_parameter("albedo", SHELL)
			m.set_shader_parameter("rim", 0.25)
			for s in mi.mesh.get_surface_count():
				mi.set_surface_override_material(s, m)
	for c in n.get_children():
		_android(c)


func _bounds(n: Node) -> AABB:
	var out := AABB()
	var first := true
	for mi in n.find_children("*", "MeshInstance3D", true, false):
		if not (mi as MeshInstance3D).visible:
			continue
		var m3 := mi as MeshInstance3D
		var xf := m3.global_transform
		var sk := m3.get_node_or_null(m3.skeleton) as Skeleton3D if m3.skin != null else null
		if sk:   # a skinned mesh's vertices are in the skeleton's space
			xf = sk.global_transform
		var b: AABB = xf * m3.get_aabb()
		b.position -= (n as Node3D).global_position
		out = b if first else out.merge(b)
		first = false
	return out


func _process(_delta: float) -> void:
	frames += 1
	if shot_path != "" and frames == 30:
		await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_png(shot_path)
		get_tree().quit()
