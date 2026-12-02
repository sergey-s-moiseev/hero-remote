extends Node3D

const HeroAvatar = preload("res://assets/hero_avatar.gd")
const FIGURES := {
	"villager_basket": [preload("res://assets/villager_basket.glb"), 1.18, 0.04, 1.16],
	"villager_herbs": [preload("res://assets/villager_herbs.glb"), 1.05, 0.68, 1.13],
	"cat": [preload("res://assets/encounters/cat.glb"), 0.88, 0.2, 0.49],
	"dog": [preload("res://assets/encounters/dog.glb"), 1.32, 0.61, 0.57],
	"chicken": [preload("res://assets/encounters/chicken.glb"), 0.59, 0.47, 0.36],
}
const HABITS := {
	"villager_basket": [9.0, 0.8, 0.8],
	"villager_herbs": [6.0, 1.2, 1.0],
	"cat": [7.0, 1.6, 0.5],
	"dog": [5.0, 0.5, 1.25],
	"chicken": [3.0, 0.7, 1.5],
}
const SHELTER := {
	"cat": Vector3(-4.47, 0.11, 1.53),
	"dog": Vector3(6.20, 0.01, 3.97),
	"chicken": Vector3(-3.28, 0.01, 3.73),
}
const GREETINGS := [
	"У колодца сегодня очередь с самого утра.", "Агата хлеб ещё тёплым подаёт.",
	"Ветер с пристани опять солёный.", "Зайду за нитками, пока лавка открыта.",
	"Ты тропой вдоль ручья ходил? Там тихо.", "Кот опять занял всё крыльцо.",
	"У Семёна сегодня молот с рассвета стучит.", "С берега хорошо видно, как тянутся тучи.",
	"Эту корзину я ещё утром набрал.", "На площади сегодня людно.",
	"Пёс ищет, кто почешет за ухом.", "Не забыть бы занести травы Домне.",
	"Пока не стемнело, надо к пристани.", "У ратуши лавочку недавно починили.",
	"Скоро у Агаты у печки мест не будет.", "На рынке снова спорят о весах.",
]

class Walker:
	var kind: String
	var model: Node3D
	var speed: float
	var stride: float
	var stop_interval: float
	var stop_duration: float
	var nearby_pace: float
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

	func advance(delta: float, nearby: bool = false) -> void:
		age += delta
		var stopped := fposmod(age, stop_interval) < stop_duration
		var pace := speed * (nearby_pace if nearby else 1.0)
		var step := 0.0 if stopped else pace * delta
		distance = fposmod(distance + step, length)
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
			model.animate(delta, step, 0.0 if stopped else pace, "idle", 1.0)
			return
		gait = fposmod(gait + step * TAU / stride, TAU)
		var phase := gait
		for index in range(joints.size()):
			var tilt := 0.0 if stopped else sin(phase) * amplitudes[index]
			joints[index].rotation.x = lerpf(joints[index].rotation.x, rest[index] + tilt,
				1.0 - exp(-delta * 22.0))
		if not stopped:
			model.position.y += 0.018 * (1.0 - cos(phase * 2.0))
		if tail != null:
			tail.rotation.y = sin(age * 8.0) * 0.33
		if head != null:
			head.rotation.x = sin(age * 5.0) * 0.18 if stopped else sin(phase * 2.0) * 0.09

var walkers: Array[Walker] = []
var authoritative := false
var sheltering := false
var sleeping := false
var last_greeting := {}


func set_facts(extras_present: bool, hour: float, weather: String) -> void:
	authoritative = extras_present
	sleeping = hour >= 23.0 or hour < 7.0
	sheltering = sleeping or weather in ["rain", "storm"]


func greeting(id: String, tick: float) -> String:
	if tick < float(last_greeting.get(id, -100.0)) + 100.0:
		return ""
	last_greeting[id] = tick
	return GREETINGS[posmod(hash(id) + int(tick / 100.0), GREETINGS.size())]


func build(loops: Dictionary, looks: Dictionary = {}) -> void:
	for kind in FIGURES:
		var path: Array = loops.get(kind, [])
		if path.size() < 2:
			continue
		var spec: Array = FIGURES[kind]
		var habit: Array = HABITS[kind]
		var walker := Walker.new()
		walker.kind = kind
		var look: Dictionary = looks.get(kind, {})
		walker.model = spec[0].instantiate() if look.is_empty() else HeroAvatar.new()
		walker.speed = spec[1]
		walker.stride = spec[3]
		walker.stop_interval = habit[0]
		walker.stop_duration = habit[1]
		walker.nearby_pace = habit[2]
		walker.age = walker.stop_interval * float(spec[2])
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
			walker.model.configure(look.gender, look.equipment, look.equipment_details,
				false, look.appearance, float(look.get("level", 1)))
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


func advance(delta: float, hero_position: Vector3, on_surface: bool) -> void:
	for walker in walkers:
		walker.model.visible = on_surface and (not authoritative or SHELTER.has(walker.kind))
		if not walker.model.visible:
			continue
		if sheltering and SHELTER.has(walker.kind):
			walker.model.position = SHELTER[walker.kind]
			walker.model.scale.y = 0.65 if sleeping else 0.86
			for index in range(walker.joints.size()):
				walker.joints[index].rotation.x = walker.rest[index]
			continue
		walker.model.scale.y = 1.0
		var nearby := on_surface and walker.model.position.distance_squared_to(hero_position) < 4.0
		walker.advance(delta, nearby)
