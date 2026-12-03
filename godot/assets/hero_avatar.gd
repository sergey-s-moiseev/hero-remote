extends Node3D

signal equipment_set_completed

const GearSetEffect = preload("res://assets/gear/gear_set_effect.gd")
const ActorScale = preload("res://actor_scale.gd")

const EquipmentVisual = preload("res://equipment_visuals.gd")
const EquipmentFit = preload("res://equipment_fit.gd")
const WorkProps = preload("res://assets/npc_props.gd")
const CatalogHero = preload("res://assets/catalog_hero.gd")
const AvatarParts = preload("res://assets/avatar_parts.gd")
const MeshyHero = preload("res://assets/meshy_hero.gd")
const AnimationSet = preload("res://assets/animation_set.gd")
const PoseMixer = preload("res://assets/pose_mixer.gd")
const SOAKED := preload("res://assets/environment/soaked_clothing.gdshader")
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
const SLEEP_GEAR := {"main_hand": null, "off_hand": null, "outfit": null, "accessory": null,
	"head": null, "back": null}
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
const ROUND_SECONDS := 0.95

static var ANIMATION := "mixamo"

var fit_profile := ""
var full_catalog := true
var _catalog_directory := ""
var fitted_parts := {}
var body: Node3D
var outfit: Node3D
var meshy: MeshyHero
var prototype_outfit: Array[Node] = []
var joints := {}
var armor_pieces: Array[Node3D] = []
var robe_panels := {}
var worn := {}
var generated := {}
var found_item: Node3D
var found_age := 0.0
var soaked_overlay: ShaderMaterial
var soaked_parts: Array[MeshInstance3D] = []
var ranged_weapon := false
var holding_bow := false
var holding_two_handed := false
var holding_two_handed_melee := false
var carrying_shield := false
var shield_guard := 0.0
var seated := false
var table_mug: Node3D
var service_tray: Node3D
var gait_phase := 0.0
var gait_weight := 0.0
var idle_time := 0.0
var motion_frozen := false
var action_weight := 0.0
var active_action := "idle"
var visual_height := 0.0
var _activity := "idle"
var _activity_context: Dictionary = {}
var _actor_seed := 0
var _mix_action := "idle"
var _mix_elapsed := 1.0
var _round_serial := 0
var _anchor_offset := Vector3.ZERO
var _anchor_height := AnimationSet.SEAT_HIPS_HEIGHT
var _anchor_lean := 0.0
var _has_anchor := false
var _anchor_releasing := false
var _held_props: Dictionary = {}
var _placed_props: Array[Node3D] = []
var _linked_prop: Node3D
var _link_anchor := Vector3.ZERO
var speaking := false
var _smile_time := 0.0
var _pendant_movement := 0.0
var _set_effect: GearSetEffect


func configure(profile: String, equipment: Dictionary = STARTER_GEAR, details: Dictionary = {},
		sleeping: bool = false, appearance: Dictionary = {}, level := 1.0) -> void:
	var requested := profile if BODIES.has(profile) else "male"
	var build := int(appearance.get("torso", 0))
	var directory := CatalogHero.directory_for(requested, build, full_catalog)
	if requested != fit_profile or appearance != fitted_parts or directory != _catalog_directory:
		_catalog_directory = directory
		_fit_body(requested, appearance)
	_apply_equipment(SLEEP_GEAR if sleeping else equipment, {} if sleeping else details)
	set_level(level)


func set_level(level: float) -> void:
	var size := ActorScale.for_level(level)
	if not is_equal_approx(scale.x, size):
		scale = Vector3.ONE * size


func _fit_body(requested: String, appearance: Dictionary) -> void:
	clear_props()
	_mix_action = "idle"
	_mix_elapsed = 1.0
	shield_guard = 0.0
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
	if fitted_parts.get("model") in ["meshy", "catalog"] or CatalogHero.available(fit_profile, int(fitted_parts.get("torso", 0))):
		meshy = MeshyHero.new()
		add_child(meshy)
		meshy.configure(fit_profile, fitted_parts, _catalog_directory)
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
	if is_instance_valid(meshy):
		return
	for robes in ["mage_robe", "healer_robe"]:
		var panels: Array[Node3D] = []
		for limb in ["LegR", "LegL"]:
			var panel := WorkProps.asset(joints[limb][1], &"fallback-robe-panel", Vector3(0, -0.16, 0.013))
			_finish_prop_fabric(panel, OUTFIT_FINISHES[robes].cloth)
			panels.append(panel)
		robe_panels[robes] = panels
	var female := fit_profile == "female"
	var torso_fit := AvatarParts.clothing_fit(fitted_parts)
	var chest_center := Vector3(0, 1.057, 0.164) if female else Vector3(0, 1.04, 0.116)
	armor_pieces.append(_armor_piece(outfit, chest_center * torso_fit,
		Vector3(0.37, 0.43, 0.239 if female else 0.19) * torso_fit))
	for limb in ["ArmR", "ArmL"]:
		armor_pieces.append(_armor_piece(joints[limb][1],
			Vector3(-0.025 if limb == "ArmR" else 0.025, -0.043, 0.015), Vector3(0.27, 0.19, 0.24)))


