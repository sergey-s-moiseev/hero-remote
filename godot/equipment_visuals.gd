extends RefCounted

const HERBALIST := preload("res://assets/villager_herbs.glb")
const GEAR_MODELS := "res://assets/gear/"
const SHIELDS := ["pot_lid", "round_shield", "bone_shield", "kite_shield", "tower_shield"]
const DAGGER_SCALE := 1.18
const SHIELD_SCALE := 1.65
const LARGE_SHIELD_SCALE := {"kite_shield": 1.4, "tower_shield": 1.2}
const SHIELD_CLEARANCE := .090
const PIN := preload("res://assets/rolling_pin.glb")
const LID := preload("res://assets/pot_lid.glb")
static var packed_gear := {}



static func build(parent: Node3D, slot: String, visual: Dictionary, female: bool) -> Node3D:
	var model := Node3D.new()
	parent.add_child(model)
	var base := Color(visual.color).lightened((int(visual.level) - 1) * 0.035)
	var trim := Color(visual.accent)
	var shape: String = visual.shape
	if slot in ["main_hand", "off_hand", "accessory"]:
		var model_name: String = visual.get("asset", shape)
		var item := _mesh_item(model_name)
		if not item and model_name != shape:
			item = _mesh_item(shape)
		model.scale *= float(visual.get("scale", 1))
		if slot == "main_hand" and shape == "dagger":
			model.scale *= DAGGER_SCALE
		elif shape in SHIELDS:
			model.scale *= float(LARGE_SHIELD_SCALE.get(shape, SHIELD_SCALE))
		if item:
			model.add_child(item)
			model.set_meta("textured", true)
			_finish_item(item, base)
			if model_name == "ironbound_rolling_pin" and not packed_gear[GEAR_MODELS + model_name + ".glb"]:
				for y in [.135, .265, .409]:
					_disk(model, Vector3(0, y, 0), .053, .035, trim, false, 14)
		elif shape == "rolling_pin":
			var pin := PIN.instantiate() as Node3D
			model.add_child(pin)
			pin.position.y = 0.24
		elif shape == "pot_lid":
			model.add_child(LID.instantiate())
		elif slot == "main_hand":
			_weapon(model, shape, base, trim)
		elif slot == "off_hand":
			_offhand(model, shape, base, trim)
		else:
			_accessory(model, shape, base, trim)
		if shape in SHIELDS:
			_fit_shield_handle(model, shape)
		if slot == "accessory":
			var necklace := item != null and shape in ["chain", "amulet", "relic"]
			model.position = Vector3(0.0 if necklace else 0.10, 1.26 if necklace else 1.19,
				0.28 if female else 0.26)
	else:
		_armour(model, shape, base, trim, 0.20 if female else 0.16)
	return model


static func _mesh_item(shape: String) -> Node3D:
	var path := GEAR_MODELS + shape + ".glb"
	if not packed_gear.has(path):
		packed_gear[path] = load(path) if ResourceLoader.exists(path) else null
	var scene: PackedScene = packed_gear[path]
	return scene.instantiate() as Node3D if scene else null


static func _finish_item(model: Node3D, tint: Color) -> void:
	for child in model.find_children("*", "MeshInstance3D", true, false):
		var part := child as MeshInstance3D
		for surface in part.mesh.get_surface_count():
			var original := part.mesh.surface_get_material(surface) as StandardMaterial3D
			if original:
				var finish := original.duplicate() as StandardMaterial3D
				finish.albedo_color *= Color.WHITE.lerp(tint, .18)
				part.set_surface_override_material(surface, finish)


static func procedural_grip(shape: String) -> Vector3:
	match shape:
		"bow":
			return Vector3(.31, 0, 0)
		"crossbow":
			return Vector3(0, -.15, 0)
		"tome", "focus":
			return Vector3(0, .13, .06)
		_:
			return Vector3.ZERO


static func _fit_shield_handle(model: Node3D, shape: String) -> void:
	var blank_grip := Vector3.ZERO
	if not model.has_meta("textured") and shape != "pot_lid":
		blank_grip = Vector3(0, .13, .065)
	# Keep the shield plate beyond the knuckles; the rear handle remains in the palm.
	var clearance := SHIELD_CLEARANCE / model.scale.z
	for child in model.get_children():
		child.position += Vector3.BACK * clearance - blank_grip
	var leather := Color("#574231")
	_box(model, Vector3.ZERO, Vector3(.133, .038, .036), leather)
	for side in [-1.0, 1.0]:
		_box(model, Vector3(side * .061, 0, clearance * .50),
			Vector3(.036, .036, clearance), leather)
		_box(model, Vector3(side * .061, 0, clearance),
			Vector3(.048, .071, .026), Color("#635746"))


