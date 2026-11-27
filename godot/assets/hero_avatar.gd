extends Node3D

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
const WEAPON_FINISHES := {
	"fine_rolling_pin": {"maple": Color("#a76334"), "dark_wood": Color("#d5a653")},
	"ironbound_rolling_pin": {"dark_wood": Color("#754c32")},
}
const OUTFIT_FINISHES := {
	"fine_outfit": {"cloth": Color("#397264"), "hem": Color("#edc477")},
	"guard_outfit": {"cloth": Color("#34546e"), "hem": Color("#e4b66e"), "pants": Color("#3e4659")},
}
const BASE_LAYER := {"cloth": Color("#cfc3ad"), "pants": Color("#88776b")}

var fit_profile := ""
var body: Node3D
var outfit: Node3D
var joints := {}
var props := {}
var armor_pieces: Array[MeshInstance3D] = []
var weapon_bands: Array[MeshInstance3D] = []
var worn := {}
var gait_phase := 0.0
var gait_weight := 0.0
var idle_time := 0.0
var action_weight := 0.0
var active_action := "idle"
var visual_height := 0.0


func configure(profile: String, equipment: Dictionary = STARTER_GEAR) -> void:
	var requested := profile if BODIES.has(profile) else "male"
	if requested != fit_profile:
		_fit_body(requested)
	_apply_equipment(equipment)


func _fit_body(requested: String) -> void:
	if is_instance_valid(body):
		remove_child(body)
		body.queue_free()
		remove_child(outfit)
		outfit.queue_free()
	fit_profile = requested
	body = BODIES[fit_profile].instantiate() as Node3D
	outfit = OUTFITS[fit_profile].instantiate() as Node3D
	add_child(body)
	add_child(outfit)
	for limb in LIMBS:
		joints[limb] = [
			body.find_child(limb, true, false) as Node3D,
			outfit.find_child(limb, true, false) as Node3D,
		]
	props["main_hand"] = _mount("ArmR", ROLLING_PIN, Vector3(-0.064, -0.40, 0.018))
	props["off_hand"] = _mount("ArmL", POT_LID, Vector3(0.067, -0.38, 0.084))
	var pin: Node3D = props["main_hand"]
	_position_pin(Vector3(75.0, 0.0, -8.0))
	worn.clear()
	armor_pieces.clear()
	weapon_bands.clear()
	var iron := StandardMaterial3D.new()
	iron.albedo_color = Color("#8293a2")
	iron.metallic = 0.36
	iron.roughness = 0.42
	var breastplate := SphereMesh.new()
	breastplate.radius = 0.5
	breastplate.height = 1.0
	var female := fit_profile == "female"
	var chest_center := Vector3(0, 1.057, 0.164) if female else Vector3(0, 1.04, 0.116)
	armor_pieces.append(_armor_piece(outfit, breastplate, iron, chest_center,
		Vector3(0.37, 0.43, 0.239 if female else 0.19)))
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


func _apply_equipment(equipment: Dictionary) -> void:
	var weapon: Variant = equipment.get("main_hand", STARTER_GEAR.main_hand)
	var shield: Variant = equipment.get("off_hand", STARTER_GEAR.off_hand)
	var clothing: Variant = equipment.get("outfit", STARTER_GEAR.outfit)
	if not worn.has("main_hand") or worn.main_hand != weapon:
		var pin: Node3D = props["main_hand"]
		pin.visible = weapon == "rolling_pin" or WEAPON_FINISHES.has(weapon)
		_tint(pin, WEAPON_FINISHES.get(weapon, {}))
		for band in weapon_bands:
			band.visible = weapon == "ironbound_rolling_pin"
	if not worn.has("outfit") or worn.outfit != clothing:
		outfit.visible = clothing == null or clothing == "starter_outfit" or OUTFIT_FINISHES.has(clothing)
		_tint(outfit, BASE_LAYER if clothing == null else OUTFIT_FINISHES.get(clothing, {}))
		for node in outfit.find_children("*", "MeshInstance3D", true, false):
			var part := node as MeshInstance3D
			var original := part.mesh.surface_get_material(0)
			part.visible = clothing != null or (original != null and BASE_LAYER.has(original.resource_name))
		for piece in armor_pieces:
			piece.visible = clothing == "guard_outfit"
	props["off_hand"].visible = shield == "pot_lid"
	worn = {"main_hand": weapon, "outfit": clothing}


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
	var pin: Node3D = props["main_hand"]
	pin.rotation_degrees = angles
	# Совмещаем нижнюю рукоять скалки с ладонью.
	pin.position = Vector3(-0.064, -0.40, 0.018) - pin.basis * Vector3(0.0, -0.24, 0.0)


func pose_for_preview() -> void:
	animate(0, 0, 0, "idle", 1)
	for joint in joints["ArmR"]:
		joint.rotation.z = -0.24
	_position_pin(Vector3(43, 0, 27))


func sit_at_table() -> void:
	present(Vector3.DOWN * 0.31, 0)
	_set_joint("LegR", -1.16)
	_set_joint("LegL", -1.16)
	_set_joint("ArmR", -0.48)
	_set_joint("ArmL", -0.54)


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
		"talk":
			return Vector2(-0.31 + sin(elapsed * 18.0) * 0.27, -0.19)
		"defend":
			return Vector2(-0.12, -0.72)
		"potion":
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