func _armor_piece(parent: Node3D, offset: Vector3, size: Vector3) -> Node3D:
	var part := WorkProps.asset(parent, &"fallback-breastplate", offset)
	part.scale = size
	return part


func _finish_prop_fabric(model: Node3D, color: Color) -> void:
	for part: MeshInstance3D in model.find_children("*", "MeshInstance3D", true, false):
		for index in part.mesh.get_surface_count():
			var source := part.get_active_material(index) as StandardMaterial3D
			if source:
				var fabric := source.duplicate() as StandardMaterial3D
				fabric.albedo_color *= color
				part.set_surface_override_material(index, fabric)


func _apply_equipment(equipment: Dictionary, details: Dictionary) -> void:
	var weapon_detail: Dictionary = details.get("main_hand", {})
	var weapon: Variant = equipment.get("main_hand", STARTER_GEAR.main_hand) if weapon_detail.get("usable", true) else null
	var shield: Variant = equipment.get("off_hand", STARTER_GEAR.off_hand)
	var clothing: Variant = equipment.get("outfit", STARTER_GEAR.outfit)
	var accessory: Variant = equipment.get("accessory")
	var shield_detail: Dictionary = details.get("off_hand", {})
	var outfit_detail: Dictionary = details.get("outfit", {})
	var accessory_detail: Dictionary = details.get("accessory", {})
	var weapon_visual := _visual_with_rarity(_hand_visual(weapon, weapon_detail.get("visual", {})), weapon_detail)
	var shield_visual := _visual_with_rarity(_hand_visual(shield, shield_detail.get("visual", {})), shield_detail)
	var outfit_visual := _visual_with_rarity(outfit_detail.get("visual", {}), outfit_detail)
	var palette: Dictionary = BASE_LAYER if clothing == null else OUTFIT_FINISHES.get(clothing, {})
	if outfit_visual.has("color"):
		var cloth := Color(outfit_visual.color)
		palette = {"cloth": cloth, "hem": Color(outfit_visual.accent), "pants": cloth.darkened(0.30)}
	if clothing != null and outfit_detail.has("rarity"):
		palette = palette.duplicate()
		palette["rarity"] = outfit_detail.rarity
		if outfit_detail.has("set"):
			palette["set"] = outfit_detail.set
	var style: String = outfit_visual.get("style",
		OUTFIT_STYLES.get(clothing, SHAPE_STYLES.get(outfit_visual.get("shape"), "")))
	var fitted := is_instance_valid(meshy) and meshy.dress(style, palette)
	var weapon_shape: String = weapon_visual.get("shape", "")
	holding_bow = weapon_shape == "bow"
	holding_two_handed = weapon_visual.get("two_handed",
		weapon_shape in TWO_HANDED_MELEE or holding_bow or weapon_shape == "crossbow")
	ranged_weapon = weapon_visual.get("ranged", weapon_shape in ["bow", "crossbow", "sling"])
	holding_two_handed_melee = holding_two_handed and not ranged_weapon
	var is_shield: bool = shield_visual.get("guard", shield_visual.get("shape", "") in EquipmentVisual.SHIELDS)
	carrying_shield = is_shield and not holding_two_handed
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
	_update_generated("outfit", null if fitted else clothing, outfit_visual)
	_update_generated("accessory", accessory, _visual_with_rarity(accessory_detail.get("visual", {}), accessory_detail))
	for slot in ["head", "back"]:
		var detail: Dictionary = details.get(slot, {})
		_update_generated(slot, equipment.get(slot), _visual_with_rarity(detail.get("visual", {}), detail))
	_update_generated("off_hand", shield if not holding_two_handed or is_shield else null, shield_visual, holding_two_handed)
	_show_hair(not generated.has("head"))
	if not _set_effect:
		for detail: Dictionary in details.values():
			if detail.has("set"):
				_set_effect = GearSetEffect.new()
				add_child(_set_effect)
				break
	if _set_effect and _set_effect.sync(details) and not EquipmentVisual.less_motion_enabled():
		equipment_set_completed.emit()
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


func _visual_with_rarity(visual: Dictionary, detail: Dictionary) -> Dictionary:
	if visual.is_empty() or not detail.has("rarity"):
		return visual
	var result := visual.duplicate()
	result["rarity"] = detail.rarity
	if detail.has("set"):
		result["set"] = detail.set
	return result


func _process(delta: float) -> void:
	if not is_visible_in_tree():
		return
	var guarding := _activity == "combat" or (_mix_action in ["defend", "assist_guard"] and _mix_elapsed < 0.85)
	shield_guard = move_toward(shield_guard, float(carrying_shield and not seated and guarding), delta * 5.0)
	if is_instance_valid(meshy):
		if uses_mixamo():
			_mix_pose(delta)
		else:
			meshy.pose(body, joints, gait_phase, gait_weight, idle_time)
		var accessory: Node3D = generated.get("accessory")
		if accessory and accessory.has_meta("collar_chain"):
			var rig: Skeleton3D = meshy.skeleton
			var collar := outfit.to_local(rig.to_global(rig.get_bone_global_pose(rig.find_bone("head")).origin))
			accessory.position = collar + Vector3(0, -0.025, 0.14) + EquipmentFit.offset(accessory.get_meta("fit"))
		elif accessory and accessory.has_meta("trough_pendant"):
			_sway_pendant(accessory)
		if holding_two_handed_melee and not seated:
			_align_two_handed_weapon(generated.main_hand)
	if carrying_shield and not seated:
		_align_shield(generated.off_hand)


