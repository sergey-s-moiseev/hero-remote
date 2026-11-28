extends Node3D

const WOOD := Color("#56362a")
const PLANK := Color("#936445")
const IRON := Color("#424b58")
const BRASS := Color("#c99345")
const IVORY := Color("#f5dcaa")
const MOUTH := Color("#341b29")

var lid: Node3D
var opened := false
var wings: Array[Node3D] = []
var animal_body: Node3D
var animal_legs: Array[Node3D] = []
var pet_phase := 0.0
var pet_time := 0.0


func _init(kind: String) -> void:
	match kind:
		"boar":
			_boar()
		"fungus":
			_fungus()
		"sporeling":
			_fungus(Color("#5b7e61"))
		"crawler":
			_crawler()
		"bat":
			_bat()
		"rat":
			_rat()
		"seal_guard":
			_guardian()
		"dwarf_guard":
			_guardian(Color("#695047"), Color("#bb8c4c"))
			scale *= Vector3(1.14, 0.88, 1.14)
		"forge_sentinel":
			_guardian(Color("#433d41"), Color("#d27646"))
			_box(self, Vector3(0, 1.94, 0.05), Vector3(0.58, 0.19, 0.48), IRON)
		"bastion_captain":
			_guardian(Color("#60534f"), Color("#e3a957"))
			_box(self, Vector3(0, 1.92, 0.04), Vector3(0.62, 0.16, 0.48), BRASS)
			_box(self, Vector3(-0.61, 0.89, 0.37), Vector3(0.38, 0.73, 0.12), IRON)
		"furnace_keeper":
			_guardian(Color("#4e3a3a"), Color("#ff8344"))
			_bone(self, Vector3(0.66, 0.07, 0.23), Vector3(0.66, 1.95, 0.23), 0.05, 0.045, IRON)
			_oval(self, Vector3(0.66, 1.97, 0.23), Vector3(0.25, 0.26, 0.25), Color("#ff8344"))
		"fortress_castellan":
			_guardian(Color("#414957"), Color("#b99f69"))
			scale *= Vector3(1.30, 1.14, 1.30)
			_box(self, Vector3(0, 1.91, 0.05), Vector3(0.56, 0.16, 0.46), BRASS)
			for x in [-0.20, 0.0, 0.20]:
				_box(self, Vector3(x, 2.04, 0.20), Vector3(0.09, 0.15, 0.12), BRASS)
		"warden":
			_guardian(Color("#43716c"), Color("#78b4a3"))
			_bone(self, Vector3(0.61, 0.02, 0.28), Vector3(0.61, 2.05, 0.28), 0.052, 0.045, IRON)
			_oval(self, Vector3(0.61, 2.10, 0.28), Vector3(0.19, 0.27, 0.19), Color("#8bddbb"))
		"overseer":
			_guardian(Color("#333341"), Color("#682e60"))
			_box(self, Vector3(0, 1.83, 0.06), Vector3(0.50, 0.14, 0.43), BRASS)
			for x in [-0.18, 0.0, 0.18]:
				_box(self, Vector3(x, 1.97, 0.20), Vector3(0.07, 0.22, 0.09), BRASS)
		_:
			_chest(kind == "mimic")


func open_chest() -> void:
	if opened:
		return
	opened = true
	create_tween().tween_property(lid, "rotation:x", -1.1, 0.35).set_trans(Tween.TRANS_QUAD)


