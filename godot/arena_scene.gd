extends Node3D

const SAND := Color("#b99965")
const WOOD := Color("#78644c")
const EDGE := Color("#473d32")
const BRASS := Color("#bc9550")
const GUILD_COLORS := [Color("#4b8887"), Color("#866448"), Color("#326266"), Color("#ac874c")]
const FLAG := preload("res://assets/environment/vegetation_wind.gdshader")
const SAND_GRAIN := preload("res://assets/environment/sand-grain.webp")
const SurfaceMaterials := preload("res://surface_materials.gd")
const HeroAvatar := preload("res://assets/hero_avatar.gd")

var benches: Array[Vector3] = []
var spectator_models := {}
var competitor: HeroAvatar
var competitor_signature := ""
var judge: Label3D


func build() -> void:
	var disk := CylinderMesh.new()
	disk.top_radius = 3.5
	disk.bottom_radius = 3.55
	disk.height = 0.09
	disk.radial_segments = 48
	var ground := _piece(disk, Vector3(0, -0.012, 0), SAND)
	var sand := SurfaceMaterials.make(0, SAND)
	sand.set_shader_parameter("repeat_grain", true)
	sand.set_shader_parameter("grain_pattern", SAND_GRAIN)
	ground.material_override = sand
	ground.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var trim := TorusMesh.new()
	trim.inner_radius = 3.45
	trim.outer_radius = 3.57
	trim.rings = 40
	trim.ring_segments = 4
	_piece(trim, Vector3(0, 0.045, 0), EDGE)
	for index in range(15):
		var angle := TAU * (index + 1.5) / 16.0
		var direction := Vector3(cos(angle), 0, sin(angle))
		var along := Basis(Vector3.UP, PI * .5 - angle)
		var side := Basis(Vector3.UP, -angle)
		var base := direction * 4.02
		_box(base + Vector3.UP * 0.42 + side.z * 0.72, Vector3(.11, .84, .11), EDGE, -angle)
		for height: float in [0.28, 0.62]:
			_box(base + Vector3.UP * height, Vector3(1.53, .085, .10), WOOD, along.get_euler().y)
	for index in range(4):
		var angle := TAU * (index + .5) / 4.0
		var base := Vector3(cos(angle) * 4.16, 0, sin(angle) * 4.16)
		_box(base + Vector3.UP * 1.48, Vector3(.13, 2.96, .13), EDGE)
		_box(base + Vector3(.32, 2.86, 0), Vector3(.72, .06, .07), BRASS)
		var banner := QuadMesh.new()
		banner.size = Vector2(.64, .83)
		var pennant := _piece(banner, base + Vector3(.31, 2.41, 0), GUILD_COLORS[index])
		var cloth := ShaderMaterial.new()
		cloth.shader = FLAG
		cloth.set_shader_parameter("painted_color", GUILD_COLORS[index])
		cloth.set_shader_parameter("bend", 0.36)
		pennant.material_override = cloth
		_box(base + Vector3(.31, 2.44, .018), Vector3(.31, .047, .016), BRASS)
	for side in [-1, 1]:
		for row in range(2):
			var z: float = side * (4.69 + row * .69)
			var height := .43 + row * .28
			_box(Vector3(0, height, z), Vector3(3.52, .11, .38), WOOD)
			for support in [-1, 1]:
				_box(Vector3(support * 1.44, height * .5, z), Vector3(.19, height, .23), EDGE)
			for seat in range(3):
				benches.append(Vector3((seat - 1) * 1.19, height - .43, z))
	var table := Vector3(-4.84, 0, -1.09)
	_box(table + Vector3.UP * 0.78, Vector3(1.18, .11, .72), WOOD)
	for support in [-1, 1]:
		_box(table + Vector3(support * .44, .37, 0), Vector3(.16, .74, .58), EDGE)
	var bell := CylinderMesh.new()
	bell.top_radius = 0.07
	bell.bottom_radius = 0.16
	bell.height = 0.22
	bell.radial_segments = 12
	_piece(bell, table + Vector3(0.31, .94, -.08), BRASS)
	_box(table + Vector3(-.29, .85, .08), Vector3(.39, .045, .33), Color("#e3d0a2"))
	for side in [-1, 1]:
		_box(Vector3(4.07, .85, side * .79), Vector3(.17, 1.7, .17), EDGE)
	_box(Vector3(4.07, 1.61, 0), Vector3(.18, .14, 1.74), WOOD)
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
		competitor = _figure(look, Vector3(1.18, 0, 0))
		competitor.rotation.y = -PI * .5
		competitor.reparent(get_parent(), true)
	if is_instance_valid(competitor):
		competitor.visible = not facts.is_empty()
	var expected := {}
	for viewer: Dictionary in facts.get("spectators", []):
		var id: String = viewer.id
		if not spectator_models.has(id) and expected.size() < benches.size() and viewer.has("look"):
			var model := _figure(viewer.look, benches[expected.size()])
			model.rotation.y = PI if model.position.z > 0 else 0.0
			model.set_activity("sit", {"actor_id": id, "role": "npc", "seated": true})
			model.set_seated(true)
			spectator_models[id] = model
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
	actor.configure(look.gender, look.get("equipment", {}), look.get("equipment_details", {}), false, look.appearance)
	return actor


func _box(at: Vector3, size: Vector3, tint: Color, yaw := 0.0) -> MeshInstance3D:
	var box := BoxMesh.new()
	box.size = size
	var model := _piece(box, at, tint)
	model.rotation.y = yaw
	return model


func _piece(mesh: Mesh, at: Vector3, tint: Color) -> MeshInstance3D:
	var node := MeshInstance3D.new()
	node.mesh = mesh
	var material := StandardMaterial3D.new()
	material.albedo_color = tint
	material.roughness = 0.91
	node.material_override = material
	add_child(node)
	node.position = at
	return node