func _align_shield(shield: Node3D) -> void:
	# +Z is the plate face. Turn it toward the threat when braced, keeping its
	# long axis vertical even when the wrist rolls through a combat animation.
	var forward := body.global_basis.z.slide(Vector3.UP).normalized()
	var left := Vector3.UP.cross(forward)
	var outward := left.rotated(Vector3.UP, lerpf(-0.25, -1.18, shield_guard))
	var facing := Basis(Vector3.UP.cross(outward), Vector3.UP, outward)
	var grip := shield.get_parent_node_3d().global_basis.inverse()
	var fit: Dictionary = shield.get_meta("fit")
	var base: Transform3D = shield.get_meta("fit_base")
	var size := base.basis.get_scale() * EquipmentFit.scaling(fit)
	shield.basis = grip * facing * Basis.from_euler(EquipmentFit.angles(fit)).scaled_local(size)


func _sway_pendant(pendant: Node3D) -> void:
	var fit: Dictionary = pendant.get_meta("fit")
	var base: Transform3D = pendant.get_meta("fit_base")
	var sway := Vector3.ZERO
	if not EquipmentVisual.less_motion_enabled():
		var amplitude := .025 + .13 * _pendant_movement
		sway = Vector3(cos(idle_time * 6.0) * .42, 0, sin(idle_time * 5.4)) * amplitude
	pendant.basis = (base.basis * Basis.from_euler(EquipmentFit.angles(fit)) *
		Basis.from_euler(sway)).scaled_local(EquipmentFit.scaling(fit))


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
	var mixing := is_instance_valid(meshy) and meshy.mixer != null
	var drink := mixing and _activity == "drink" and not _held_props.has("R")
	var tray := mixing and is_instance_valid(service_tray) and service_tray.visible
	var link := mixing and is_instance_valid(_linked_prop)
	var busy_r := _held_props.has("R") or drink or link
	var busy_l := _held_props.has("L") or tray or link
	for slot in ["main_hand", "off_hand"]:
		var item: Node3D = generated.get(slot)
		if not item:
			continue
		item.visible = not seated
		if mixing and ((busy_r and item.get_parent() == meshy.hand_sockets["R"])
				or (busy_l and item.get_parent() == meshy.hand_sockets["L"])):
			item.hide()
	if is_instance_valid(meshy) and meshy.catalog:
		var right_hand: Node3D = generated.get("main_hand")
		meshy.catalog.grip("R", busy_r or (not seated and right_hand != null and not holding_bow))
		meshy.catalog.grip("L", busy_l or (not seated and (holding_two_handed or generated.has("off_hand"))))
	table_mug.visible = drink if mixing else seated


func set_seated(value: bool) -> void:
	if seated == value:
		return
	seated = value
	_update_hand_visibility()


func uses_mixamo() -> bool:
	if ANIMATION not in ["mixamo", "bench"] or not is_instance_valid(meshy):
		return false
	if meshy.mixer:
		return true
	var seed := _actor_seed if not _activity_context.is_empty() else hash(name)
	if meshy.enable_mix(seed):
		_update_hand_visibility()
		return true
	return false


func spell_origin() -> Vector3:
	if is_instance_valid(meshy) and meshy.hand_sockets.has("R"):
		return meshy.hand_sockets.R.global_position
	if joints.has("ArmR"):
		return joints.ArmR[0].to_global(Vector3.DOWN * .39)
	return global_position + Vector3.UP * 1.08


func play_presentation_clip(clip: StringName) -> bool:
	if clip in [&"laugh", &"cheering_2", &"victory_idle", &"victory_idle_3"]:
		_smile_time = 2.0
	if not uses_mixamo() or not meshy.mixer.has_clip(clip):
		return false
	meshy.mixer.play_overlay(PoseMixer.Priority.ROUND, clip)
	return true


func present_find(card: Dictionary) -> void:
	var visual: Dictionary = card.get("visual", {})
	if visual.is_empty():
		return
	if is_instance_valid(found_item):
		found_item.queue_free()
	var wrist: Node3D = meshy.hand_sockets["R"] if uses_mixamo() else joints.ArmR[0]
	found_item = EquipmentVisual.build(wrist, card.get("slot", "main_hand"), visual, false)
	found_item.position = Vector3(0.0, 0.02, 0.0) if uses_mixamo() else Vector3(0.0, -0.52, 0.0)
	found_item.scale *= 0.67
	found_item.hide()
	found_age = 0.0
	if uses_mixamo():
		meshy.mixer.play_overlay(PoseMixer.Priority.ROUND, &"pickup", &"upper")


