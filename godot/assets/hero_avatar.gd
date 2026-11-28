extends Node3D

const EquipmentVisual = preload("res://equipment_visuals.gd")
const AvatarParts = preload("res://assets/avatar_parts.gd")
const MeshyHero = preload("res://assets/meshy_hero.gd")
const BODIES := {
	"male": preload("res://assets/avatar_male.glb"),
	"female": preload("res://assets/avatar_female.glb"),
}
const OUTFITS := {
	"male": preload("res://assets/outfit_male.glb"),
	"female": preload("res://assets/outfit_female.glb"),
}
const ROLLING_PIN := preload("res://assets/rolling_pin.glb")
const POT_LID := preload("res://assets/pot_lid.glb")
const LIMBS := ["ArmR", "ArmL", "LegR", "LegL"]
const STARTER_GEAR := {"main_hand": "rolling_pin", "off_hand": "pot_lid", "outfit": "starter_outfit"}
const SLEEP_GEAR := {"main_hand": null, "off_hand": null, "outfit": null, "accessory": null}
const WEAPON_FINISHES := {
	"fine_rolling_pin": {"maple": Color("#a76334"), "dark_wood": Color("#d5a653")},
	"ironbound_rolling_pin": {"dark_wood": Color("#754c32")},
}
const OUTFIT_FINISHES := {
	"fine_outfit": {"cloth": Color("#397264"), "hem": Color("#edc477")},
	"guard_outfit": {"cloth": Color("#34546e"), "hem": Color("#e4b66e"), "pants": Color("#3e4659")},
	"mage_robe": {"cloth": Color("#55578e"), "hem": Color("#b4d2ef"), "pants": Color("#49476b")},
	"healer_robe": {"cloth": Color("#ded4b7"), "hem": Color("#5b9678"), "pants": Color("#716751")},
	"plate_armor": {"cloth": Color("#4e515b"), "hem": Color("#8c9094"), "pants": Color("#414952")},
	"paladin_plate": {"cloth": Color("#693d42"), "hem": Color("#d8b679"), "pants": Color("#554744")},
	"leather_armor": {"cloth": Color("#70503a"), "hem": Color("#ac8661"), "pants": Color("#4e5140")},
}
const BASE_LAYER := {"cloth": Color("#cfc3ad"), "pants": Color("#88776b")}

var fit_profile := ""
var fitted_parts := {}
var body: Node3D
var outfit: Node3D
var meshy: MeshyHero
var prototype_outfit: Array[Node] = []
var joints := {}
var props := {}
var armor_pieces: Array[MeshInstance3D] = []
var class_props := {}
var robe_panels := {}
var weapon_bands: Array[MeshInstance3D] = []
var worn := {}
var generated := {}
var ranged_weapon := false
var seated := false
var table_mug: Node3D
var service_tray: Node3D
var gait_phase := 0.0
var gait_weight := 0.0
var idle_time := 0.0
var action_weight := 0.0
var active_action := "idle"
var visual_height := 0.0


func configure(profile: String, equipment: Dictionary = STARTER_GEAR, details: Dictionary = {},
		sleeping: bool = false, appearance: Dictionary = {}) -> void:
	var requested := profile if BODIES.has(profile) else "male"
	if requested != fit_profile or appearance != fitted_parts:
		_fit_body(requested, appearance)
	_apply_equipment(SLEEP_GEAR if sleeping else equipment, {} if sleeping else details)


