extends Node3D

const LEAF := preload("res://assets/environment/timber-door.glb")
const OPEN_ANGLE := 1.70

var leaves: Array[Node3D] = []
var amount := 0.0
var hold := 0.0
var trigger_radius := 2.8


func build(width: float, height: float, double_leaf: bool) -> void:
	trigger_radius = 2.9 if double_leaf else 2.45
	var left := LEAF.instantiate() as Node3D
	add_child(left)
	left.position.x = -width * .5
	left.scale = Vector3(width * (.5 if double_leaf else 1.0), height / 2.1, 1.0)
	leaves.append(left)
	if double_leaf:
		var right := LEAF.instantiate() as Node3D
		add_child(right)
		right.position.x = width * .5
		right.scale = Vector3(-width * .5, height / 2.1, 1.0)
		leaves.append(right)


func advance(positions: Array[Vector3], delta: float) -> void:
	var nearby := false
	for point in positions:
		if global_position.distance_squared_to(point) < trigger_radius * trigger_radius:
			nearby = true
			break
	hold = 1.15 if nearby else maxf(0.0, hold - delta)
	var goal := 1.0 if hold > 0.0 else 0.0
	amount = move_toward(amount, goal, delta * (3.8 if nearby else 1.55))
	var angle := smoothstep(0.0, 1.0, amount) * OPEN_ANGLE
	leaves[0].rotation.y = angle
	if leaves.size() == 2:
		leaves[1].rotation.y = -angle