func animate_find(delta: float, interrupted: bool) -> void:
	if not is_instance_valid(found_item):
		return
	var previous := found_age
	found_age += delta
	if interrupted or found_age >= 1.8:
		found_item.queue_free()
		found_item = null
		return
	if found_age < 0.30:
		if not uses_mixamo():
			_set_joint("ArmR", -1.0 - sin(found_age / .30 * PI) * .67)
		return
	found_item.show()
	if uses_mixamo():
		if previous < 0.30:
			meshy.mixer.play_overlay(PoseMixer.Priority.ROUND, &"show", &"upper")
	else:
		_set_joint("ArmR", -1.75 - 0.35 * smoothstep(.30, .63, found_age))


func clear_presentation_clip() -> void:
	if uses_mixamo():
		meshy.mixer.clear_overlay(PoseMixer.Priority.ROUND)


func set_soaked(value: bool) -> void:
	if not value:
		for part in soaked_parts:
			if is_instance_valid(part) and part.material_overlay == soaked_overlay:
				part.material_overlay = null
		soaked_parts.clear()
		return
	if soaked_overlay == null:
		soaked_overlay = ShaderMaterial.new()
		soaked_overlay.shader = SOAKED
		soaked_overlay.set_shader_parameter("strength", 0.30)
	var parts: Array = outfit.find_children("*", "MeshInstance3D", true, false)
	if is_instance_valid(meshy) and is_instance_valid(meshy.catalog):
		parts += meshy.catalog.layers
		if is_instance_valid(meshy.catalog.garment):
			parts.append(meshy.catalog.garment)
	for part: MeshInstance3D in parts:
		if part.visible and part.material_overlay == null:
			part.material_overlay = soaked_overlay
			soaked_parts.append(part)


func set_activity(value: String, context: Dictionary = {}) -> void:
	var changed := value != _activity
	_activity = value
	_activity_context = context
	_actor_seed = hash(context.get("actor_id", name))
	if changed and is_instance_valid(table_mug) and meshy and meshy.mixer:
		_update_hand_visibility()


func set_anchor(offset: Vector3, hips_height := AnimationSet.SEAT_HIPS_HEIGHT, lean := 0.0) -> void:
	_anchor_offset = offset
	_anchor_height = hips_height
	_anchor_lean = lean
	_has_anchor = true
	_anchor_releasing = false


func clear_anchor() -> void:
	if _has_anchor:
		_has_anchor = false
		_anchor_releasing = true


func _mix_pose(delta: float) -> void:
	var pose: Dictionary = {}
	if is_instance_valid(service_tray) and service_tray.visible:
		pose = AnimationSet.ARM_POSES["tray"]
	elif not seated and not _held_props.has("L") and not is_instance_valid(_linked_prop):
		if holding_two_handed_melee:
			if not _held_props.has("R"):
				pose = AnimationSet.two_handed_pose(int(fitted_parts.get("torso", 0)))
		elif carrying_shield:
			pose = {}
			for bone in AnimationSet.ARM_POSES["shield_carry"]:
				var carry: Vector3 = AnimationSet.ARM_POSES["shield_carry"][bone]
				pose[bone] = carry.lerp(AnimationSet.ARM_POSES["shield_guard"][bone], shield_guard)
		elif holding_bow:
			pose = AnimationSet.ARM_POSES["bow"]
	var relaxed := pose.is_empty() and not seated and _activity == "idle" and _mix_action == "idle" \
		and _held_props.is_empty() and not is_instance_valid(_linked_prop)
	meshy.apply_mix(body, joints, 0.0 if motion_frozen else delta, pose, 0.0 if pose.is_empty() else 1.0,
		holding_bow, carrying_shield, holding_two_handed_melee, relaxed)
	if _anchor_releasing and not meshy.mixer.has_stance_anchor():
		_anchor_releasing = false
	if _has_anchor or _anchor_releasing:
		var weight := meshy.mixer.stance_weight()
		var hips := meshy.mix_anchor() * meshy.mix_model_scale()
		var horizontal := global_basis.orthonormalized() * Vector3(hips.x, 0.0, hips.z)
		var target := _anchor_offset - horizontal + Vector3.UP * (_anchor_height - hips.y)
		present(target * weight, _anchor_lean * weight)
		meshy.transform = body.transform
	_sync_mix_props()


func _sync_mix_props() -> void:
	if table_mug.visible:
		var hand: Node3D = meshy.hand_sockets["R"]
		table_mug.global_transform = hand.global_transform * Transform3D(Basis.IDENTITY, Vector3(0.107, -0.052, 0))
	if is_instance_valid(service_tray) and service_tray.visible:
		var hand: Node3D = meshy.hand_sockets["L"]
		service_tray.global_basis = global_basis.orthonormalized().scaled(Vector3.ONE * scale.y)
		service_tray.global_position = hand.global_position + service_tray.global_basis * Vector3(0, 0.11, 0.04)
	if is_instance_valid(_linked_prop):
		var left: Node3D = meshy.hand_sockets["L"]
		var right: Node3D = meshy.hand_sockets["R"]
		var hand := (left.global_position + right.global_position) * 0.5
		var rope := _link_anchor - hand
		if rope.length_squared() > 0.0001:
			var axis := rope.normalized()
			var cross := Vector3.FORWARD if absf(axis.dot(Vector3.RIGHT)) > 0.9 else Vector3.RIGHT
			var z := cross.cross(axis).normalized()
			_linked_prop.global_basis = Basis(axis.cross(z), rope, z)
			_linked_prop.global_position = (hand + _link_anchor) * 0.5