func _fit_body(requested: String, appearance: Dictionary) -> void:
	if is_instance_valid(meshy):
		remove_child(meshy)
		meshy.queue_free()
		meshy = null
	if is_instance_valid(body):
		remove_child(body)
		body.queue_free()
		remove_child(outfit)
		outfit.queue_free()
	fit_profile = requested
	fitted_parts = appearance.duplicate()
	body = BODIES[fit_profile].instantiate() as Node3D
	outfit = OUTFITS[fit_profile].instantiate() as Node3D
	AvatarParts.apply(body, outfit, fitted_parts, fit_profile == "female")
	add_child(body)
	add_child(outfit)
	prototype_outfit.clear()
	if fit_profile == "male" and fitted_parts.get("model") == "meshy":
		meshy = MeshyHero.new()
		add_child(meshy)
		meshy.configure(fitted_parts)
		for part in body.find_children("*", "MeshInstance3D", true, false):
			part.hide()
		prototype_outfit = outfit.find_children("*", "MeshInstance3D", true, false)
	for limb in LIMBS:
		joints[limb] = [
			body.find_child(limb, true, false) as Node3D,
			outfit.find_child(limb, true, false) as Node3D,
		]
	var right: Node3D = joints["ArmR"][0]
	table_mug = _make_mug(right, Vector3.ZERO)
	table_mug.hide()
	service_tray = null
	props["main_hand"] = _mount("ArmR", ROLLING_PIN, Vector3(-0.064, -0.40, 0.018))
	props["off_hand"] = _mount("ArmL", POT_LID, Vector3(0.067, -0.38, 0.084))
	var pin: Node3D = props["main_hand"]
	_position_pin(Vector3(75.0, 0.0, -8.0))
	worn.clear()
	generated.clear()
	armor_pieces.clear()
	weapon_bands.clear()
	class_props.clear()
	robe_panels.clear()
	for item in ["mage_staff", "healer_staff", "war_axe", "longsword", "hunting_bow", "steel_shield"]:
		class_props[item] = _class_prop(item)
	for robes in ["mage_robe", "healer_robe"]:
		var panels: Array[MeshInstance3D] = []
		for limb in ["LegR", "LegL"]:
			var panel := CylinderMesh.new()
			panel.top_radius = 0.126
			panel.bottom_radius = 0.142
			panel.height = 0.36
			panel.radial_segments = 8
			var fabric := StandardMaterial3D.new()
			fabric.albedo_color = OUTFIT_FINISHES[robes].cloth
			panels.append(_armor_piece(joints[limb][1], panel, fabric, Vector3(0, -0.16, 0.013), Vector3.ONE))
		robe_panels[robes] = panels
	var iron := StandardMaterial3D.new()
	iron.albedo_color = Color("#8293a2")
	iron.metallic = 0.36
	iron.roughness = 0.42
	var breastplate := SphereMesh.new()
	breastplate.radius = 0.5
	breastplate.height = 1.0
	var female := fit_profile == "female"
	var torso_fit := AvatarParts.clothing_fit(fitted_parts)
	var chest_center := Vector3(0, 1.057, 0.164) if female else Vector3(0, 1.04, 0.116)
	armor_pieces.append(_armor_piece(outfit, breastplate, iron, chest_center * torso_fit,
		Vector3(0.37, 0.43, 0.239 if female else 0.19) * torso_fit))
	for limb in ["ArmR", "ArmL"]:
		armor_pieces.append(_armor_piece(joints[limb][1], breastplate, iron,
			Vector3(-0.025 if limb == "ArmR" else 0.025, -0.043, 0.015), Vector3(0.27, 0.19, 0.24)))
	var band := CylinderMesh.new()
	band.top_radius = 0.079
	band.bottom_radius = 0.079
	band.height = 0.046
	for height in [-0.143, 0.01, 0.163]:
		weapon_bands.append(_armor_piece(pin, band, iron, Vector3(0, height, 0), Vector3.ONE))


func _armor_piece(parent: Node3D, mesh: Mesh, material: Material, offset: Vector3, size: Vector3) -> MeshInstance3D:
	var part := MeshInstance3D.new()
	part.mesh = mesh
	part.material_override = material
	part.position = offset
	part.scale = size
	parent.add_child(part)
	return part


