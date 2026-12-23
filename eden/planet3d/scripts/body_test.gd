extends "res://scripts/candidates.gd"
## Development scene: REI's body (rei_body.gd) in several states side by side, to check scale, feet, facing and the
## reach and push poses.   godot --path planet res://body_test.tscn -- --case=<label>|<speed>|<act>|<progress>|<stand t>|<axis xyz>|<sign> ... --shot=<png>

const Body := preload("res://scripts/rei_body.gd")


func _ready() -> void:
	var cases: Array = []
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--case="): cases.append(a.trim_prefix("--case=").split("|"))
		elif a.begins_with("--shot="): shot_path = a.trim_prefix("--shot=")
	if shot_path != "":
		get_window().unfocusable = true
	_stage()
	for i in cases.size():
		var c: PackedStringArray = cases[i]
		var b := Body.new()
		add_child(b)
		b.position = Vector3((i - (cases.size() - 1) * 0.5) * 1.5, 0, 0)
		b.rotation.y = PI * 0.15
		b.build(null, 1.6)
		if c.size() > 4 and c[4] != "":
			b.anim.play("walk")
			b.anim.seek(float(c[4]), true)
			b.anim.pause()
		b.drive(float(c[1]), c[2], float(c[3]))
		if c.size() > 4 and c[4] != "":
			b.anim.seek(float(c[4]), true)
		var pole := MeshInstance3D.new()   # a 1.6 m reference pole
		var pm := BoxMesh.new()
		pm.size = Vector3(0.03, 1.6, 0.03)
		pole.mesh = pm
		pole.position = b.position + Vector3(0.55, 0.8, 0)
		add_child(pole)
		var l := Label3D.new()
		l.text = c[0]
		l.font_size = 30
		l.pixel_size = 0.0035
		l.outline_size = 8
		l.position = b.position + Vector3(0, 1.9, 0)
		add_child(l)
	var cam := Camera3D.new()
	cam.fov = 40.0
	add_child(cam)
	cam.look_at_from_position(Vector3(2.4, 1.3, -(2.2 + cases.size() * 1.25)), Vector3(0, 0.85, 0), Vector3.UP)   # in front: bodies face -Z
	cam.current = true