func hold_prop(prop: Node3D, side := "R") -> void:
	if not uses_mixamo() or not meshy.hand_sockets.has(side):
		return
	var previous: Node3D = _held_props.get(side)
	if previous == prop:
		return
	if is_instance_valid(previous):
		previous.queue_free()
	var parent: Node3D = meshy.hand_sockets[side]
	if prop.get_parent():
		prop.reparent(parent, false)
	else:
		parent.add_child(prop)
	_held_props[side] = prop
	_update_hand_visibility()


func place_prop(prop: Node3D, anchor: Vector3, yaw := 0.0) -> void:
	if not uses_mixamo():
		return
	if not prop.get_parent():
		add_child(prop)
	prop.global_position = anchor
	prop.global_rotation.y = yaw
	if not _placed_props.has(prop):
		_placed_props.append(prop)


func link_prop(prop: Node3D, anchor: Vector3) -> void:
	if not uses_mixamo():
		return
	if is_instance_valid(_linked_prop) and _linked_prop != prop:
		_linked_prop.queue_free()
	if not prop.get_parent():
		add_child(prop)
	_linked_prop = prop
	_link_anchor = anchor
	_update_hand_visibility()


func clear_props() -> void:
	for prop in _held_props.values() + _placed_props + [_linked_prop]:
		if is_instance_valid(prop):
			prop.queue_free()
	_held_props.clear()
	_placed_props.clear()
	_linked_prop = null
	if is_instance_valid(table_mug) and meshy and meshy.mixer:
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
	var shape: String = visual.get("shape", "")
	var pendant: bool = slot == "accessory" and visual.get("asset") == "trough_trinket"
	var recipe_accessory: bool = slot == "accessory" and visual.has("conversion")
	var spine_accessory := slot == "accessory" and (recipe_accessory or shape != "chain")
	var pendant_clearance := 0.0
	if recipe_accessory and is_instance_valid(meshy) and meshy.catalog:
		var style := meshy.catalog.worn_style
		var armor := style in ["plate", "guard", "lamellar", "brigandine", "mail", "scales"] or style.ends_with("_heavy")
		if pendant and fit_profile == "male":
			pendant_clearance = .04
			if armor:
				pendant_clearance = .18 if meshy.catalog.fitted_build == 2 else .11
		elif not pendant:
			pendant_clearance = .19 if armor else .10
			if meshy.catalog.fitted_build == 2:
				pendant_clearance += .05
	var back_offset := -.24
	if stowed and visual.get("guard", shape in EquipmentVisual.SHIELDS):
		var cape: Node3D = generated.get("back")
		var clearance := .276
		if cape:
			clearance = .50 if cape.get_meta("back_model", "") == "pack_cloak" else .43
		back_offset = EquipmentVisual.SHIELD_CLEARANCE - clearance
	var key := [item, visual, stowed, back_offset, pendant_clearance, EquipmentVisual.gear_revision]
	if slot == "back" and is_instance_valid(meshy) and meshy.catalog:
		key.append(meshy.catalog.worn_style)
	var key_name := slot + "_mesh"
	if worn.get(key_name) == key:
		return
	worn[key_name] = key
	if generated.has(slot):
		var old: Node3D = generated[slot]
		old.hide()
		if old.get_parent() is BoneAttachment3D:
			old.get_parent().queue_free()
		old.queue_free()
		generated.erase(slot)
	if item == null or shape.is_empty():
		return
	var parent := outfit
	var held := slot in ["main_hand", "off_hand"] and not stowed
	var side := "L" if slot == "off_hand" or shape == "bow" else "R"
	if held:
		parent = meshy.hand_sockets[side] if is_instance_valid(meshy) else joints["Arm" + side][0]
	elif (slot in ["head", "back"] or spine_accessory) and is_instance_valid(meshy):
		var attachment := BoneAttachment3D.new()
		attachment.bone_name = "head" if slot == "head" else "spine"
		meshy.skeleton.add_child(attachment)
		parent = attachment
	var model := EquipmentVisual.build(parent, slot, visual, fit_profile == "female")
	if held:
		_mount_gripped_item(model, side, shape, visual.get("grip", ""))
	elif stowed:
		model.position = Vector3(0, .99, back_offset) * EquipmentFit.body_size(fit_profile)
		model.rotation = Vector3(0, PI, .13)
		if not model.has_meta("textured") and not model.has_meta("recipe_grip"):
			model.position -= model.basis * EquipmentVisual.procedural_grip(shape)
	elif slot == "outfit":
		model.scale *= AvatarParts.clothing_fit(fitted_parts)
	elif slot == "head":
		_fit_headwear(model, parent)
	elif slot == "back":
		model.set_meta("back_model", visual.get("model", shape))
		_mount_cape(model)
	generated[slot] = model
	if slot == "outfit":
		return
	if slot == "accessory":
		model.position *= EquipmentFit.body_size(fit_profile)
		if parent is BoneAttachment3D:
			var rig := meshy.skeleton
			var spine := rig.get_bone_global_rest(rig.find_bone("spine"))
			# Mount in the model's rest frame. Its current transform can already
			# include the offset to a chair or bed and is applied by the bone.
			var bone_to_model := meshy.global_transform.affine_inverse() * rig.global_transform * spine
			model.position.z += pendant_clearance
			model.transform = bone_to_model.affine_inverse() * model.transform
		elif shape == "chain" and model.has_meta("textured") and is_instance_valid(meshy):
			model.set_meta("collar_chain", true)
			model.rotation.x = 0.56
	model.set_meta("fit_base", model.transform)
	EquipmentFit.settle(model, EquipmentFit.item_key(fit_profile, slot, shape, visual.get("asset", shape), stowed),
		EquipmentFit.item_key(fit_profile, slot, shape, "", stowed))


