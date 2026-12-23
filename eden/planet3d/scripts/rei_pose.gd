extends SkeletonModifier3D
## Reach and push poses for REI's body, applied after the animation player. `weight` 0 leaves the clip untouched.
## Set only by rei_body.gd while a recorded act or event is shown.
## Each upper arm is aimed: its direction (shoulder to elbow) turns towards the body's forward direction, a little
## below shoulder height for a reach and level for a push. Aiming avoids guessing the rig's local bone axes.

var kind := ""
var weight := 0.0
var body: Node3D               ## REI's body node; its -Z is forward

const REACH := ["RightArm"]
const PUSH := ["RightArm", "LeftArm"]


func _process_modification() -> void:
	if weight <= 0.0 or kind == "" or body == null:
		return
	var sk := get_skeleton()
	var to_skel := sk.global_transform.basis.inverse()
	var fwd := (to_skel * -body.global_transform.basis.z).normalized()
	var down := (to_skel * -body.global_transform.basis.y).normalized()
	var target := (fwd + down * (0.35 if kind == "reach" else 0.1)).normalized()
	for name in (REACH if kind == "reach" else PUSH):
		var b := sk.find_bone(name)
		var c := sk.find_bone(name.replace("Arm", "ForeArm"))
		if b < 0 or c < 0:
			continue
		var gb := sk.get_bone_global_pose(b)
		var gc := sk.get_bone_global_pose(c)
		var cur := (gc.origin - gb.origin).normalized()
		var want := cur.slerp(target, weight).normalized()
		var r := Quaternion(cur, want)
		var parent := sk.get_bone_parent(b)
		var pb := sk.get_bone_global_pose(parent).basis.orthonormalized() if parent >= 0 else Basis.IDENTITY
		var new_global := Basis(r) * gb.basis.orthonormalized()
		sk.set_bone_pose_rotation(b, (pb.inverse() * new_global).get_rotation_quaternion())
