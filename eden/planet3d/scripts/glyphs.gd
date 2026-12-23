extends RefCounted
## EDEN's own script, designed for this project: each glyph is a few straight strokes between the points of a 3 by 3
## grid, with an optional dot. Glyphs are made from a fixed seed so the same glyph always looks the same, and they
## carry no meaning yet (meaning waits for gate G4 in docs/EDEN_E0A.md). Inscriptions are rows of glyphs built as thin
## raised strokes on a surface.

const EDGES := [
	[0, 1], [1, 2], [3, 4], [4, 5], [6, 7], [7, 8],   # horizontal
	[0, 3], [3, 6], [1, 4], [4, 7], [2, 5], [5, 8],   # vertical
	[0, 4], [4, 8], [2, 4], [4, 6],                   # diagonals through the centre
]

var alphabet: Array = []   ## [{"strokes": [[a, b], ...], "dot": point or -1}]


func _init(size: int = 16, seed_value: int = 1206) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_value
	var seen := {}
	while alphabet.size() < size:
		var n := rng.randi_range(2, 4)
		var picks: Array = []
		while picks.size() < n:
			var e: int = rng.randi_range(0, EDGES.size() - 1)
			if not picks.has(e):
				picks.append(e)
		picks.sort()
		var dot := rng.randi_range(0, 8) if rng.randf() < 0.35 else -1
		var key := str(picks) + str(dot)
		if seen.has(key):
			continue
		seen[key] = true
		var strokes: Array = []
		for e in picks:
			strokes.append(EDGES[e])
		alphabet.append({"strokes": strokes, "dot": dot})


static func _pt(i: int, size: float) -> Vector2:
	return Vector2((i % 3) - 1, 1 - (i / 3)) * size * 0.5


## Adds one glyph to `parent` in its local XY plane, centred at `at`, facing +Z.
func add_glyph(parent: Node3D, index: int, at: Vector3, size: float, material: Material) -> void:
	var g: Dictionary = alphabet[index % alphabet.size()]
	var w := size * 0.09
	for s: Array in g["strokes"]:
		var a := _pt(s[0], size)
		var b := _pt(s[1], size)
		var mi := MeshInstance3D.new()
		var box := BoxMesh.new()
		box.size = Vector3(a.distance_to(b) + w, w, w * 0.8)
		mi.mesh = box
		mi.material_override = material
		var mid := (a + b) * 0.5
		mi.position = at + Vector3(mid.x, mid.y, 0)
		mi.rotation.z = (b - a).angle()
		parent.add_child(mi)
	if int(g["dot"]) >= 0:
		var d := _pt(int(g["dot"]), size)
		var mi := MeshInstance3D.new()
		var box := BoxMesh.new()
		box.size = Vector3(w * 1.8, w * 1.8, w * 0.8)
		mi.mesh = box
		mi.material_override = material
		mi.position = at + Vector3(d.x, d.y, 0)
		parent.add_child(mi)


## A row of glyphs (indices) centred at `at` in the parent's XY plane.
func add_row(parent: Node3D, indices: Array, at: Vector3, size: float, material: Material) -> void:
	var step := size * 1.35
	var x0 := -step * (indices.size() - 1) * 0.5
	for k in indices.size():
		add_glyph(parent, int(indices[k]), at + Vector3(x0 + step * k, 0, 0), size, material)
