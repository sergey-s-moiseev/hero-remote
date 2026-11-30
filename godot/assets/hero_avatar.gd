extends Node3D

const EquipmentVisual = preload("res://equipment_visuals.gd")
const EquipmentFit = preload("res://equipment_fit.gd")
const CatalogHero = preload("res://assets/catalog_hero.gd")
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
const LIMBS := ["ArmR", "ArmL", "LegR", "LegL"]
const STARTER_GEAR := {"main_hand": "rolling_pin", "off_hand": "pot_lid", "outfit": "starter_outfit"}
const SLEEP_GEAR := {"main_hand": null, "off_hand": null, "outfit": null, "accessory": null}
const FIXED_HAND_GEAR := {
	"rolling_pin": ["rolling_pin", "#c5914a", "#533624", 1.0],
	"fine_rolling_pin": ["rolling_pin", "#b9793f", "#66432d", 1.0],
	"ironbound_rolling_pin": ["rolling_pin", "#705644", "#a3a5a1", 1.0],
	"pot_lid": ["pot_lid", "#9da3a6", "#ad7d50", 1.0],
	"mage_staff": ["staff", "#776591", "#9da9f2", 1.0],
	"healer_staff": ["staff", "#6a9d81", "#91cbaa", 1.0],
	"war_axe": ["axe", "#8a9391", "#82735e", 1.0],
	"longsword": ["sword", "#bcc3ca", "#bd9859", 1.06],
	"hunting_bow": ["bow", "#a77546", "#a78369", 1.0],
	"steel_shield": ["kite_shield", "#aab1b8", "#ae986c", 1.0],
}
const UPRIGHT_HAND_GEAR := ["crossbow", "pot_lid", "round_shield", "bone_shield", "kite_shield",
	"tower_shield", "tome", "focus", "lantern", "basket", "herbs"]
const TWO_HANDED_MELEE := ["double_axe", "halberd"]
const OUTFIT_FINISHES := {
	"fine_outfit": {"cloth": Color("#397264"), "hem": Color("#edc477")},
	"guard_outfit": {"cloth": Color("#34546e"), "hem": Color("#e4b66e"), "pants": Color("#3e4659")},
	"mage_robe": {"cloth": Color("#55578e"), "hem": Color("#b4d2ef"), "pants": Color("#49476b")},
	"healer_robe": {"cloth": Color("#ded4b7"), "hem": Color("#5b9678"), "pants": Color("#716751")},
	"plate_armor": {"cloth": Color("#4e515b"), "hem": Color("#8c9094"), "pants": Color("#414952")},
	"paladin_plate": {"cloth": Color("#693d42"), "hem": Color("#d8b679"), "pants": Color("#554744")},
	"leather_armor": {"cloth": Color("#70503a"), "hem": Color("#ac8661"), "pants": Color("#4e5140")},
}
const OUTFIT_STYLES := {
	"starter_outfit": "workwear", "fine_outfit": "scholar", "guard_outfit": "guard",
	"mage_robe": "scholar", "healer_robe": "healer", "plate_armor": "plate",
	"paladin_plate": "plate", "leather_armor": "scout",
}
const SHAPE_STYLES := {
	"vest": "vest", "quilt": "quilt", "leather": "leather", "coat": "coat", "robe": "robe",
	"scales": "scales", "mail": "mail", "lamellar": "lamellar", "brigandine": "brigandine", "plate": "plate",
}
const BASE_LAYER := {"cloth": Color("#cfc3ad"), "pants": Color("#88776b")}

var fit_profile := ""
var fitted_parts := {}
var body: Node3D
var outfit: Node3D
var meshy: MeshyHero
var prototype_outfit: Array[Node] = []
var joints := {}
var armor_pieces: Array[MeshInstance3D] = []
var robe_panels := {}
var worn := {}
var generated := {}
var ranged_weapon := false
var holding_bow := false
var holding_two_handed := false
var holding_two_handed_melee := false
var carrying_shield := false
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
	if fitted_parts.get("model") in ["meshy", "catalog"] or CatalogHero.available(fit_profile):
		meshy = MeshyHero.new()
		add_child(meshy)
		meshy.configure(fit_profile, fitted_parts)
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
	worn.clear()
	generated.clear()
	armor_pieces.clear()
	robe_panels.clear()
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


func _armor_piece(parent: Node3D, mesh: Mesh, material: Material, offset: Vector3, size: Vector3) -> MeshInstance3D:
	var part := MeshInstance3D.new()
	part.mesh = mesh
	part.material_override = material
	part.position = offset
	part.scale = size
	parent.add_child(part)
	return part