func _apply_equipment(equipment: Dictionary, details: Dictionary) -> void:
	var weapon: Variant = equipment.get("main_hand", STARTER_GEAR.main_hand)
	var shield: Variant = equipment.get("off_hand", STARTER_GEAR.off_hand)
	var clothing: Variant = equipment.get("outfit", STARTER_GEAR.outfit)
	var accessory: Variant = equipment.get("accessory")
	var weapon_visual: Dictionary = details.get("main_hand", {}).get("visual", {})
	var outfit_visual: Dictionary = details.get("outfit", {}).get("visual", {})
	ranged_weapon = bool(weapon_visual.get("ranged", false))
	if not worn.has("main_hand") or worn.main_hand != weapon:
		var pin: Node3D = props["main_hand"]
		_tint(pin, WEAPON_FINISHES.get(weapon, {}))
		for band in weapon_bands:
			band.visible = weapon == "ironbound_rolling_pin"
	if not worn.has("outfit") or worn.outfit != clothing:
		outfit.show()
		var palette: Dictionary = BASE_LAYER if clothing == null else OUTFIT_FINISHES.get(clothing, {})
		if not outfit_visual.is_empty():
			var cloth := Color(outfit_visual.color)
			palette = {"cloth": cloth, "hem": Color(outfit_visual.accent), "pants": cloth.darkened(0.30)}
		_tint(outfit, palette)
		for node in outfit.find_children("*", "MeshInstance3D", true, false):
			var part := node as MeshInstance3D
			var original := part.mesh.surface_get_material(0)
			part.visible = clothing != null or (original != null and BASE_LAYER.has(original.resource_name))
		for piece in armor_pieces:
			piece.visible = clothing in ["guard_outfit", "plate_armor", "paladin_plate"]
		for robes in robe_panels:
			for panel in robe_panels[robes]:
				panel.visible = clothing == robes
	_update_generated("main_hand", weapon, weapon_visual)
	_update_generated("off_hand", shield, details.get("off_hand", {}).get("visual", {}))
	_update_generated("outfit", clothing, outfit_visual)
	_update_generated("accessory", accessory, details.get("accessory", {}).get("visual", {}))
	worn = {"main_hand": weapon, "off_hand": shield, "outfit": clothing, "accessory": accessory}
	_update_hand_visibility()
	if is_instance_valid(meshy):
		var palette: Dictionary = BASE_LAYER if clothing == null else OUTFIT_FINISHES.get(clothing, {})
		if not outfit_visual.is_empty():
			var cloth := Color(outfit_visual.color)
			palette = {"cloth": cloth, "hem": Color(outfit_visual.accent), "pants": cloth.darkened(0.30)}
		meshy.color_outfit(palette)
		for part in prototype_outfit:
			part.hide()
		for piece in armor_pieces:
			piece.hide()
		for robes in robe_panels:
			for panel in robe_panels[robes]:
				panel.hide()


func _process(_delta: float) -> void:
	if is_instance_valid(meshy):
		meshy.pose(body, joints, gait_phase, gait_weight, idle_time)


func _update_hand_visibility() -> void:
	var weapon: Variant = worn.get("main_hand")
	var shield: Variant = worn.get("off_hand")
	props["main_hand"].visible = not seated and (weapon == "rolling_pin" or WEAPON_FINISHES.has(weapon))
	props["off_hand"].visible = not seated and shield == "pot_lid"
	for item in class_props:
		class_props[item].visible = not seated and (item == weapon or item == shield)
	for slot in ["main_hand", "off_hand"]:
		if generated.has(slot):
			generated[slot].visible = not seated
	table_mug.visible = seated


func set_seated(value: bool) -> void:
	if seated == value:
		return
	seated = value
	_update_hand_visibility()


func _update_generated(slot: String, item: Variant, visual: Dictionary) -> void:
	if worn.has(slot) and worn[slot] == item:
		return
	if generated.has(slot):
		var old: Node3D = generated[slot]
		old.hide()
		old.queue_free()
		generated.erase(slot)
	if visual.is_empty():
		return
	var left: bool = slot == "off_hand" or (slot == "main_hand" and visual.shape == "bow")
	var parent: Node3D = outfit
	if slot == "main_hand" or slot == "off_hand":
		parent = joints["ArmL" if left else "ArmR"][0]
	var model := EquipmentVisual.build(parent, slot, visual, fit_profile == "female")
	if slot == "outfit":
		model.scale *= AvatarParts.clothing_fit(fitted_parts)
	if slot == "main_hand":
		var grip := Vector3.ZERO
		if visual.shape == "bow":
			grip = Vector3(0.31, 0, 0)
		elif visual.shape == "crossbow":
			grip = Vector3(0, -0.15, 0)
		_position_weapon(model, visual.shape, grip)
	elif parent != outfit:
		model.position += Vector3(0.067, -0.39, 0.08) if left else Vector3(-0.064, -0.40, 0.018)
	generated[slot] = model