func _chest(mimic: bool) -> void:
	var trunk := Node3D.new()
	add_child(trunk)
	trunk.position.y = 0.23 if mimic else 0.0
	_box(trunk, Vector3(0, 0.13, 0), Vector3(1.10, 0.25, 0.70), WOOD)
	for side in [-1, 1]:
		_box(trunk, Vector3(side * 0.52, 0.28, 0), Vector3(0.08, 0.42, 0.72), WOOD)
		_box(trunk, Vector3(0, 0.28, side * 0.33), Vector3(1.04, 0.42, 0.08), WOOD)
	for height in [0.14, 0.28, 0.42]:
		_box(trunk, Vector3(0, height, 0.38), Vector3(1.06, 0.12, 0.04), PLANK)
	lid = Node3D.new()
	lid.name = "Lid"
	trunk.add_child(lid)
	lid.position = Vector3(0, 0.50, -0.33)
	_box(lid, Vector3(0, 0.04, 0.33), Vector3(1.18, 0.10, 0.81), WOOD)
	_oval(lid, Vector3(0, 0.08, 0.33), Vector3(1.17, 0.38, 0.80), PLANK)
	for x in [-0.43, 0.43]:
		_box(trunk, Vector3(x, 0.25, 0.396), Vector3(0.11, 0.50, 0.032), IRON)
		_rib(lid, Vector3(x, 0.06, 0.33), 0.44, 0.11)
		for height in [0.11, 0.37]:
			_oval(trunk, Vector3(x, height, 0.419), Vector3(0.053, 0.053, 0.027), BRASS)
	_box(lid, Vector3(0, 0.015, 0.748), Vector3(0.16, 0.16, 0.046), BRASS)
	_box(lid, Vector3(0, 0.007, 0.777), Vector3(0.033, 0.07, 0.014), MOUTH)
	if not mimic:
		return
	lid.rotation.x = -0.92
	_oval(trunk, Vector3(0, 0.486, 0.03), Vector3(0.97, 0.08, 0.65), MOUTH)
	_oval(trunk, Vector3(0, 0.49, 0.36), Vector3(0.32, 0.08, 0.52), Color("#9f4860"))
	for index in range(6):
		var x := (index - 2.5) * 0.151
		_bone(trunk, Vector3(x, 0.47, 0.355), Vector3(x, 0.59, 0.376), 0.052, 0.005, IVORY)
		_bone(lid, Vector3(x, 0.024, 0.69), Vector3(x, -0.103, 0.72), 0.054, 0.005, IVORY)
	for side in [-1, 1]:
		var arm := Node3D.new()
		arm.name = "ArmR" if side < 0 else "ArmL"
		trunk.add_child(arm)
		arm.position = Vector3(side * 0.54, 0.31, 0)
		_bone(arm, Vector3.ZERO, Vector3(side * 0.25, -0.15, 0.37), 0.096, 0.062, MOUTH)
		_oval(arm, Vector3(side * 0.25, -0.15, 0.37), Vector3(0.23, 0.12, 0.24), IVORY)
		for z in [-0.23, 0.21]:
			_bone(self, Vector3(side * 0.43, 0.29, z), Vector3(side * 0.58, 0.08, z + 0.11), 0.095, 0.062, MOUTH)
			_oval(self, Vector3(side * 0.59, 0.075, z + 0.14), Vector3(0.24, 0.15, 0.27), PLANK)


func _boar() -> void:
	animal_body = Node3D.new()
	add_child(animal_body)
	_oval(animal_body, Vector3(0, 0.61, -0.17), Vector3(0.88, 0.77, 1.36), WOOD)
	_oval(animal_body, Vector3(0, 0.69, 0.22), Vector3(0.88, 0.80, 0.77), PLANK)
	_oval(animal_body, Vector3(0, 0.56, 0.60), Vector3(0.68, 0.58, 0.69), PLANK)
	_oval(animal_body, Vector3(0, 0.45, 0.91), Vector3(0.48, 0.26, 0.49), WOOD)
	_oval(animal_body, Vector3(0, 0.46, 1.11), Vector3(0.35, 0.22, 0.19), Color("#b47161"))
	for index in range(6):
		var z := 0.47 - index * 0.175
		_bone(animal_body, Vector3(0, 0.91, z), Vector3(0, 1.20 - index * 0.029, z - 0.09),
			0.087, 0.01, MOUTH)
	for side in [-1, 1]:
		_oval(animal_body, Vector3(side * 0.071, 0.485, 1.196), Vector3(0.052, 0.047, 0.025), MOUTH)
		_eye(Vector3(side * 0.212, 0.665, 0.851), 0.12, animal_body)
		_bone(animal_body, Vector3(side * 0.23, 0.76, 0.36), Vector3(side * 0.38, 1.08, 0.26), 0.13, 0.016, PLANK)
		_bone(animal_body, Vector3(side * 0.16, 0.36, 0.97), Vector3(side * 0.27, 0.64, 1.06), 0.055, 0.008, IVORY)
		for z in [-0.54, 0.30]:
			var leg := _leg(Vector3(side * 0.28, 0.48, z))
			_bone(leg, Vector3.ZERO, Vector3(side * 0.04, -0.37, 0), 0.12, 0.07, WOOD)
			_oval(leg, Vector3(side * 0.04, -0.40, 0.05), Vector3(0.18, 0.16, 0.25), MOUTH)