func _apply_equipment(equipment: Dictionary, details: Dictionary) -> void:
	var weapon_detail: Dictionary = details.get("main_hand", {})
	var weapon: Variant = equipment.get("main_hand", STARTER_GEAR.main_hand) if weapon_detail.get("usable", true) else null
	var shield: Variant = equipment.get("off_hand", STARTER_GEAR.off_hand)
	var clothing: Variant = equipment.get("outfit", STARTER_GEAR.outfit)
	var accessory: Variant = equipment.get("accessory")
	var weapon_visual := _hand_visual(weapon, weapon_detail.get("visual", {})) if weapon != null else {}
	var shield_visual := _hand_visual(shield, details.get("off_hand", {}).get("visual", {}))
	var outfit_visual: Dictionary = details.get("outfit", {}).get("visual", {})
	var palette: Dictionary = BASE_LAYER if clothing == null else OUTFIT_FINISHES.get(clothing, {})
	if outfit_visual.has("color"):
		var cloth := Color(outfit_visual.color)
		palette = {"cloth": cloth, "hem": Color(outfit_visual.accent), "pants": cloth.darkened(0.30)}
	var style: String = outfit_visual.get("style",
		OUTFIT_STYLES.get(clothing, SHAPE_STYLES.get(outfit_visual.get("shape"), "")))
	var fitted := is_instance_valid(meshy) and meshy.dress(style, palette)
	var weapon_shape: String = weapon_visual.get("shape", "")
	holding_bow = weapon_shape == "bow"
	holding_two_handed_melee = weapon_shape in TWO_HANDED_MELEE
	holding_two_handed = weapon_visual.get("two_handed", holding_two_handed_melee or holding_bow or weapon_shape == "crossbow")
	var is_shield: bool = shield_visual.get("shape", "") in EquipmentVisual.SHIELDS
	carrying_shield = is_shield and not holding_two_handed
	ranged_weapon = weapon_shape in ["bow", "crossbow", "sling"]
	if not worn.has("outfit") or worn.outfit != clothing or worn.get("palette") != palette:
		outfit.show()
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
	_update_generated("off_hand", shield if not holding_two_handed or is_shield else null, shield_visual, holding_two_handed)
	_update_generated("outfit", clothing, outfit_visual)
	if generated.has("outfit"):
		generated.outfit.visible = not fitted
	_update_generated("accessory", accessory, details.get("accessory", {}).get("visual", {}))
	worn.outfit = clothing
	worn.palette = palette
	_update_hand_visibility()
	if is_instance_valid(meshy):
		for part in prototype_outfit:
			part.hide()
		for piece in armor_pieces:
			piece.hide()
		for robes in robe_panels:
			for panel in robe_panels[robes]:
				panel.hide()


func _process(_delta: float) -> void:
	if not is_visible_in_tree():
		return
	if is_instance_valid(meshy):
		meshy.pose(body, joints, gait_phase, gait_weight, idle_time)
		var accessory: Node3D = generated.get("accessory")
		if accessory and accessory.has_meta("collar_chain"):
			var rig: Skeleton3D = meshy.skeleton
			var collar := outfit.to_local(rig.to_global(rig.get_bone_global_pose(rig.find_bone("head")).origin))
			accessory.position = collar + Vector3(0, -0.025, 0.14) + EquipmentFit.offset(accessory.get_meta("fit"))
		if holding_two_handed_melee and not seated:
			_align_two_handed_weapon(generated.main_hand)
	if carrying_shield and not seated:
		_align_shield(generated.off_hand)


func _align_shield(shield: Node3D) -> void:
	var torso := body.global_basis.orthonormalized()
	var from_torso := shield.global_position - body.global_position
	var outward := from_torso.slide(torso.y)
	if outward.length_squared() < .0001:
		outward = torso.x
	outward = outward.normalized()
	var facing := Basis(torso.y.cross(outward), torso.y, outward)
	var grip := shield.get_parent_node_3d().global_basis.orthonormalized()
	shield.basis = (grip.transposed() * facing * Basis.from_euler(EquipmentFit.angles(shield.get_meta("fit")))) \
		.scaled_local(shield.scale)


func _align_two_handed_weapon(weapon: Node3D) -> void:
	var grip := weapon.get_parent_node_3d().global_basis.orthonormalized()
	var other: Node3D = meshy.hand_sockets.L
	var shaft := (other.global_position - weapon.global_position).normalized()
	if shaft.is_zero_approx():
		return
	var face := grip.z.slide(shaft).normalized()
	if face.is_zero_approx():
		face = grip.y.slide(shaft).normalized()
	weapon.basis = (grip.transposed() * Basis(shaft.cross(face), shaft, face)
		* Basis.from_euler(EquipmentFit.angles(weapon.get_meta("fit")))).scaled_local(weapon.scale)


