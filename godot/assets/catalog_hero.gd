extends Node3D

const MODELS := "res://hero_catalog/"
const LIGHT_MODELS := "res://hero_catalog_light/"
const WARDROBE := "res://assets/wardrobe/"
const BODY_SUFFIX := {0: "", 1: "-slim", 2: "-fuller"}
const SKIN_SCALES := [Vector3.ONE, Vector3(1.035, 1.15, 1.24),
	Vector3(0.78, 0.66, 0.58), Vector3(0.55, 0.41, 0.34)]
const DROWNED_SKIN := Vector3(0.46, 0.87, 0.98)
const HAIR_SCALES := [Color(0.46, 0.36, 0.30), Color.WHITE,
	Color(1.22, 0.69, 0.47), Color(1.04, 1.16, 1.23)]
const SKIN_SHADER := preload("res://assets/catalog_skin.gdshader")
const FACE_MORPHS := [&"Smile", &"Frown", &"BrowRaise", &"JawOpen"]
const OUTFIT := {"Shirt": "cloth", "Tunic hem": "cloth", "Trousers": "pants",
	"trousers": "pants", "Tunic stitches": "hem", "Hem stitches": "hem"}
const GARMENT_COLORS := {"garment_cloth": "cloth", "garment_trim": "hem"}
const CLOTH_SHADER := preload("res://assets/catalog_cloth.gdshader")
const EquipmentFit = preload("res://equipment_fit.gd")
const EquipmentVisual = preload("res://equipment_visuals.gd")
const LIMBS := ["upper_arm", "forearm", "thigh", "shin"]
# The first pass reuses the closest skinned garment; the requested silhouette keeps its own fit key.
const RECIPE_GARMENTS := {
	"wet_towel_cloth": "coat", "robe_cloth": "robe", "net_cloth": "scout",
	"apron_padded": "workwear", "scroll_padded": "quilt",
	"leather_light": "leather", "boot_light": "scout",
	"crate_heavy": "brigandine", "ledger_heavy": "lamellar", "signboard_heavy": "plate",
	"mail_heavy": "mail", "shutter_heavy": "scales", "bell_heavy": "guard",
}

var rig: Skeleton3D
var face: MeshInstance3D
var hair: Node3D
var animation: AnimationPlayer
var actor: Node3D
var fitted_profile := ""
var fitted_build := -1
var worn_style := ""
var garment: MeshInstance3D
var _outfit_fx_anchor: BoneAttachment3D
var _outfit_fx: MeshInstance3D
var _outfit_fx_grade := ""
var layers: Array[MeshInstance3D] = []
var shaped := {}
var outfit_palette := {}
var _face_material: ShaderMaterial
var _face_morphs := PackedInt32Array()
var _face_weights := Vector4.ZERO
var _face_time := 0.0
var _blink_in := 2.0
var _last_blink := 0.0
static var wardrobe_scenes := {}


static func model_path(profile: String, build: int, directory := MODELS) -> String:
	return directory + profile + BODY_SUFFIX[clampi(build, 0, 2)] + ".glb"


static func directory_for(profile: String, build: int, full_detail := true) -> String:
	if full_detail and ResourceLoader.exists(model_path(profile, build)):
		return MODELS
	if ResourceLoader.exists(model_path(profile, build, LIGHT_MODELS)):
		return LIGHT_MODELS
	return MODELS


static func available(profile: String, build := 0) -> bool:
	return ResourceLoader.exists(model_path(profile, build, directory_for(profile, build)))


func configure(profile: String, appearance: Dictionary, directory := MODELS) -> void:
	var build := clampi(int(appearance.get("torso", 0)), 0, 2)
	if fitted_profile != profile or fitted_build != build:
		_mount_model(profile, build, directory)
	var shape := face.mesh as ArrayMesh
	for index in shape.get_blend_shape_count():
		var name := String(shape.get_blend_shape_name(index))
		if name.begins_with("Face"):
			face.set_blend_shape_value(index, float(int(name.trim_prefix("Face")) == int(appearance.get("face", 0))))
	var head := rig.find_bone("head")
	rig.set_bone_pose_scale(head, Vector3(1.08, 1, 1) if appearance.get("head") == 2 else Vector3.ONE)
	var tone := clampi(int(appearance.get("skin", 0)), 0, 3)
	_recolor_skin(DROWNED_SKIN if appearance.get("skin_variant") == "drowned" else SKIN_SCALES[tone])
	_recolor_hair(int(appearance.get("hair", 2)), clampi(int(appearance.get("hair_color", 1)), 0, 3))


