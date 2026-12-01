extends Node3D

const SAND := Color("#b99965")
const FIGHTER_OFFSET := 1.18
const RING := preload("res://assets/arena/ring.glb")
const RAIL := preload("res://assets/arena/rail.glb")
const BENCH := preload("res://assets/arena/bench.glb")
const TABLE := preload("res://assets/arena/judge-table.glb")
const GATE := preload("res://assets/arena/gate.glb")
const PENNANTS := [
	preload("res://assets/arena/pennant-teal.glb"), preload("res://assets/arena/pennant-russet.glb"),
	preload("res://assets/arena/pennant-blue.glb"), preload("res://assets/arena/pennant-ochre.glb"),
]
const SAND_GRAIN := preload("res://assets/environment/sand-grain.webp")
const SurfaceMaterials := preload("res://surface_materials.gd")
const ClothWind := preload("res://cloth_wind.gd")
const HeroAvatar := preload("res://assets/hero_avatar.gd")

var benches: Array[Vector3] = []
var spectator_models := {}
var competitor: HeroAvatar
var competitor_signature := ""
var judge: Label3D


func build() -> void:
	var ground := _prop(RING, Vector3.ZERO).find_child("Sand", true, false) as MeshInstance3D
	var sand := SurfaceMaterials.make(0, SAND)
	sand.set_shader_parameter("repeat_grain", true)
	sand.set_shader_parameter("grain_pattern", SAND_GRAIN)
	ground.material_override = sand
	ground.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	for index in range(15):
		var angle := TAU * (index + 1.5) / 16.0
		var direction := Vector3(cos(angle), 0, sin(angle))
		_prop(RAIL, direction * 4.02, PI * .5 - angle)
	for index in range(4):
		var angle := TAU * (index + .5) / 4.0
		var at := Vector3(cos(angle) * 4.16, 0, sin(angle) * 4.16)
		var flag := _prop(PENNANTS[index], at, 0.0 if at.x > 0.0 else PI)
		ClothWind.hanging(flag.find_child("Pennant", true, false) as MeshInstance3D, .29)
	for side in [-1, 1]:
		for row in range(2):
			var z: float = side * (4.69 + row * .69)
			var height := .43 + row * .28
			var bench := _prop(BENCH, Vector3(0, 0, z))
			bench.scale.y = height / .43
			for seat in range(3):
				benches.append(Vector3((seat - 1) * 1.19, height - .43, z))
	_prop(TABLE, Vector3(-4.84, 0, -1.09))
	_prop(GATE, Vector3(4.07, 0, 0))
	judge = Label3D.new()
	judge.text = "Сыпучий круг"
	judge.font_size = 44
	judge.pixel_size = 0.009
	judge.outline_size = 6
	judge.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	judge.modulate = Color("#fbdc9c")
	add_child(judge)
	judge.position = Vector3(4.12, 2.13, 0)


func set_match(facts: Dictionary) -> void:
	judge.visible = facts.is_empty()
	var rival: Dictionary = facts.get("opponent", {})
	var look: Dictionary = rival.get("look", rival)
	if look.has("appearance") and str(rival.get("id", "")) != competitor_signature:
		if is_instance_valid(competitor):
			competitor.queue_free()
		competitor_signature = rival.id
		competitor = _figure(look, Vector3(FIGHTER_OFFSET, 0, 0))
		competitor.rotation.y = -PI * .5
		competitor.reparent(get_parent(), true)
	if is_instance_valid(competitor):
		competitor.visible = not facts.is_empty()
		if competitor.visible:
			competitor.set_level(float(rival.get("level", look.get("level", 1))))
	var expected := {}
	for viewer: Dictionary in facts.get("spectators", []):
		var id: String = viewer.id
		if not spectator_models.has(id) and expected.size() < benches.size() and viewer.has("look"):
			var model := _figure(viewer.look, benches[expected.size()])
			model.rotation.y = PI if model.position.z > 0 else 0.0
			model.set_activity("sit", {"actor_id": id, "role": "npc", "seated": true})
			model.set_seated(true)
			spectator_models[id] = model
		if spectator_models.has(id):
			spectator_models[id].set_level(float(viewer.get("level", viewer.get("look", {}).get("level", 1))))
		expected[id] = true
	for id in spectator_models.keys():
		if not expected.has(id):
			spectator_models[id].queue_free()
			spectator_models.erase(id)


func advance(delta: float, age: float) -> void:
	for model: HeroAvatar in spectator_models.values():
		model.animate(delta, 0, 0, "idle", 1.0)
		model.sit_at_table(age, Vector3.ZERO, false)


func applaud(seed: int) -> void:
	var index := 0
	for model: HeroAvatar in spectator_models.values():
		if (index + seed) % 3 == 0:
			model.play_presentation_clip(&"laugh" if index % 2 == 0 else &"cheering_2")
		index += 1


func _figure(look: Dictionary, at: Vector3) -> HeroAvatar:
	var actor := HeroAvatar.new()
	add_child(actor)
	actor.position = at
	actor.configure(look.gender, look.get("equipment", {}), look.get("equipment_details", {}),
		false, look.appearance, float(look.get("level", 1)))
	return actor


func _prop(scene: PackedScene, at: Vector3, yaw := 0.0) -> Node3D:
	var model := scene.instantiate() as Node3D
	model.position = at
	model.rotation.y = yaw
	add_child(model)
	return model