func _update_hand_visibility() -> void:
	for slot in ["main_hand", "off_hand"]:
		if generated.has(slot):
			generated[slot].visible = not seated
	if is_instance_valid(meshy) and meshy.catalog:
		var right_hand: Node3D = generated.get("main_hand")
		var curl := 1.38 if right_hand != null and right_hand.has_meta("axe_grip") else 1.0
		meshy.catalog.grip("R", not seated and right_hand != null and not holding_bow, curl)
		meshy.catalog.grip("L", not seated and (holding_two_handed or generated.has("off_hand")))
	table_mug.visible = seated


func set_seated(value: bool) -> void:
	if seated == value:
		return
	seated = value
	_update_hand_visibility()


func _hand_visual(item: Variant, visual: Dictionary) -> Dictionary:
	if not visual.is_empty() or not FIXED_HAND_GEAR.has(item):
		return visual
	var spec: Array = FIXED_HAND_GEAR[item]
	var entry := {"shape": spec[0], "color": spec[1], "accent": spec[2], "scale": spec[3], "level": 1}
	if item in ["fine_rolling_pin", "ironbound_rolling_pin"]:
		entry["asset"] = item
	return entry


func _update_generated(slot: String, item: Variant, visual: Dictionary, stowed: bool = false) -> void:
	var key := [item, visual, stowed]
	var key_name := slot + "_mesh"
	if worn.get(key_name) == key:
		return
	worn[key_name] = key
	if generated.has(slot):
		var old: Node3D = generated[slot]
		old.hide()
		old.queue_free()
		generated.erase(slot)
	var shape: String = visual.get("shape", "")
	if item == null or shape.is_empty():
		return
	var parent := outfit
	var held := slot in ["main_hand", "off_hand"] and not stowed
	var side := "L" if slot == "off_hand" or shape == "bow" else "R"
	if held:
		parent = meshy.hand_sockets[side] if is_instance_valid(meshy) else joints["Arm" + side][0]
	var model := EquipmentVisual.build(parent, slot, visual, fit_profile == "female")
	if held:
		_mount_gripped_item(model, side, shape)
	elif stowed:
		var back_offset := EquipmentVisual.SHIELD_CLEARANCE - .276 if shape in EquipmentVisual.SHIELDS else -.24
		model.position = Vector3(0, .99, back_offset) * EquipmentFit.body_size(fit_profile)
		model.rotation = Vector3(0, PI, .13)
		if not model.has_meta("textured"):
			model.position -= model.basis * EquipmentVisual.procedural_grip(shape)
	elif slot == "outfit":
		model.scale *= AvatarParts.clothing_fit(fitted_parts)
	generated[slot] = model
	if slot == "outfit":
		return
	if slot == "accessory":
		model.position *= EquipmentFit.body_size(fit_profile)
		if shape == "chain" and model.has_meta("textured") and is_instance_valid(meshy):
			model.set_meta("collar_chain", true)
			model.rotation.x = 0.56
	model.set_meta("fit_base", model.transform)
	EquipmentFit.settle(model, EquipmentFit.item_key(fit_profile, slot, shape, visual.get("asset", shape), stowed),
		EquipmentFit.item_key(fit_profile, slot, shape, "", stowed))


func refit(target := "") -> void:
	# Re-reads the corrections: the fitting room changes them while the avatar stands.
	var slot := target.trim_suffix("/stowed")
	var items := ["main_hand", "off_hand", "accessory"]
	if target.is_empty() or slot in items:
		for entry in (items if target.is_empty() else [slot]):
			if generated.has(entry):
				EquipmentFit.settle(generated[entry], generated[entry].get_meta("fit_key"),
					generated[entry].get_meta("fit_fallback"))
	if is_instance_valid(meshy) and (target.is_empty() or slot not in items):
		meshy.refit(target)


