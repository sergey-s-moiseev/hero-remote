extends Node3D

const HeroAvatar = preload("res://assets/hero_avatar.gd")
const FIGURES := {
	"villager_basket": [preload("res://assets/villager_basket.glb"), 1.18, 0.04, 1.16],
	"villager_herbs": [preload("res://assets/villager_herbs.glb"), 1.05, 0.68, 1.13],
	"cat": [preload("res://assets/encounters/cat.glb"), 0.88, 0.2, 0.49],
	"dog": [preload("res://assets/encounters/dog.glb"), 1.32, 0.61, 0.57],
	"chicken": [preload("res://assets/encounters/chicken.glb"), 0.59, 0.47, 0.36],
}

class Walker:
	var model: Node3D
	var speed: float
	var stride: float
	var route := PackedVector3Array()
	var distances := PackedFloat32Array()
	var distance := 0.0
	var length := 0.0
	var joints: Array[Node3D] = []
	var rest: Array[float] = []
	var amplitudes: Array[float] = []
	var tail: Node3D
	var head: Node3D
	var age := 0.0
	var gait := 0.0

	func add_joint(name: String, amplitude: float) -> void:
		var joint := model.find_child(name, true, false) as Node3D
		if joint != null:
			joints.append(joint)
			rest.append(joint.rotation.x)
			amplitudes.append(amplitude)

	func advance(delta: float) -> void:
		age += delta
		distance = fposmod(distance + speed * delta, length)
		var segment := 1
		while segment < distances.size() - 1 and distance >= distances[segment]:
			segment += 1
		var segment_length := distances[segment] - distances[segment - 1]
		var from := route[segment - 1]
		var to := route[segment]
		var direction := to - from
		var weight := (distance - distances[segment - 1]) / segment_length
		model.position = from.lerp(to, weight)
		var heading := atan2(direction.x, direction.z)
		model.rotation.y = lerp_angle(model.rotation.y, heading, 1.0 - exp(-delta * 9.0)) if delta > 0 else heading
		if model is HeroAvatar:
			model.animate(delta, speed * delta, speed, "idle", 1.0)
			return
		gait = fposmod(gait + speed * delta * TAU / stride, TAU)
		var phase := gait
		for index in range(joints.size()):
			joints[index].rotation.x = rest[index] + sin(phase) * amplitudes[index]
		model.position.y += 0.018 * (1.0 - cos(phase * 2.0))
		if tail != null:
			tail.rotation.y = sin(age * 8.0) * 0.33
		if head != null:
			head.rotation.x = sin(phase * 2.0) * 0.09

var walkers: Array[Walker] = []


func build(loops: Dictionary, looks: Dictionary = {}) -> void:
	for kind in FIGURES:
		var path: Array = loops.get(kind, [])
		if path.size() < 2:
			continue
		var spec: Array = FIGURES[kind]
		var walker := Walker.new()
		var look: Dictionary = looks.get(kind, {})
		walker.model = spec[0].instantiate() if look.is_empty() else HeroAvatar.new()
		walker.speed = spec[1]
		walker.stride = spec[3]
		for point in path:
			var world := Vector3(point[0], 0, point[1])
			if not walker.route.is_empty():
				var last := walker.route[-1]
				if last.is_equal_approx(world):
					continue
				walker.length += last.distance_to(world)
			walker.route.append(world)
			walker.distances.append(walker.length)
		if walker.length <= 0:
			walker.model.free()
			continue
		walker.distance = walker.length * float(spec[2])
		walker.gait = fposmod(walker.distance * TAU / walker.stride, TAU)
		add_child(walker.model)
		if walker.model is HeroAvatar:
			walker.model.configure(look.gender, look.equipment, look.equipment_details, false, look.appearance)
		walker.add_joint("LegL", 0.37)
		walker.add_joint("LegR", -0.37)
		walker.add_joint("ArmL", -0.17)
		walker.add_joint("ArmR", 0.26)
		for name in ["FrontL", "RearR"]:
			walker.add_joint(name, 0.34)
		for name in ["FrontR", "RearL"]:
			walker.add_joint(name, -0.34)
		walker.tail = walker.model.find_child("Tail", true, false) as Node3D
		walker.head = walker.model.find_child("Head", true, false) as Node3D if kind == "chicken" else null
		walker.advance(0.0)
		walkers.append(walker)


func advance(delta: float) -> void:
	for walker in walkers:
		walker.advance(delta)
