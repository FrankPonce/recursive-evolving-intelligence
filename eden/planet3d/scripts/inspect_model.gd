extends SceneTree
## Development helper: prints the nodes, materials, skeleton bones and animations of a model.
##   godot --headless --path planet -s res://scripts/inspect_model.gd -- res://assets/robot/RobotExpressive.glb


func _initialize() -> void:
	var path := OS.get_cmdline_user_args()[0]
	var n: Node = (load(path) as PackedScene).instantiate()
	root.add_child(n)
	_walk(n, 0)
	quit(0)


func _walk(n: Node, depth: int) -> void:
	var line := "  ".repeat(depth) + n.name + " (" + n.get_class() + ")"
	if n is MeshInstance3D:
		var mi := n as MeshInstance3D
		var mats := []
		for s in mi.mesh.get_surface_count():
			var m := mi.get_active_material(s)
			mats.append("%s:%s" % [m.resource_name if m else "none", (m as BaseMaterial3D).albedo_color.to_html() if m is BaseMaterial3D else "-"])
		line += " surfaces=" + str(mats) + " aabb=" + str(mi.get_aabb())
	if n is Skeleton3D:
		var sk := n as Skeleton3D
		var names := []
		for b in sk.get_bone_count():
			names.append(sk.get_bone_name(b))
		line += " bones=" + str(names)
	if n is AnimationPlayer:
		var ap := n as AnimationPlayer
		var anims := []
		for a in ap.get_animation_list():
			anims.append("%s(%.2fs)" % [a, ap.get_animation(a).length])
		line += " animations=" + str(anims)
	print(line)
	for c in n.get_children():
		_walk(c, depth + 1)