func _mount_gripped_item(model: Node3D, side: String, shape: String) -> void:
	var forward := Vector3.RIGHT if side == "L" else Vector3.LEFT
	var up := Vector3.DOWN
	var basis := Basis()
	var origin := Vector3.ZERO
	if not is_instance_valid(meshy):
		var palm := model.get_parent().find_child("Palm*", false, false) as Node3D
		origin = palm.position
		forward = Vector3.BACK
		up = Vector3.UP
	if shape == "bow":
		basis = Basis(forward, up, forward.cross(up))
	elif shape in UPRIGHT_HAND_GEAR:
		basis = Basis(up.cross(forward), up, forward)
	else:
		var blade := (forward + Vector3.BACK * (0.06 if shape == "axe" else 0.22) if is_instance_valid(meshy)
			else forward + up * 0.23).normalized()
		var face := Vector3.BACK if is_instance_valid(meshy) else Vector3.RIGHT
		var other := blade.cross(face).normalized()
		basis = Basis(other, blade, other.cross(blade))
	if shape == "sling":
		# The fitted pouch is on -Y, while the procedural sling opens toward +Y.
		var turn := PI / 2 if model.has_meta("textured") else -PI / 2
		basis *= Basis(Vector3.BACK, turn if is_instance_valid(meshy) else -turn)
	if shape == "axe":
		model.set_meta("axe_grip", true)
		if model.has_meta("textured"):
			# The single blade is on the opposite side from the procedural blade.
			basis *= Basis(Vector3.UP, PI)
		if is_instance_valid(meshy):
			# The shaft crosses the curl of the fingers, just inside the palm.
			origin += Vector3(0, -0.029, 0.030)
	var grip := Vector3.ZERO if model.has_meta("textured") else EquipmentVisual.procedural_grip(shape)
	var rotated := basis.scaled_local(model.scale)
	model.transform = Transform3D(rotated, origin - rotated * grip)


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



func pose_for_preview() -> void:
	animate(0, 0, 0, "idle", 1)
	for joint in joints["ArmR"]:
		joint.rotation.z = -0.24
	if is_instance_valid(meshy):
		meshy.pose(body, joints, 0, 0, idle_time)


func sit_at_table(clock: float, offset: Vector3 = Vector3.ZERO, drinking := true) -> void:
	set_seated(true)
	table_mug.visible = drinking
	var phase := fposmod(clock, 5.6)
	var sip := smoothstep(0.24, 0.90, phase) * (1.0 - smoothstep(1.33, 1.92, phase)) if drinking else 0.0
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


func card_game_pose(clock: float, offset: Vector3, seat: int) -> void:
	sit_at_table(0.0, offset, false)
	var timing := clock - seat / 3.0
	var deal := smoothstep(0.27, 0.67, timing) * (1.0 - smoothstep(1.12, 1.44, timing))
	var reveal := smoothstep(1.85, 2.27, timing) * (1.0 - smoothstep(2.52, 2.91, timing))
	var collect := smoothstep(7.73, 8.43, timing) * (1.0 - smoothstep(9.04, 9.38, timing))
	var reach := maxf(deal * 0.68, maxf(reveal, collect))
	present(offset + Vector3.DOWN * 0.31, -0.14 * reach)
	_set_joint("ArmR", -0.58 - 0.76 * reach)
	_set_joint("ArmL", -0.54 - 0.23 * collect)
	for joint in joints["ArmR"]:
		joint.rotation.z = 0.19 * reach


func prepare_table_service(look: Dictionary, apron_color: Color) -> void:
	configure(look.gender, look.equipment, look.equipment_details, false, look.appearance)
	_prop_box(outfit, Vector3(0, 0.85, 0.17), Vector3(0.25, 0.27, 0.025), apron_color)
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
	if not seated:
		if carrying_shield:
			left_arm -= .58
		elif holding_bow:
			left_arm -= .72

	if elapsed < 0.65:
		active_action = action
	var action_target := 1.0 if elapsed < 0.53 and active_action != "idle" else 0.0
	action_weight = lerpf(action_weight, action_target, 1.0 - exp(-delta * 15.0))
	var action_arms := _action_arms(active_action, minf(elapsed, 0.65))
	if carrying_shield and not seated:
		action_arms.y = minf(action_arms.y, -.52)
	for model in [body, outfit]:
		model.position = Vector3.UP * visual_height
		model.rotation.x = 0.0
	for limb in ["ArmR", "ArmL"]:
		for joint in joints[limb]:
			joint.rotation.z = 0.0
	_set_joint("ArmR", lerpf(right_arm, action_arms.x, action_weight))
	_set_joint("ArmL", lerpf(left_arm, action_arms.y, action_weight))
	if holding_two_handed_melee and not seated:
		var carry_angle := -1.13 if int(fitted_parts.get("torso", 0)) == 2 else -0.97
		var swing_arm := lerpf(carry_angle, minf(carry_angle + .06, action_arms.x), action_weight)
		_set_joint("ArmR", swing_arm)
		_set_joint("ArmL", swing_arm - .13)
		for joint in joints.ArmR:
			joint.rotation.z = .43
		for joint in joints.ArmL:
			joint.rotation.z = -.43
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