func _fungus(cap := Color("#9c423b")) -> void:
	_oval(self, Vector3(0, 0.61, 0), Vector3(0.70, 1.01, 0.56), Color("#c7a777"))
	_oval(self, Vector3(0, 1.10, 0), Vector3(1.36, 0.27, 1.05), IVORY)
	_oval(self, Vector3(0, 1.27, -0.06), Vector3(1.41, 0.64, 1.10), cap)
	for point in [Vector3(-0.39, 1.40, 0.26), Vector3(0.31, 1.41, 0.29), Vector3(0, 1.555, 0.14),
			Vector3(0.48, 1.46, -0.08), Vector3(-0.27, 1.53, -0.14)]:
		_oval(self, point, Vector3(0.21, 0.09, 0.17), IVORY)
	_oval(self, Vector3(0, 0.59, 0.281), Vector3(0.20, 0.085, 0.036), WOOD)
	for side in [-1, 1]:
		_eye(Vector3(side * 0.116, 0.785, 0.269), 0.15)
		_bone(self, Vector3(side * 0.065, 0.847, 0.316), Vector3(side * 0.194, 0.894, 0.301), 0.025, 0.032, WOOD)
		_oval(self, Vector3(side * 0.19, 0.14, 0.07), Vector3(0.29, 0.28, 0.45), PLANK)
		var arm := Node3D.new()
		arm.name = "ArmR" if side < 0 else "ArmL"
		add_child(arm)
		arm.position = Vector3(side * 0.29, 0.69, 0)
		_bone(arm, Vector3.ZERO, Vector3(side * 0.27, -0.28, 0.09), 0.10, 0.065, PLANK)
		_oval(arm, Vector3(side * 0.27, -0.28, 0.09), Vector3(0.20, 0.18, 0.19), IVORY)


func _bat() -> void:
	var bat := Node3D.new()
	animal_body = bat
	add_child(bat)
	bat.position.y = 0.95
	var plum := Color("#573950")
	_oval(bat, Vector3.ZERO, Vector3(0.40, 0.52, 0.33), MOUTH)
	_oval(bat, Vector3(0, 0.13, 0.16), Vector3(0.40, 0.36, 0.34), plum)
	for side in [-1, 1]:
		var wing := Node3D.new()
		wing.name = "WingR" if side < 0 else "WingL"
		bat.add_child(wing)
		wings.append(wing)
		wing.position.x = side * 0.13
		var membrane := SurfaceTool.new()
		membrane.begin(Mesh.PRIMITIVE_TRIANGLES)
		var edge := [Vector3(side * 0.57, 0.09, 0.07), Vector3(side * 0.98, 0.04, -0.25),
				Vector3(side * 0.58, -0.02, -0.15), Vector3(side * 0.59, -0.05, -0.41),
				Vector3(side * 0.32, -0.05, -0.24), Vector3(side * 0.22, -0.05, -0.43)]
		for index in range(edge.size() - 1):
			membrane.add_vertex(Vector3.ZERO)
			membrane.add_vertex(edge[index])
			membrane.add_vertex(edge[index + 1])
		membrane.generate_normals()
		var surface := _mesh(wing, membrane.commit(), Vector3.ZERO, plum)
		surface.material_override.cull_mode = BaseMaterial3D.CULL_DISABLED
		_bone(wing, Vector3.ZERO, Vector3(side * 0.57, 0.09, 0.07), 0.054, 0.024, MOUTH)
		_bone(wing, Vector3(side * 0.57, 0.09, 0.07), Vector3(side * 0.98, 0.04, -0.25), 0.025, 0.008, MOUTH)
		_bone(bat, Vector3(side * 0.12, 0.22, 0.15), Vector3(side * 0.19, 0.48, 0.12), 0.077, 0.012, plum)
		_oval(bat, Vector3(side * 0.082, 0.17, 0.31), Vector3(0.08, 0.09, 0.035), BRASS)
		_bone(bat, Vector3(side * 0.053, 0.043, 0.313), Vector3(side * 0.056, -0.027, 0.336), 0.025, 0.004, IVORY)