func _class_prop(item: String) -> Node3D:
	var model := Node3D.new()
	var left := item in ["steel_shield", "hunting_bow"]
	joints["ArmL" if left else "ArmR"][0].add_child(model)
	model.position = Vector3(0.067, -0.39, 0.08) if left else Vector3(-0.064, -0.40, 0.018)
	var wood := Color("#795638")
	var steel := Color("#b4c1cc")
	var gold := Color("#cc9f61")
	match item:
		"mage_staff", "healer_staff":
			_prop_box(model, Vector3(0, 0.29, 0), Vector3(0.056, 1.30, 0.056), wood)
			_prop_box(model, Vector3(0, 0.90, 0), Vector3(0.14, 0.11, 0.14), gold)
			var gem_color := Color("#81d2b1") if item == "healer_staff" else Color("#8a9df2")
			var gem := _prop_box(model, Vector3(0, 1.00, 0), Vector3(0.15, 0.15, 0.15), gem_color)
			gem.rotation.z = PI * 0.25
			_position_weapon(model, "staff", Vector3.ZERO)
		"longsword":
			_prop_box(model, Vector3.ZERO, Vector3(0.063, 0.19, 0.063), wood)
			_prop_box(model, Vector3(0, 0.11, 0), Vector3(0.27, 0.06, 0.07), gold)
			_prop_box(model, Vector3(0, 0.44, 0), Vector3(0.115, 0.61, 0.044), steel)
			_prop_box(model, Vector3(0, 0.74, 0), Vector3(0.075, 0.08, 0.044), steel).rotation.z = PI * 0.25
			_position_weapon(model, "sword", Vector3.ZERO)
		"war_axe":
			_prop_box(model, Vector3(0, 0.25, 0), Vector3(0.064, 0.74, 0.064), wood)
			_prop_box(model, Vector3(0.08, 0.56, 0), Vector3(0.23, 0.21, 0.08), steel)
			_prop_box(model, Vector3(0.20, 0.56, 0), Vector3(0.10, 0.31, 0.054), steel)
			_position_weapon(model, "axe", Vector3.ZERO)
		"steel_shield":
			for row in range(3):
				var width := 0.46 - row * 0.11
				_prop_box(model, Vector3(0, 0.17 - row * 0.16, 0.05), Vector3(width, 0.17, 0.075), steel)
			_prop_box(model, Vector3(0, 0.08, 0.11), Vector3(0.12, 0.12, 0.07), gold)
		"hunting_bow":
			var previous := Vector3(0.16, -0.52, 0)
			for index in range(1, 9):
				var y := index * 0.13 - 0.52
				var point := Vector3(0.16 + 0.26 * (1.0 - pow(y / 0.52, 2.0)), y, 0)
				var arm := _prop_box(model, (previous + point) * 0.5,
					Vector3(0.044, previous.distance_to(point) + 0.019, 0.05), wood)
				arm.rotation.z = -atan2(point.x - previous.x, point.y - previous.y)
				previous = point
			_prop_box(model, Vector3(0.16, 0, 0), Vector3(0.012, 1.04, 0.012), Color("#ddd1b6"))
			_position_weapon(model, "bow", Vector3(0.42, 0, 0))
	return model


func _prop_box(parent: Node3D, offset: Vector3, size: Vector3, tint: Color) -> MeshInstance3D:
	var mesh := BoxMesh.new()
	var material := StandardMaterial3D.new()
	material.albedo_color = tint
	return _armor_piece(parent, mesh, material, offset, size)


func _tint(model: Node3D, palette: Dictionary) -> void:
	for node in model.find_children("*", "MeshInstance3D", true, false):
		var part := node as MeshInstance3D
		for index in range(part.mesh.get_surface_count()):
			var original := part.mesh.surface_get_material(index) as StandardMaterial3D
			var tint: StandardMaterial3D
			if original and palette.has(original.resource_name):
				tint = original.duplicate() as StandardMaterial3D
				tint.albedo_color = palette[original.resource_name]
			part.set_surface_override_material(index, tint)



func _mount(limb: String, scene: PackedScene, offset: Vector3) -> Node3D:
	var item := scene.instantiate() as Node3D
	joints[limb][0].add_child(item)
	item.position = offset
	return item


func _position_pin(angles: Vector3) -> void:
	_seat_grip(props["main_hand"], Vector3(0, -0.24, 0), angles)


func _position_weapon(model: Node3D, shape: String, grip: Vector3) -> void:
	var angles := Vector3(42, 0, 42)
	if shape in ["staff", "spear", "halberd"]:
		angles = Vector3(59, 0, 36)
	elif shape == "bow":
		angles = Vector3(18, 0, -30)
	elif shape == "crossbow":
		angles = Vector3(-10, -18, 0)
	_seat_grip(model, grip, angles)


func _seat_grip(model: Node3D, grip: Vector3, angles: Vector3) -> void:
	var palm := model.get_parent().find_child("Palm*", false, false) as Node3D
	model.rotation_degrees = angles
	model.position = palm.position + Vector3(0, 0, 0.045) - model.basis * grip


