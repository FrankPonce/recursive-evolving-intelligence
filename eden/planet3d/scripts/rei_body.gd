extends Node3D
## REI's visible body: the Grab3D "Robot" (rigged, CC0; see THIRD_PARTY.md), chosen by Frank on 2026-12-06. Scaled to
## the body height of the scene (1.6 m in the core), feet on the ground, facing -Z like the bodies it stands on.
##
## Driven only by recorded state:
## - walk or run from the body's measured speed; at rest the walk clip is held at a standing frame (the model has no
##   idle clip, and its rest pose is an A-pose);
## - reach (one arm forward) or push (both arms forward, a lean) only while a viewer shows a recorded act or event.
##   The model has no such clips, so these are poses written here (`rei_pose.gd`), blended on top of the clip.

const MODEL := "res://assets/rei/robot-rigged.glb"
const MODEL_HEIGHT := 1.5      ## the mesh's own height (metres, feet at 0)
const WALK_SPEED := 1.25       ## body heights per second at which the walk clip runs at speed scale 1 ... tuned by eye
const RUN_FROM := 1.6          ## body heights per second above which the run clip plays
const STAND_TIME := 0.0        ## the walk clip's frame used for standing

var height := 1.6
var model: Node3D
var anim: AnimationPlayer
var pose: Node
var clip := ""


func build(_toon: Shader = null, body_height: float = 1.6) -> void:
	height = body_height
	model = (load(MODEL) as PackedScene).instantiate()
	add_child(model)
	var s := height / MODEL_HEIGHT
	model.transform = Transform3D(Basis(Vector3.UP, PI).scaled(Vector3.ONE * s), Vector3.ZERO)   # the model faces +Z; bodies face -Z
	anim = model.find_child("AnimationPlayer", true, false)
	for nm in ["walk", "run"]:
		anim.get_animation(nm).loop_mode = Animation.LOOP_LINEAR
	var sk: Skeleton3D = model.find_child("Skeleton3D", true, false)
	pose = load("res://scripts/rei_pose.gd").new()
	pose.name = "Pose"
	pose.body = self
	sk.add_child(pose)
	_stand()


func _stand() -> void:
	clip = "stand"
	anim.play("walk")
	anim.seek(STAND_TIME, true)
	anim.pause()


func _play(name: String, speed: float) -> void:
	if clip != name:
		clip = name
		anim.play(name, 0.2)
	anim.speed_scale = speed


## Called every frame with the measured speed (scene units per second) and the recorded act being shown, if any.
func drive(measured: float, acting: String, act_progress: float) -> void:
	var speed := measured / height
	if acting != "" or speed <= 0.05:
		if clip != "stand":
			_stand()
	elif speed > RUN_FROM:
		_play("run", clampf(speed / (RUN_FROM * 1.5), 0.6, 2.2))
	else:
		_play("walk", clampf(speed / WALK_SPEED * 1.0, 0.4, 2.0))
	pose.kind = acting
	pose.weight = sin(clampf(act_progress, 0.0, 1.0) * PI) if acting != "" else 0.0