func grip(side: String, closed: bool, curl := 1.0) -> void:
	var index := face.find_blend_shape_by_name("Grip" + side)
	if index >= 0:
		face.set_blend_shape_value(index, curl if closed else 0.0)


func _mount_model(profile: String, build: int, directory: String) -> void:
	if actor:
		remove_child(actor)
		actor.queue_free()
	garment = null
	_outfit_fx_anchor = null
	_outfit_fx = null
	_outfit_fx_grade = ""
	worn_style = ""
	layers.clear()
	var model := load(model_path(profile, build, directory)) as PackedScene
	actor = model.instantiate() as Node3D
	add_child(actor)
	actor.scale = Vector3.ONE * 1.82 * EquipmentFit.body_size(profile)
	rig = actor.find_children("*", "Skeleton3D", true, false)[0] as Skeleton3D
	face = actor.find_child("Body", true, false) as MeshInstance3D
	_face_morphs.clear()
	for morph in FACE_MORPHS:
		_face_morphs.append(face.find_blend_shape_by_name(morph))
	_face_weights = Vector4.ZERO
	_blink_in = 2.0 + posmod(get_instance_id(), 29) * 0.11
	grip("R", false)
	grip("L", false)
	animation = actor.find_children("*", "AnimationPlayer", true, false)[0] as AnimationPlayer
	var original_names := {"trousers": "Trousers", "boot_l": "Boot L", "boot_r": "Boot R"}
	for part in _take_garments(profile, build, original_names.keys()):
		var original := actor.find_child(original_names[String(part.name)], true, false) as MeshInstance3D
		if original:
			original.hide()
		actor.add_child(part)
		part.skeleton = part.get_path_to(rig)
		layers.append(part)
	var attachment := BoneAttachment3D.new()
	attachment.bone_name = "head"
	rig.add_child(attachment)
	var hair_scene := load(directory + profile + "-hair.glb") as PackedScene
	hair = hair_scene.instantiate() as Node3D
	attachment.add_child(hair)
	hair.transform = rig.get_bone_global_rest(rig.find_bone("head")).affine_inverse() \
		* (rig.global_transform.affine_inverse() * actor.global_transform)
	fitted_profile = profile
	fitted_build = build
	refit()


func fit_keys() -> Dictionary:
	var keys := {}
	for part in layers:
		keys[String(part.name)] = EquipmentFit.garment_key(fitted_profile, fitted_build, String(part.name))
	if is_instance_valid(garment):
		keys[worn_style] = EquipmentFit.garment_key(fitted_profile, fitted_build, worn_style)
	return keys


func fit_fallbacks() -> Dictionary:
	if not is_instance_valid(garment):
		return {}
	var fallback := _garment_fallback(garment)
	return {worn_style: fallback} if not fallback.is_empty() else {}


func layer(name: String) -> MeshInstance3D:
	if is_instance_valid(garment) and name == worn_style:
		return garment
	for part in layers:
		if String(part.name) == name:
			return part
	return null


func pick_order() -> Array:
	var names: Array = [worn_style] if is_instance_valid(garment) else []
	names.append_array(["boot_l", "boot_r", "trousers"])
	return names


func refit(target := "") -> void:
	if target.is_empty() or target == "body":
		_shape_body()
		target = ""  # every garment is shaped by the bones it is bound to
	for part in layers:
		if target.is_empty() or String(part.name) == target:
			_fit_layer(part)
	if is_instance_valid(garment) and (target.is_empty() or target == worn_style):
		_fit_layer(garment)