func pose_for_preview() -> void:
	animate(0, 0, 0, "idle", 1)
	for joint in joints["ArmR"]:
		joint.rotation.z = -0.24
	_position_pin(Vector3(43, 0, 27))
	if is_instance_valid(meshy):
		meshy.pose(body, joints, 0, 0, idle_time)


func sit_at_table(clock: float, offset: Vector3 = Vector3.ZERO) -> void:
	set_seated(true)
	var phase := fposmod(clock, 5.6)
	var sip := smoothstep(0.24, 0.90, phase) * (1.0 - smoothstep(1.33, 1.92, phase))
	var chat := smoothstep(2.25, 2.80, phase) * (1.0 - smoothstep(4.30, 4.93, phase))
	present(offset + Vector3.DOWN * 0.31, 0.045 * sip + 0.06 * chat * sin(clock * 3.1))
	_set_joint("LegR", -1.16)
	_set_joint("LegL", -1.16)
	_set_joint("ArmR", lerpf(-0.58, -2.47, sip))
	_set_joint("ArmL", -0.54 - chat * (0.29 + 0.17 * sin(clock * 7.3)))
	for joint in joints["ArmR"]:
		joint.rotation.z = 0.56 * sip
	for joint in joints["ArmL"]:
		joint.rotation.z = -0.24 * chat * sin(clock * 5.2)
	var arm: Node3D = joints["ArmR"][0]
	var palm := arm.find_child("Palm*", false, false) as Node3D
	table_mug.basis = arm.basis.inverse() * Basis.from_euler(Vector3(-0.48 * sip, 0, 0.05))
	table_mug.position = palm.position - table_mug.basis * Vector3(-0.107, 0.052, 0)


func prepare_table_service(profile: String, apron_color: Color) -> void:
	configure(profile, {"main_hand": null, "off_hand": null, "outfit": "fine_outfit"})
	_prop_box(outfit, Vector3(0, 1.03, 0.197), Vector3(0.26, 0.34, 0.037), apron_color)
	_prop_box(outfit, Vector3(0, 0.77, 0.177), Vector3(0.35, 0.31, 0.046), apron_color)
	var arm: Node3D = joints["ArmL"][0]
	service_tray = Node3D.new()
	arm.add_child(service_tray)
	_cup_disk(service_tray, Vector3.ZERO, 0.24, 0.047, Color("#543726"))
	_make_mug(service_tray, Vector3(-0.091, 0.032, -0.058))
	_make_mug(service_tray, Vector3(0.093, 0.032, 0.045))


func carry_tray() -> void:
	_set_joint("ArmL", -1.25)
	var arm: Node3D = joints["ArmL"][0]
	var palm := arm.find_child("Palm*", false, false) as Node3D
	service_tray.basis = arm.basis.inverse()
	service_tray.position = palm.position + service_tray.basis * Vector3(0, 0.11, 0.04)


func _make_mug(parent: Node3D, offset: Vector3) -> Node3D:
	var mug := Node3D.new()
	parent.add_child(mug)
	mug.position = offset
	var wood := Color("#926143")
	_cup_disk(mug, Vector3(0, 0.066, 0), 0.072, 0.132, wood)
	_cup_disk(mug, Vector3(0, 0.016, 0), 0.075, 0.019, Color("#53392e"))
	_cup_disk(mug, Vector3(0, 0.128, 0), 0.076, 0.020, Color("#70472f"))
	_cup_disk(mug, Vector3(0, 0.139, 0), 0.063, 0.015, Color("#e6c991"))
	_prop_box(mug, Vector3(-0.108, 0.055, 0), Vector3(0.025, 0.079, 0.036), wood)
	for height in [0.020, 0.091]:
		_prop_box(mug, Vector3(-0.089, height, 0), Vector3(0.046, 0.022, 0.037), wood)
	return mug


func _cup_disk(parent: Node3D, offset: Vector3, radius: float, height: float, tint: Color) -> void:
	var mesh := CylinderMesh.new()
	mesh.top_radius = radius
	mesh.bottom_radius = radius
	mesh.height = height
	mesh.radial_segments = 9
	var material := StandardMaterial3D.new()
	material.albedo_color = tint
	_armor_piece(parent, mesh, material, offset, Vector3.ONE)