static func _weapon(node: Node3D, shape: String, steel: Color, trim: Color) -> void:
	var wood := Color("#644533")
	match shape:
		"sword", "rapier", "sabre", "dagger":
			var reach: float = {"sword": 0.70, "rapier": 0.83, "sabre": 0.67, "dagger": 0.35}[shape]
			var width: float = {"sword": 0.13, "rapier": 0.061, "sabre": 0.10, "dagger": 0.10}[shape]
			_box(node, Vector3.ZERO, Vector3(0.065, 0.20, 0.067), wood)
			_box(node, Vector3(0, 0.12, 0), Vector3(width + 0.15, 0.06, 0.08), trim)
			if shape == "rapier" or shape == "sabre":
				_box(node, Vector3(-0.11, 0.033, 0), Vector3(0.043, 0.18, 0.06), trim).rotation.z = -0.25
			_box(node, Vector3(0, 0.13 + reach * 0.39, 0), Vector3(width, reach * 0.78, 0.045), steel)
			var tip := _box(node, Vector3(0.043 if shape == "sabre" else 0, 0.13 + reach * 0.83, 0),
				Vector3(width * 0.78, reach * 0.28, 0.043), steel.lightened(0.15))
			tip.rotation.z = -0.38 if shape == "sabre" else -0.11
		"axe", "double_axe", "halberd", "hammer", "mace", "spear", "staff", "wand":
			var reach: float = {"axe": .68, "double_axe": .74, "hammer": .69, "mace": .66,
				"halberd": 1.12, "spear": 1.15, "staff": 1.13, "wand": .42}[shape]
			_box(node, Vector3(0, reach * 0.32, 0), Vector3(0.068, reach + 0.08, 0.061), wood)
			_box(node, Vector3(0, reach * 0.76, 0), Vector3(0.092, 0.12, 0.088), trim)
			var top := reach * 0.81
			match shape:
				"axe", "double_axe", "halberd":
					_axe_head(node, top, 1, steel)
					if shape == "double_axe":
						_axe_head(node, top, -1, steel)
					if shape == "halberd":
						_gem(node, Vector3(0, top + 0.20, 0), Vector3(0.10, 0.23, 0.06), steel)
				"spear":
					_gem(node, Vector3(0, top + 0.15, 0), Vector3(0.15, 0.33, 0.07), steel)
				"hammer":
					_box(node, Vector3(0, top, 0), Vector3(0.41, 0.19, 0.20), steel)
					for side in [-1, 1]:
						_box(node, Vector3(side * 0.21, top, 0), Vector3(0.065, 0.21, 0.22), trim)
				"mace":
					_disk(node, Vector3(0, top, 0), 0.14, 0.18, steel, false, 6)
					for index in range(4):
						var flange := _box(node, Vector3(0, top, 0), Vector3(0.34, 0.14, 0.04), trim)
						flange.rotation.y = index * PI / 4.0
				"staff", "wand":
					var crystal_size := Vector3(0.20, 0.30, 0.19) if shape == "staff" else Vector3(0.11, 0.15, 0.10)
					_gem(node, Vector3(0, top + 0.12, 0), crystal_size, trim)
					_disk(node, Vector3(0, top - 0.03, 0), crystal_size.x * 0.56, 0.068, steel, false, 8)
		"bow":
			_bow(node, steel, trim)
		"crossbow":
			var stock := _box(node, Vector3(0, -0.08, 0.25), Vector3(0.12, 0.13, 0.71), wood)
			stock.rotation.x = 0.05
			_box(node, Vector3(0, -0.15, 0), Vector3(0.085, 0.19, 0.10), wood)
			for side in [-1, 1]:
				_box(node, Vector3(0.22 * side, -0.02, 0.40), Vector3(0.44, 0.052, 0.08), steel).rotation.y = side * 0.22
			_box(node, Vector3(0, -0.01, 0.44), Vector3(0.84, 0.018, 0.018), trim)
		"sling":
			_box(node, Vector3(0, 0.13, 0), Vector3(0.075, 0.31, 0.07), wood)
			for side in [-1, 1]:
				_box(node, Vector3(0.095 * side, 0.34, 0), Vector3(0.061, 0.28, 0.064), steel).rotation.z = -side * 0.46
			_box(node, Vector3(0, 0.455, 0), Vector3(0.31, 0.026, 0.037), trim)