func flap(time: float) -> void:
	var angle := sin(time * 12.0) * 0.65
	wings[0].rotation.z = -angle
	wings[1].rotation.z = angle


func _rat() -> void:
	animal_body = Node3D.new()
	add_child(animal_body)
	var fur := Color("#655a66")
	var flesh := Color("#aa7177")
	_oval(animal_body, Vector3(0, 0.34, -0.18), Vector3(0.59, 0.58, 0.98), fur)
	_oval(animal_body, Vector3(0, 0.33, 0.30), Vector3(0.48, 0.43, 0.64), fur)
	_oval(animal_body, Vector3(0, 0.265, 0.616), Vector3(0.14, 0.11, 0.15), flesh)
	_bone(animal_body, Vector3(0, 0.19, -0.61), Vector3(0.28, 0.074, -1.04), 0.062, 0.043, flesh)
	_bone(animal_body, Vector3(0.28, 0.074, -1.04), Vector3(0.59, 0.10, -1.18), 0.043, 0.011, flesh)
	for side in [-1, 1]:
		_oval(animal_body, Vector3(side * 0.192, 0.55, 0.14), Vector3(0.19, 0.23, 0.105), flesh)
		_eye(Vector3(side * 0.149, 0.44, 0.494), 0.083, animal_body)
		_box(animal_body, Vector3(side * 0.042, 0.211, 0.61), Vector3(0.069, 0.10, 0.056), IVORY)
		for z in [-0.37, 0.28]:
			var leg := _leg(Vector3(side * 0.213, 0.25, z))
			_oval(leg, Vector3(0, -0.17, 0), Vector3(0.19, 0.16, 0.32), fur)


func _leg(at: Vector3) -> Node3D:
	var leg := Node3D.new()
	animal_body.add_child(leg)
	leg.position = at
	animal_legs.append(leg)
	return leg


func animate_pet(delta: float, distance: float, speed: float, lunge: float) -> void:
	if animal_body == null:
		return
	pet_time += delta
	pet_phase = fposmod(pet_phase + distance * 10.0, TAU)
	var stride := smoothstep(0.08, 1.25, speed)
	if not wings.is_empty():
		flap(pet_time * (1.0 + 0.2 * stride))
		animal_body.position.y = sin(pet_time * 8.0) * 0.09 + 0.11 * stride + lunge * 0.13
		animal_body.rotation.x = -0.25 * lunge
		return
	for index in range(animal_legs.size()):
		var opposite := -1 if index in [1, 2] else 1
		animal_legs[index].rotation.x = sin(pet_phase) * opposite * stride * 0.59
	animal_body.position.y = absf(sin(pet_phase)) * stride * 0.09 + sin(pet_time * 4.0) * 0.018 + lunge * 0.10
	animal_body.rotation.x = 0.06 * sin(pet_time * 2.0) * (1.0 - stride) - lunge * 0.23