func animate(delta: float, distance: float, speed: float, action: String, elapsed: float) -> void:
	if fit_profile.is_empty():
		return
	idle_time += delta
	gait_phase = fposmod(gait_phase + distance / 1.42, 1.0)
	gait_weight = lerpf(gait_weight, smoothstep(0.08, 1.45, speed), 1.0 - exp(-delta * 12.0))
	var swing := sin(gait_phase * TAU)
	var breath := sin(idle_time * 3.5)
	visual_height = gait_weight * (0.024 - 0.025 * cos(gait_phase * TAU * 2.0))
	var right_arm := lerpf(0.08 + breath * 0.025, -swing * 0.35, gait_weight)
	var left_arm := lerpf(0.13 - breath * 0.025, swing * 0.30, gait_weight)

	if elapsed < 0.65:
		active_action = action
	var action_target := 1.0 if elapsed < 0.53 and active_action != "idle" else 0.0
	action_weight = lerpf(action_weight, action_target, 1.0 - exp(-delta * 15.0))
	var action_arms := _action_arms(active_action, minf(elapsed, 0.65))
	for model in [body, outfit]:
		model.position = Vector3.UP * visual_height
		model.rotation.x = 0.0
	for limb in ["ArmR", "ArmL"]:
		for joint in joints[limb]:
			joint.rotation.z = 0.0
	_set_joint("ArmR", lerpf(right_arm, action_arms.x, action_weight))
	_set_joint("ArmL", lerpf(left_arm, action_arms.y, action_weight))
	_set_foot("LegR", gait_phase)
	_set_foot("LegL", fposmod(gait_phase + 0.5, 1.0))


func _set_foot(limb: String, phase: float) -> void:
	# Move the planted foot back at the rate the root advances. During
	# the other half of the cycle, lift the boot and bring it forward.
	var fore_aft := 0.355 - phase * 1.42
	var lift := 0.0
	if phase >= 0.5:
		var swing := (phase - 0.5) * 2.0
		fore_aft = lerpf(-0.355, 0.355, smoothstep(0.0, 1.0, swing))
		lift = sin(swing * PI) * 0.17
	var angle := -asin(fore_aft * gait_weight / 0.55)
	var height := 0.64 - visual_height - 0.55 * (1.0 - cos(angle)) + lift * gait_weight
	for joint in joints[limb]:
		joint.rotation.x = angle
		joint.position.y = height


func _action_arms(action: String, elapsed: float) -> Vector2:
	match action:
		"attack", "strike", "magic":
			var swing := smoothstep(0.12, 0.29, elapsed) * (1.0 - smoothstep(0.33, 0.55, elapsed))
			var windup := smoothstep(0.0, 0.12, elapsed) * (1.0 - smoothstep(0.12, 0.28, elapsed))
			return Vector2(0.87 * windup - 1.89 * swing, -0.26 - 0.35 * swing)
		"shoot":
			var draw := smoothstep(0.0, 0.18, elapsed) * (1.0 - smoothstep(0.28, 0.55, elapsed))
			return Vector2(-0.8 * draw, -1.43 * draw)
		"talk":
			return Vector2(-0.31 + sin(elapsed * 18.0) * 0.27, -0.19)
		"defend":
			return Vector2(-0.12, -0.72)
		"potion", "first_aid":
			return Vector2(-0.85, 0.13)
		"distract":
			return Vector2(-0.47, -0.60 + sin(elapsed * 12.0) * 0.22)
		"flee":
			return Vector2(-0.42, 0.32)
		_:
			return Vector2(0.08, 0.13)


func present(offset: Vector3, lean: float) -> void:
	# Offsets are presentation only, so the ring and route stay grounded.
	var local := basis.inverse() * offset
	for model in [body, outfit]:
		model.position = local + Vector3.UP * visual_height
		model.rotation.x = lean


func prayer_pose(weight: float, time: float) -> void:
	for model in [body, outfit]:
		model.position.y -= 0.27 * weight
		model.rotation.x = (0.29 + sin(time * 6.0) * 0.045) * weight
	for limb in ["ArmR", "ArmL"]:
		for joint in joints[limb]:
			joint.rotation.x = lerpf(joint.rotation.x, -1.00, weight)
			joint.rotation.z = (0.54 if limb == "ArmR" else -0.54) * weight
	for limb in ["LegR", "LegL"]:
		for joint in joints[limb]:
			joint.rotation.x = lerpf(joint.rotation.x, -0.97, weight)


func _set_joint(limb: String, angle: float) -> void:
	for node in joints[limb]:
		node.rotation.x = angle