func _shape_body() -> void:
	# A bone's region is scaled around its joint inside the skin, and its child joint moves by
	# the same amount: a lengthened limb stays whole, and nothing downstream is stretched.
	var fit := EquipmentFit.body(fitted_profile)
	actor.scale = Vector3.ONE * 1.82 * float(fit.get("size", 1.0))
	shaped.clear()
	var torso: Array = fit.get("torso", [1.0, 1.0])
	shaped["spine"] = _torso_scale(float(torso[0]), float(torso[1]))
	for limb in LIMBS:
		var pair: Array = fit.get(limb, [1.0, 1.0])
		for side in [".L", ".R"]:
			shaped[limb + side] = _limb_scale(limb + side, float(pair[0]), float(pair[1]))
	for bone in rig.get_bone_count():
		# A pose position stands in for the rest position, so an unmoved joint gets that back.
		var parent := rig.get_bone_parent(bone)
		var scale: Vector3 = shaped.get(rig.get_bone_name(parent), Vector3.ONE) if parent >= 0 else Vector3.ONE
		rig.set_bone_pose_position(bone, rig.get_bone_rest(bone).origin * scale)
	for part in actor.find_children("*", "MeshInstance3D", true, false):
		var mesh := part as MeshInstance3D
		if mesh.skin and not layers.has(mesh) and mesh != garment:
			EquipmentFit.shape(mesh, rig, shaped, "", 1.0)
	rig.force_update_all_bone_transforms()


func _limb_scale(bone_name: String, length: float, thickness: float) -> Vector3:
	# The length runs to the child joint; thickness covers the other two axes.
	var bone := rig.find_bone(bone_name)
	var rest := rig.get_bone_global_rest(bone)
	var to_child := Vector3.ZERO
	for child in rig.get_bone_count():
		if rig.get_bone_parent(child) == bone:
			to_child = rig.get_bone_global_rest(child).origin - rest.origin
			break
	var scale := Vector3.ONE * thickness
	scale[_main_axis(rest.basis.inverse() * to_child)] = length
	return scale


func _torso_scale(width: float, depth: float) -> Vector3:
	var frame := rig.get_bone_global_rest(rig.find_bone("spine")).basis.inverse()
	var scale := Vector3.ONE
	scale[_main_axis(frame * Vector3.RIGHT)] = width
	scale[_main_axis(frame * Vector3.BACK)] = depth
	return scale


func _main_axis(direction: Vector3) -> int:
	return direction.abs().max_axis_index()


func _fit_layer(part: MeshInstance3D) -> void:
	# The saved offset is in metres around the character, while the mesh is drawn in rig units.
	var units := (global_transform.affine_inverse() * rig.global_transform).basis.x.length()
	EquipmentFit.shape(part, rig, shaped,
		EquipmentFit.garment_key(fitted_profile, fitted_build, String(part.name)), units, _garment_fallback(part))


func _garment_fallback(part: MeshInstance3D) -> String:
	var authored: String = part.get_meta("fit_fallback_style", "")
	return EquipmentFit.garment_key(fitted_profile, fitted_build, authored) if not authored.is_empty() else ""


func play_idle(still: bool) -> void:
	if animation.current_animation != "Idle":
		animation.get_animation("Idle").loop_mode = Animation.LOOP_LINEAR
		animation.play("Idle")
	animation.speed_scale = 0.0 if still else 1.0