static func _axe_head(node: Node3D, top: float, side: int, metal: Color) -> void:
	_box(node, Vector3(side * 0.13, top, 0), Vector3(0.26, 0.17, 0.084), metal)
	_box(node, Vector3(side * 0.25, top + 0.022, 0), Vector3(0.084, 0.32, 0.066),
		metal.lightened(0.12)).rotation.z = side * 0.17


static func _bow(node: Node3D, wood: Color, trim: Color) -> void:
	var previous := Vector3(0.08, -0.53, 0)
	for index in range(1, 9):
		var y := index * 0.1325 - 0.53
		var point := Vector3(0.08 + 0.23 * (1.0 - pow(y / 0.53, 2)), y, 0)
		var limb := _box(node, (point + previous) * 0.5, Vector3(0.052, point.distance_to(previous) + 0.023, 0.05), wood)
		limb.rotation.z = -atan2(point.x - previous.x, point.y - previous.y)
		previous = point
	_box(node, Vector3(0.08, 0, 0), Vector3(0.013, 1.06, 0.013), Color("#ded4b9"))
	_box(node, Vector3(0.31, 0, 0), Vector3(0.065, 0.17, 0.07), trim)


static func _offhand(node: Node3D, shape: String, base: Color, trim: Color) -> void:
	match shape:
		"round_shield", "bone_shield":
			_disk(node, Vector3(0, 0.13, 0.13), 0.28, 0.085, trim, true, 14)
			_disk(node, Vector3(0, 0.13, 0.18), 0.247, 0.067, base, true, 14)
			_disk(node, Vector3(0, 0.13, 0.22), 0.10, 0.08, trim, true, 8)
			if shape == "bone_shield":
				for angle in [-0.65, 0.65]:
					_box(node, Vector3(0, 0.13, 0.24), Vector3(0.43, 0.043, 0.053), Color("#eadbb8")).rotation.z = angle
		"kite_shield", "tower_shield":
			var tower := shape == "tower_shield"
			for row in range(4):
				var width := 0.53 - (row * 0.122 if not tower else 0.0)
				var y := 0.37 - row * 0.15
				_box(node, Vector3(0, y, 0.12), Vector3(width, 0.155, 0.074), trim)
				_box(node, Vector3(0, y, 0.16), Vector3(width - 0.054, 0.136, 0.04), base)
			_box(node, Vector3(0, 0.15, 0.192), Vector3(0.068, 0.46, 0.041), trim)
		"focus":
			_gem(node, Vector3(0, 0.18, 0.12), Vector3(0.24, 0.34, 0.21), trim)
			_disk(node, Vector3(0, 0.02, 0.12), 0.13, 0.07, base, false, 8)
		"tome":
			_box(node, Vector3(0, 0.10, 0.13), Vector3(0.30, 0.39, 0.11), Color("#d9c9a4"))
			for z in [0.061, 0.195]:
				_box(node, Vector3(0, 0.10, z), Vector3(0.34, 0.42, 0.037), base)
			_box(node, Vector3(-0.17, 0.10, 0.13), Vector3(0.034, 0.42, 0.145), trim)
		"lantern":
			_box(node, Vector3(0, -0.17, 0.15), Vector3(0.21, 0.29, 0.19), Color("#efbc6b"))
			for y in [-0.34, 0.005]:
				_box(node, Vector3(0, y, 0.15), Vector3(0.27, 0.065, 0.25), base)
			for x in [-0.117, 0.117]:
				for z in [0.046, 0.254]:
					_box(node, Vector3(x, -0.17, z), Vector3(0.035, 0.31, 0.035), trim)
		"basket":
			_disk(node, Vector3(0, -0.29, 0.17), 0.22, 0.24, base, false, 12)
			for y in [-0.40, -0.30, -0.21]:
				_disk(node, Vector3(0, y, 0.17), 0.224, 0.035, trim, false, 12)
			for side in [-1.0, 1.0]:
				_box(node, Vector3(side * 0.12, -0.12, 0.13), Vector3(0.042, 0.19, 0.042), trim)
			_box(node, Vector3(0, -0.025, 0.13), Vector3(0.28, 0.042, 0.042), trim)
		"herbs":
			var original := HERBALIST.instantiate()
			for mesh in original.find_children("Herb *", "MeshInstance3D", true, false):
				var part := mesh as MeshInstance3D
				part.owner = null
				part.get_parent().remove_child(part)
				node.add_child(part)
				part.position -= Vector3(0.067, -0.385, 0.143)
			original.free()