func _fit_headwear(model: Node3D, socket: Node3D) -> void:
	var female := fit_profile == "female"
	if socket is not BoneAttachment3D:
		model.position = Vector3(0, 1.70 if female else 1.72, -0.01)
		return
	var rig := meshy.skeleton
	var rest := rig.get_bone_global_rest(rig.find_bone("head"))
	var size := EquipmentFit.body_size(fit_profile)
	var inverse_frame := rest.basis.inverse() * rig.global_basis.inverse() * global_basis
	if meshy.catalog:
		# The asset origin is on its lower rim. The head bone sits by the jaw, with
		# different brow height and skull depth on the two catalog silhouettes.
		var brow := Vector3(0, .287, -.006) if female else Vector3(0, .242, .020)
		var fit := Vector3(1.04, 1.10, 1.0) if female else Vector3.ONE
		model.transform = Transform3D(inverse_frame.scaled_local(fit * size), inverse_frame * (brow * size))
	else:
		model.transform = Transform3D(inverse_frame.scaled_local(Vector3.ONE * size),
			inverse_frame * Vector3(0, .188 * size, .025 * size))


func _mount_cape(model: Node3D) -> void:
	var female := fit_profile == "female"
	if not model.get_parent() is BoneAttachment3D:
		model.position = Vector3(0, 1.33 if female else 1.43, 0)
		model.scale = Vector3(0.79, 0.90, 0.83) if female else Vector3.ONE
		return

	# Drape origin is at the base of the neck. The spine follows torso movement
	# independently of head turns, and shoulder spacing sizes the yoke.
	var rig := meshy.skeleton
	var spine := rig.get_bone_global_rest(rig.find_bone("spine"))
	var neck := rig.get_bone_global_rest(rig.find_bone("head")).origin
	var left := rig.get_bone_global_rest(rig.find_bone("upper_arm.L")).origin
	var right := rig.get_bone_global_rest(rig.find_bone("upper_arm.R")).origin
	var rig_to_avatar := global_transform.affine_inverse() * rig.global_transform
	var bone_to_avatar := rig_to_avatar * spine
	var size := EquipmentFit.body_size(fit_profile)
	var shoulders := (rig_to_avatar.basis * (left - right)).length() / size
	var torso: Array = EquipmentFit.body(fit_profile).get("torso", [1.0, 1.0])
	var depth := (0.80 if female else 1.0) * float(torso[1])
	if meshy.catalog:
		var style := meshy.catalog.worn_style
		var heavy := style in ["plate", "guard", "lamellar", "brigandine", "mail", "scales"] or style.ends_with("_heavy")
		var bulk := [1.0, .90, 1.10][meshy.catalog.fitted_build] as float
		depth *= bulk * (1.29 if heavy else 1.0)
	var fit := Vector3(clampf(0.29 + shoulders * 1.34, 0.62, 1.18) * float(torso[0]),
		0.91 if female else 1.0, depth)
	var collar := rig_to_avatar * neck
	model.transform = bone_to_avatar.affine_inverse() * Transform3D(Basis.from_scale(fit * size), collar)


func refit(target := "") -> void:
	# Re-reads the corrections: the fitting room changes them while the avatar stands.
	var slot := target.trim_suffix("/stowed")
	var items := ["main_hand", "off_hand", "accessory", "head", "back"]
	if target.is_empty() or slot in items:
		for entry in (items if target.is_empty() else [slot]):
			if generated.has(entry):
				EquipmentFit.settle(generated[entry], generated[entry].get_meta("fit_key"),
					generated[entry].get_meta("fit_fallback"))
	if is_instance_valid(meshy) and (target.is_empty() or slot not in items):
		meshy.refit(target)
		if target in ["", "body"] and generated.has("back"):
			var cape: Node3D = generated.back
			_mount_cape(cape)
			cape.set_meta("fit_base", cape.transform)
			EquipmentFit.settle(cape, cape.get_meta("fit_key"), cape.get_meta("fit_fallback"))


func _show_hair(visible_hair: bool) -> void:
	if is_instance_valid(meshy) and meshy.catalog:
		meshy.catalog.hair.visible = visible_hair
	elif is_instance_valid(meshy):
		var active := int(fitted_parts.get("hair", 2))
		if active not in [0, 1, 2, 8]:
			active = 2
		for shape in meshy.find_children("Hair*", "MeshInstance3D", true, false):
			shape.visible = visible_hair and String(shape.name) == "Hair%d" % active