func animate_face(delta: float, speaking := false, mood := "", asleep := false, preview := false) -> void:
	if not _face_material or delta <= 0.0:
		return
	_face_time += delta
	_blink_in -= delta
	if _blink_in < -0.17:
		_blink_in = 3.0 + fposmod(_face_time * 0.91, 2.7)
	var blink := sin(clampf(-_blink_in / 0.17, 0.0, 1.0) * PI)
	var speech := pow(0.5 + 0.5 * sin(_face_time * 24.0 + sin(_face_time * 9.0)), 1.6)
	var smile := 0.85 if mood == "pleased" else 0.0
	var frown := 0.82 if mood == "strained" else 0.0
	var brow := 0.24 * speech if speaking else 0.0
	var jaw := 0.18 + 0.68 * speech if speaking else 0.0
	if preview:
		smile = 0.68 * pow(maxf(0.0, sin(_face_time * 1.55)), 2.0)
		brow = 0.60 * pow(maxf(0.0, -sin(_face_time * 1.55)), 2.0)
	var weights := _face_weights.lerp(Vector4(smile, frown, brow, jaw), 1.0 - exp(-delta * 18.0))
	if not weights.is_equal_approx(_face_weights):
		for index in _face_morphs.size():
			if _face_morphs[index] >= 0 and not is_equal_approx(weights[index], _face_weights[index]):
				face.set_blend_shape_value(_face_morphs[index], weights[index])
		_face_material.set_shader_parameter("jaw", weights.w)
		_face_weights = weights
	blink = 1.0 if asleep else blink
	if not is_equal_approx(blink, _last_blink):
		_face_material.set_shader_parameter("blink", blink)
		_last_blink = blink


func _recolor_skin(skin_scale: Vector3) -> void:
	_face_material = null
	for index in face.mesh.get_surface_count():
		var original := face.mesh.surface_get_material(index) as StandardMaterial3D
		var painted := original != null and "face" in original.resource_name.to_lower()
		if not original or not original.albedo_texture or (skin_scale == Vector3.ONE and not painted):
			face.set_surface_override_material(index, null)
			continue
		var finish := ShaderMaterial.new()
		finish.shader = SKIN_SHADER
		finish.set_shader_parameter("skin_texture", original.albedo_texture)
		finish.set_shader_parameter("skin_scale", skin_scale)
		finish.set_shader_parameter("painted_face", painted)
		finish.set_shader_parameter("surface_roughness", original.roughness)
		if painted:
			_face_material = finish
			finish.set_shader_parameter("blink", _last_blink)
			finish.set_shader_parameter("jaw", _face_weights.w)
			var female := fitted_profile == "female"
			finish.set_shader_parameter("eyes",
				Vector4(-0.031, 0.894, 0.043, 0.901) if female else Vector4(-0.025, 0.903, 0.047, 0.911))
			finish.set_shader_parameter("mouth", Vector2(0.012, 0.840) if female else Vector2(0.010, 0.849))
		face.set_surface_override_material(index, finish)


func _recolor_hair(style: int, color: int) -> void:
	for child in hair.find_children("Hair*", "MeshInstance3D", true, false):
		var part := child as MeshInstance3D
		part.visible = String(part.name) == "Hair%d" % style
		if part.visible:
			_tint(part, 0, HAIR_SCALES[color])


func wear(style: String) -> bool:
	if style == worn_style:
		return is_instance_valid(garment)
	if is_instance_valid(garment):
		actor.remove_child(garment)
		garment.queue_free()
		garment = null
	worn_style = style
	garment = make_garment(fitted_profile, fitted_build, style)
	if garment:
		actor.add_child(garment)
		garment.skeleton = garment.get_path_to(rig)
		_fit_layer(garment)
		_color_garment()
	return is_instance_valid(garment)


static func make_garment(profile: String, build: int, style: String) -> MeshInstance3D:
	var parts := _take_garments(profile, build, [style])
	if not parts.is_empty():
		return parts[0]
	var shapes := {"cloth": "robe", "padded": "quilt", "light": "leather", "heavy": "plate"}
	var suffix := style.get_slice("_", style.get_slice_count("_") - 1)
	var fallback: String = RECIPE_GARMENTS.get(style, shapes.get(suffix, ""))
	if fallback.is_empty():
		return null
	parts = _take_garments(profile, build, [style], "gear_")
	if not parts.is_empty():
		return parts[0]
	parts = _take_garments(profile, build, [fallback])
	if parts.is_empty():
		return null
	var replacement := parts[0]
	replacement.name = style
	replacement.set_meta("fit_fallback_style", fallback)
	return replacement