static func _armour(node: Node3D, shape: String, base: Color, trim: Color, front: float) -> void:
	match shape:
		"coat", "robe":
			_box(node, Vector3(0, 0.74, -0.15), Vector3(0.44, 0.72, 0.065), base)
			for side in [-1, 1]:
				_box(node, Vector3(side * 0.19, 0.85, front - 0.035),
					Vector3(0.07, 0.52, 0.053), trim).rotation.z = side * 0.10
		"plate", "lamellar", "scales", "mail", "brigandine":
			var counts: Vector2i = {"plate": Vector2i(1, 3), "lamellar": Vector2i(3, 4),
				"scales": Vector2i(4, 4), "mail": Vector2i(5, 4), "brigandine": Vector2i(3, 3)}[shape]
			var panel := Vector3(0.36 / counts.x, 0.38 / counts.y, 0.064 if shape == "plate" else 0.045)
			for y in range(counts.y):
				for x in range(counts.x):
					var ox := (x + 0.5) * panel.x - 0.18
					var height := 0.78 + (y + 0.5) * panel.y
					var plate := _box(node, Vector3(ox, height, front - absf(ox) * 0.37),
						panel - Vector3(0.016, 0.013, 0), base.lightened(0.063 * ((x + y) % 3)))
					plate.rotation.x = -0.16 if shape == "scales" else 0.0
		"vest", "leather", "quilt":
			_box(node, Vector3(0, 0.84, front - 0.025), Vector3(0.32, 0.11, 0.045), base.darkened(0.22))
			_box(node, Vector3(0, 0.85, front + 0.008), Vector3(0.09, 0.082, 0.037), trim)
			for side in [-1, 1]:
				_box(node, Vector3(side * 0.11, 1.02, front - 0.011), Vector3(0.043, 0.24, 0.042), trim).rotation.z = side * 0.32
	if shape in ["plate", "lamellar", "brigandine"]:
		for side in [-1, 1]:
			_box(node, Vector3(side * 0.245, 1.23, 0.025), Vector3(0.19, 0.12, 0.25), base).rotation.z = -side * 0.19


static func _accessory(node: Node3D, shape: String, base: Color, trim: Color) -> void:
	match shape:
		"badge", "brooch":
			_disk(node, Vector3.ZERO, 0.077, 0.038, trim, true, 10)
			_disk(node, Vector3(0, 0, 0.023), 0.053, 0.021, base, true, 7)
		"chain", "amulet":
			for side in [-1, 1]:
				_box(node, Vector3(side * 0.055 - 0.05, -0.02, 0), Vector3(0.014, 0.17, 0.017), trim).rotation.z = -side * 0.60
			_gem(node, Vector3(-0.05, -0.111, 0.016), Vector3(0.092, 0.117, 0.044), base)
		"clasp":
			_box(node, Vector3.ZERO, Vector3(0.14, 0.072, 0.032), trim)
			_gem(node, Vector3(0, 0, 0.026), Vector3(0.056, 0.058, 0.032), base)
		"relic":
			_box(node, Vector3(0, -0.03, 0), Vector3(0.11, 0.15, 0.055), base)
			_box(node, Vector3(0, -0.03, 0.033), Vector3(0.035, 0.12, 0.018), trim)


static func _gem(parent: Node3D, at: Vector3, size: Vector3, color: Color) -> MeshInstance3D:
	var mesh := SphereMesh.new()
	mesh.radial_segments = 4
	mesh.rings = 2
	var gem := _part(parent, mesh, at, color)
	gem.scale = size
	return gem


static func _disk(parent: Node3D, at: Vector3, radius: float, length: float, color: Color,
		forward: bool, segments: int) -> void:
	var mesh := CylinderMesh.new()
	mesh.top_radius = radius
	mesh.bottom_radius = radius
	mesh.height = length
	mesh.radial_segments = segments
	var part := _part(parent, mesh, at, color)
	if forward:
		part.rotation.x = PI / 2.0


static func _box(parent: Node3D, at: Vector3, size: Vector3, color: Color) -> MeshInstance3D:
	var mesh := BoxMesh.new()
	mesh.size = size
	return _part(parent, mesh, at, color)


static func _part(parent: Node3D, mesh: Mesh, at: Vector3, color: Color) -> MeshInstance3D:
	var part := MeshInstance3D.new()
	var material := StandardMaterial3D.new()
	material.albedo_color = color
	material.roughness = 0.72
	part.mesh = mesh
	part.material_override = material
	parent.add_child(part)
	part.position = at
	return part