func _crawler() -> void:
	var shell := Color("#484359")
	_oval(self, Vector3(0, 0.37, -0.22), Vector3(0.74, 0.55, 0.92), shell)
	_oval(self, Vector3(0, 0.30, 0.25), Vector3(0.52, 0.38, 0.55), IRON)
	for side in [-1, 1]:
		_eye(Vector3(side * 0.15, 0.41, 0.47), 0.10)
		for index in range(4):
			var z := 0.29 - index * 0.21
			var joint := Vector3(side * 0.56, 0.44, z - 0.06)
			_bone(self, Vector3(side * 0.19, 0.31, z), joint, 0.055, 0.041, shell)
			_bone(self, joint, Vector3(side * 0.79, 0.03, z + 0.14), 0.041, 0.018, shell)


func _guardian(stone := Color("#646c75"), wax := Color("#ac4e43")) -> void:
	var chalk := Color("#8e9399")
	_box(self, Vector3(0, 0.97, 0), Vector3(0.69, 0.64, 0.45), stone)
	_box(self, Vector3(0, 1.52, 0.065), Vector3(0.47, 0.43, 0.39), chalk)
	_oval(self, Vector3(0, 0.98, 0.25), Vector3(0.32, 0.38, 0.14), wax)
	_box(self, Vector3(0, 0.99, 0.324), Vector3(0.16, 0.045, 0.019), IVORY)
	for side in [-1, 1]:
		_box(self, Vector3(side * 0.097, 1.54, 0.267), Vector3(0.09, 0.064, 0.031), BRASS)
		_box(self, Vector3(side * 0.19, 0.30, 0.06), Vector3(0.28, 0.61, 0.45), stone)
		_box(self, Vector3(side * 0.19, 0.09, 0.23), Vector3(0.31, 0.18, 0.57), chalk)
		var arm := Node3D.new()
		arm.name = "ArmR" if side < 0 else "ArmL"
		add_child(arm)
		arm.position = Vector3(side * 0.45, 1.14, 0)
		_box(arm, Vector3(0, -0.19, 0), Vector3(0.28, 0.52, 0.35), chalk)
		_box(arm, Vector3(0, -0.45, 0.08), Vector3(0.32, 0.24, 0.35), stone)


func _eye(at: Vector3, diameter: float, parent: Node3D = null) -> void:
	_oval(self if parent == null else parent, at, Vector3(diameter, diameter, 0.07), IVORY)
	_oval(self if parent == null else parent, at + Vector3(0, 0.003, 0.035), Vector3(diameter * 0.45, diameter * 0.67, 0.03), MOUTH)


func _rib(parent: Node3D, at: Vector3, radius: float, width: float) -> void:
	var strap := CylinderMesh.new()
	strap.top_radius = radius
	strap.bottom_radius = radius
	strap.height = width
	strap.radial_segments = 16
	var node := _mesh(parent, strap, at, IRON)
	node.rotation.z = PI / 2.0
	node.scale.x = 0.57


func _box(parent: Node3D, at: Vector3, size: Vector3, color: Color) -> void:
	var box := BoxMesh.new()
	box.size = size
	_mesh(parent, box, at, color)


func _oval(parent: Node3D, at: Vector3, size: Vector3, color: Color) -> void:
	var sphere := SphereMesh.new()
	sphere.radial_segments = 12
	sphere.rings = 6
	_mesh(parent, sphere, at, color).scale = size


func _bone(parent: Node3D, a: Vector3, b: Vector3, base: float, tip: float, color: Color) -> void:
	var cylinder := CylinderMesh.new()
	cylinder.radial_segments = 8
	cylinder.bottom_radius = base
	cylinder.top_radius = tip
	cylinder.height = a.distance_to(b)
	var node := _mesh(parent, cylinder, (a + b) * 0.5, color)
	node.quaternion = Quaternion(Vector3.UP, (b - a).normalized())


func _mesh(parent: Node3D, mesh: Mesh, at: Vector3, color: Color) -> MeshInstance3D:
	var part := MeshInstance3D.new()
	var material := StandardMaterial3D.new()
	material.albedo_color = color
	part.mesh = mesh
	part.material_override = material
	part.position = at
	parent.add_child(part)
	return part