func _mount_gripped_item(model: Node3D, side: String, shape: String, grip_style := "") -> void:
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
	elif grip_style == "upright" or shape in UPRIGHT_HAND_GEAR:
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
		if model.has_meta("textured"):
			# The single blade is on the opposite side from the procedural blade.
			basis *= Basis(Vector3.UP, PI)
		if is_instance_valid(meshy):
			# The shaft crosses the curl of the fingers, just inside the palm.
			origin += Vector3(0, -0.029, 0.030)
	var grip := Vector3.ZERO
	if not model.has_meta("textured") and not model.has_meta("recipe_grip"):
		grip = EquipmentVisual.procedural_grip(shape)
	var rotated := basis.scaled_local(model.scale)
	model.transform = Transform3D(rotated, origin - rotated * grip)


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
	if uses_mixamo():
		_mix_pose(0.0)
		return
	for joint in joints["ArmR"]:
		joint.rotation.z = -0.24
	if is_instance_valid(meshy):
		meshy.pose(body, joints, 0, 0, idle_time)


func sit_at_table(clock: float, offset: Vector3 = Vector3.ZERO, drinking := true) -> void:
	set_seated(true)
	if uses_mixamo():
		set_anchor(offset)
		return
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
	if uses_mixamo():
		set_anchor(offset)
		return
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
	configure(look.gender, look.equipment, look.equipment_details, false, look.appearance, float(look.get("level", 1)))
	var apron := WorkProps.asset(outfit, &"apron", Vector3(0, .85, .17))
	_finish_prop_fabric(apron, apron_color)
	var arm: Node3D = joints["ArmL"][0]
	service_tray = Node3D.new()
	arm.add_child(service_tray)
	WorkProps.asset(service_tray, &"tray")
	_make_mug(service_tray, Vector3(-0.091, 0.032, -0.058))
	_make_mug(service_tray, Vector3(0.093, 0.032, 0.045))


func carry_tray() -> void:
	if uses_mixamo():
		return
	_set_joint("ArmL", -1.25)
	var arm: Node3D = joints["ArmL"][0]
	var palm := arm.find_child("Palm*", false, false) as Node3D
	service_tray.basis = arm.basis.inverse()
	service_tray.position = palm.position + service_tray.basis * Vector3(0, 0.11, 0.04)


func _make_mug(parent: Node3D, offset: Vector3) -> Node3D:
	var mug := Node3D.new()
	parent.add_child(mug)
	mug.position = offset
	WorkProps.asset(mug, &"mug")
	return mug


func sway_intoxicated(level: float, clock: float, delta: float, standing: bool) -> void:
	var target := 0.0
	if standing and level > 0.0:
		target = (sin(clock * 2.5) + 0.35 * sin(clock * 4.1)) * level * 0.042
	rotation.z = lerpf(rotation.z, target, 1.0 - exp(-delta * 10.0))


func animate(delta: float, distance: float, speed: float, action: String, elapsed: float) -> void:
	if fit_profile.is_empty():
		return
	idle_time += delta
	_pendant_movement = lerpf(_pendant_movement, clampf(speed / 1.4, 0.0, 1.0), minf(1.0, delta * 5.0))
	if _set_effect:
		_set_effect.animate(delta, speed > 0.08)
	if meshy and meshy.catalog:
		_smile_time = maxf(0.0, _smile_time - delta)
		var mood := "pleased" if _smile_time > 0.0 else "strained" if action != "idle" and action != "talk" else ""
		var has_line: bool = speaking or _activity_context.get("speaking", false) or _activity == "talk"
		meshy.catalog.animate_face(delta, has_line, mood, _activity == "sleep")
	if uses_mixamo():
		_animate_mix(speed, action, elapsed)
		return
	gait_phase = fposmod(gait_phase + distance / 1.42, 1.0)
	gait_weight = lerpf(gait_weight, smoothstep(0.08, 1.45, speed), 1.0 - exp(-delta * 12.0))
	var swing := sin(gait_phase * TAU)
	var breath := sin(idle_time * 3.5)
	visual_height = gait_weight * (0.024 - 0.025 * cos(gait_phase * TAU * 2.0))
	var right_arm := lerpf(0.08 + breath * 0.025, -swing * 0.35, gait_weight)
	var left_arm := lerpf(0.13 - breath * 0.025, swing * 0.30, gait_weight)
	if not seated:
		if carrying_shield:
			left_arm -= lerpf(.18, .66, shield_guard)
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