static func _take_garments(profile: String, build: int, names: Array, prefix := "") -> Array[MeshInstance3D]:
	var parts: Array[MeshInstance3D] = []
	if names == [""]:
		return parts
	var path: String = WARDROBE + prefix + profile + BODY_SUFFIX[build] + ".glb"
	if not wardrobe_scenes.has(path):
		wardrobe_scenes[path] = load(path) if ResourceLoader.exists(path) else null
	var scene: PackedScene = wardrobe_scenes[path]
	if not scene:
		return parts
	var layers := scene.instantiate()
	for name in names:
		var part := layers.find_child(name, true, false) as MeshInstance3D
		if part:
			part.owner = null
			part.get_parent().remove_child(part)
			parts.append(part)
	layers.free()
	return parts


func color_outfit(palette: Dictionary) -> void:
	outfit_palette = palette
	for node in actor.find_children("*", "MeshInstance3D", true, false):
		var part := node as MeshInstance3D
		var slot: String = OUTFIT.get(String(part.name), "")
		if slot.is_empty():
			continue
		for index in part.mesh.get_surface_count():
			var original := part.mesh.surface_get_material(index) as StandardMaterial3D
			var color: Color = palette.get("hem" if part.name == "Shirt" and index > 0 else slot, Color.WHITE)
			_tint_cloth(part, index, original, color)
	_color_garment()


func _color_garment() -> void:
	_sync_outfit_effect()
	if garment == null:
		return
	for index in garment.mesh.get_surface_count():
		var original := garment.mesh.surface_get_material(index) as StandardMaterial3D
		if original and GARMENT_COLORS.has(original.resource_name):
			var color: Color = outfit_palette.get(GARMENT_COLORS[original.resource_name], Color.WHITE)
			_tint_cloth(garment, index, original, color)


func _tint_cloth(part: MeshInstance3D, index: int, original: StandardMaterial3D, color: Color) -> void:
	var rarity: String = outfit_palette.get("rarity", "")
	if original and EquipmentVisual.RARITY_LOOK.has(rarity):
		var tint := original.albedo_color if color == Color.WHITE else color
		var weave := original.albedo_texture != null and color != Color.WHITE
		part.set_surface_override_material(index, EquipmentVisual.rarity_material(original, rarity, tint, weave))
		return
	if not original or color == Color.WHITE:
		part.set_surface_override_material(index, null)
	elif original.albedo_texture:
		var finish := ShaderMaterial.new()
		finish.shader = CLOTH_SHADER
		finish.set_shader_parameter("cloth_texture", original.albedo_texture)
		finish.set_shader_parameter("cloth_color", color)
		part.set_surface_override_material(index, finish)
	else:
		var finish := original.duplicate() as StandardMaterial3D
		finish.albedo_color = color
		part.set_surface_override_material(index, finish)


func _sync_outfit_effect() -> void:
	var rarity: String = outfit_palette.get("rarity", "") if is_instance_valid(garment) else ""
	var kit: Dictionary = outfit_palette.get("set", {})
	var signature := "%s:%s" % [rarity, kit]
	if signature == _outfit_fx_grade:
		return
	if is_instance_valid(_outfit_fx):
		_outfit_fx.hide()
		_outfit_fx.queue_free()
		_outfit_fx = null
	_outfit_fx_grade = signature
	if rarity not in ["purple", "gold"]:
		return
	if not is_instance_valid(_outfit_fx_anchor):
		_outfit_fx_anchor = BoneAttachment3D.new()
		_outfit_fx_anchor.bone_name = "spine"
		rig.add_child(_outfit_fx_anchor)
	_outfit_fx = EquipmentVisual.rarity_effect(_outfit_fx_anchor, rarity, Vector3(0.05, 0.12, 0.12), 0.66, kit)


func _tint(part: MeshInstance3D, index: int, tint: Color) -> void:
	if tint == Color.WHITE:
		part.set_surface_override_material(index, null)
		return
	var finish := part.mesh.surface_get_material(index).duplicate() as StandardMaterial3D
	finish.albedo_color *= tint
	part.set_surface_override_material(index, finish)