func _animate_mix(speed: float, action: String, elapsed: float) -> void:
	var mixer := meshy.mixer
	var role := String(_activity_context.get("role", "hero"))
	var activity := _activity
	var descriptor: Dictionary = AnimationSet.HERO.get(activity, AnimationSet.HERO["idle"])
	if role == "party":
		descriptor = AnimationSet.PARTY.get(activity, descriptor)
	elif role == "npc":
		descriptor = AnimationSet.NPC.get(activity, descriptor)
	var at_table := seated or bool(_activity_context.get("seated", false))
	var actor_id := String(_activity_context.get("actor_id", name))
	var indoors := bool(_activity_context.get("indoors", false))
	var moving := speed > 0.08
	if activity == "serve" and is_instance_valid(service_tray):
		var tray_visible := not bool(_activity_context.get("service_stop", false))
		if service_tray.visible != tray_visible:
			service_tray.visible = tray_visible
			_update_hand_visibility()
	var stance := StringName(descriptor.get("stance", &""))
	var gait := StringName(descriptor.get("gait", &""))
	if at_table:
		stance = StringName(descriptor.get("seated_stance", stance))
	if ranged_weapon and stance == &"":
		stance = StringName(descriptor.get("ranged_stance", &""))
	if indoors and activity == "write":
		var choices: Dictionary = descriptor.get("actor_stances", {})
		stance = StringName(choices.get(actor_id, descriptor["indoor_stance"]))
	if activity == "recover" and not _has_anchor:
		stance = StringName(descriptor.get("fallback_stance", stance))
	if activity == "chest" and _activity_context.get("chest_phase") == "return":
		gait = StringName(descriptor.get("return_gait", &""))
	if activity == "walk" and _activity_context.get("injured", false):
		gait = StringName(descriptor.get("injured_gait", gait))
	if moving and stance == &"" and gait == &"" and activity in ["idle", "errand"]:
		gait = &"walk"
	mixer.set_base(stance, gait if moving else &"", speed, meshy.mix_model_scale())
	mixer.set_variations(descriptor.get("variations", []), descriptor.get("variation_masks", {}),
		bool(_activity_context.get("night", false)),
		activity != "combat" and bool(_activity_context.get("idle_variations", true)))
	_update_mix_overlays(descriptor, action, moving, indoors, elapsed)
	visual_height = 0.0
	for model in [body, outfit]:
		model.position = Vector3.ZERO
		model.rotation.x = 0.0


func _update_mix_overlays(descriptor: Dictionary, action: String, moving: bool,
		indoors: bool, elapsed: float) -> void:
	var mixer := meshy.mixer
	var work := StringName(descriptor.get("overlay", &""))
	var mask := StringName(descriptor.get("mask", &""))
	var clock := float(_activity_context.get("tick", idle_time * 4.0)) * 0.25
	if _activity == "write" and not indoors:
		work = StringName(descriptor.get("outdoor_overlay", work))
	if _activity == "serve" and not moving and _activity_context.get("service_stop", false):
		work = StringName(descriptor.get("service_overlay", work))
	if descriptor.has("phase_overlays"):
		var phases: Array = descriptor.phase_overlays
		work = phases[posmod(floori(clock / 6.0), phases.size())]
	var repeat := float(descriptor.get("repeat", 0.0))
	if descriptor.has("pause"):
		var pauses: Vector2 = descriptor.pause
		repeat = lerpf(pauses.x, pauses.y, float(posmod(_actor_seed, 100)) / 99.0)
	if _activity_context.get("interlude", false):
		work = StringName(descriptor.get("interlude", work))
	mixer.set_overlay(PoseMixer.Priority.WORK, work, mask, float(descriptor.get("speed", 1.0)), repeat)
	var speech := StringName(_activity_context.get("gesture", &""))
	if speech == &"" and (speaking or _activity == "talk" or action == "talk" or _activity_context.get("speaking", false)):
		var choices: Array = descriptor.get("overlay_choices", [&"talk_a", &"talk_b"])
		speech = choices[posmod(_actor_seed, choices.size())]
	mixer.set_overlay(PoseMixer.Priority.TALK, speech, &"upper")
	var new_action := action != _mix_action or elapsed < _mix_elapsed - 0.001
	_mix_action = action
	_mix_elapsed = elapsed
	if new_action and elapsed < 0.65:
		var armed := generated.has("main_hand")
		var clip := AnimationSet.round_clip(action, armed, ranged_weapon, _actor_seed + _round_serial)
		if clip != &"":
			_round_serial += 1
			var hold := maxf(ROUND_SECONDS - elapsed, 0.0) if clip == AnimationSet.ROUND_LENGTH_CLIP else 0.0
			mixer.play_overlay(PoseMixer.Priority.ROUND, clip, &"", 1.0, hold)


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
		"attack", "strike", "magic", "spell_fire":
			var swing := smoothstep(0.12, 0.29, elapsed) * (1.0 - smoothstep(0.33, 0.55, elapsed))
			var windup := smoothstep(0.0, 0.12, elapsed) * (1.0 - smoothstep(0.12, 0.28, elapsed))
			return Vector2(0.87 * windup - 1.89 * swing, -0.26 - 0.35 * swing)
		"spell_ice", "spell_light":
			var jab := smoothstep(.04, .22, elapsed) * (1.0 - smoothstep(.26, .47, elapsed))
			return Vector2(-1.54 * jab, -.24)
		"spell_storm":
			var raise_arm := smoothstep(.03, .14, elapsed) * (1.0 - smoothstep(.20, .42, elapsed))
			return Vector2(-2.48 * raise_arm, -1.08 * raise_arm)
		"spell_arcane", "spell_water", "spell_nature", "spell_bless":
			var lift := smoothstep(.03, .28, elapsed) * (1.0 - smoothstep(.36, .55, elapsed))
			return Vector2(-.81 * lift, -1.25 * lift)
		"spell_ward":
			return Vector2(-.78, -1.07)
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
	if uses_mixamo():
		return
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
