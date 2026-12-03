extends Node3D

const CatalogHero = preload("res://assets/catalog_hero.gd")
const EquipmentFit = preload("res://equipment_fit.gd")
const AnimationSet = preload("res://assets/animation_set.gd")
const PoseMixer = preload("res://assets/pose_mixer.gd")

const MODELS := {
	"male": "res://assets/avatar_meshy.glb",
	"female": "res://assets/avatar_meshy_female.glb",
}
const FACE_PAINT := preload("res://assets/meshy_face.tres")
const HEROINE_FINISH := preload("res://assets/heroine_finish.gdshader")
const HEROINE_FACE_REFERENCE := preload("res://assets/heroine_face_reference.png")
const EXPRESSIONS := {
	3: preload("res://assets/meshy_face_stern.png"),
	5: preload("res://assets/meshy_face_kind.png"),
}
const SKIN := [Color("#d19774"), Color("#e8ad86"), Color("#a56643"), Color("#764831")]
const HAIR := [Color("#332318"), Color("#7c482d"), Color("#9c452b"), Color("#9f6d42")]
const HEROINE_SKIN_SCALE := [Vector3.ONE, Vector3(1.13, 1.28, 1.37),
	Vector3(0.78, 0.66, 0.58), Vector3(0.55, 0.41, 0.34)]
const HEROINE_HAIR := [Color("#35231e"), Color("#62402d"), Color("#923e24"), Color("#af794c")]
const SHAPES := {
	"TorsoSlim": ["torso", 1], "TorsoBroad": ["torso", 2],
	"ArmsSlim": ["arms", 1], "ArmsBroad": ["arms", 2],
	"LegsSlim": ["legs", 1], "LegsBroad": ["legs", 2],
	"HeadWide": ["head", 2], "FaceStern": ["face", 3], "FaceKind": ["face", 5],
}
const DRIVEN := [
	"hips", "spine", "upper_arm.R", "upper_arm.L", "forearm.R", "forearm.L",
	"thigh.R", "thigh.L", "shin.R", "shin.L", "foot.R", "foot.L",
]

var catalog: CatalogHero
var skeleton: Skeleton3D
var mesh: MeshInstance3D
var bones := {}
var hand_sockets := {}
var surfaces := {}
var gear := {}
var female := false
var gender := ""
var heroine_finishes: Array[ShaderMaterial] = []
var mixer: PoseMixer
var _mix_attempted := false
var _rest_bones: Array[int] = []
var _rest_parents: Array[Quaternion] = []
var _rest_factors: Array[Quaternion] = []
var _body_rests: Array[Quaternion] = []
var _rest_inverses: Array[Quaternion] = []
var _mix_hand_indices: Array[int] = []
var _mix_hand_rolls: Array[Quaternion] = []
var _hip_index := -1
var _hip_origin := Vector3.ZERO
var _leg_ratio := 1.0
static var walk: Dictionary
static var _reference_rests: Dictionary = {}
static var _reference_hips := Vector3.ZERO
static var _reference_leg := 0.0
static var _mix_warning := false


func configure(profile: String, appearance: Dictionary, directory := CatalogHero.MODELS) -> void:
	female = profile == "female"
	gender = profile
	if walk.is_empty():
		walk = JSON.parse_string(FileAccess.get_file_as_string("res://assets/meshy_walk.json"))
	if CatalogHero.available(profile, int(appearance.get("torso", 0))):
		catalog = CatalogHero.new()
		add_child(catalog)
		catalog.configure(profile, appearance, directory)
		skeleton = catalog.rig
		_prepare_bones()
		return
	var fallback := load(MODELS[profile]) as PackedScene
	var model: Node3D = fallback.instantiate()
	add_child(model)
	skeleton = model.find_children("*", "Skeleton3D", true, false)[0] as Skeleton3D
	mesh = model.find_child("MeshyBody", true, false) as MeshInstance3D
	var geometry := mesh.mesh as ArrayMesh
	_prepare_bones()
	for index in geometry.get_blend_shape_count():
		var shape_name := geometry.get_blend_shape_name(index)
		var option: Array = SHAPES[shape_name]
		mesh.set_blend_shape_value(index, float(int(appearance.get(option[0], 0)) == option[1]))
	for index in mesh.mesh.get_surface_count():
		var original := mesh.mesh.surface_get_material(index) as StandardMaterial3D
		if original:
			surfaces[original.resource_name] = index
	var skin_id := clampi(int(appearance.get("skin", 0)), 0, SKIN.size() - 1)
	if female:
		for index in mesh.mesh.get_surface_count():
			var original := mesh.mesh.surface_get_material(index) as StandardMaterial3D
			var finish := ShaderMaterial.new()
			finish.shader = HEROINE_FINISH
			finish.set_shader_parameter("sculpt_texture", original.albedo_texture)
			finish.set_shader_parameter("skin_scale", HEROINE_SKIN_SCALE[skin_id])
			if original.resource_name.begins_with("heroine_face_projection"):
				finish.set_shader_parameter("use_face_reference", true)
				finish.set_shader_parameter("face_reference", HEROINE_FACE_REFERENCE)
			mesh.set_surface_override_material(index, finish)
			heroine_finishes.append(finish)
	else:
		var paint := FACE_PAINT.duplicate() as ShaderMaterial
		paint.set_shader_parameter("skin_tint", SKIN[skin_id])
		var colors: Texture2D = EXPRESSIONS.get(int(appearance.get("face", 0)))
		if colors:
			paint.set_shader_parameter("face_colors", colors)
		mesh.set_surface_override_material(surfaces["skin"], paint)
	var hair_palette := HEROINE_HAIR if female else HAIR
	var hairstyle := int(appearance.get("hair", 2))
	if hairstyle not in [0, 1, 2, 8]:
		hairstyle = 2
	for style in [0, 2, 8]:
		var hair := model.find_child("Hair%s" % style, true, false) as MeshInstance3D
		hair.visible = style == hairstyle
		if int(appearance.get("head", 0)) == 2:
			hair.scale.x = 1.10 if female else 1.15
		if hair.visible:
			_tint(hair, 0, hair_palette[clampi(int(appearance.get("hair_color", 1)), 0, hair_palette.size() - 1)])


func _prepare_bones() -> void:
	for name in DRIVEN + ["hand.R", "hand.L"]:
		bones[name] = skeleton.find_bone(name)
	for side in ["R", "L"]:
		var wrist := Node3D.new()
		skeleton.add_child(wrist)
		wrist.transform = skeleton.get_bone_global_pose(bones["hand." + side])
		var grip := Node3D.new()
		wrist.add_child(grip)
		if catalog:
			grip.position = Vector3(0, .040, .016) if female else Vector3(0, .053, .028)
		else:
			grip.position = Vector3(0, .041, .013) if female else Vector3(0, .057, .022)
		grip.set_meta("fit_base", grip.transform)
		hand_sockets[side] = grip
		_fit_grip(side)


func _rig_scale() -> float:
	return (global_transform.affine_inverse() * skeleton.global_transform).basis.x.length()


func _fit_grip(side: String) -> void:
	EquipmentFit.settle(hand_sockets[side], EquipmentFit.grip_key(gender, side))


func refit(target := "") -> void:
	for side in ["R", "L"]:
		if target.is_empty() or target == "hand." + side:
			_fit_grip(side)
	if catalog and not target in ["hand.R", "hand.L"]:
		catalog.refit(target)


func _tint(part: MeshInstance3D, surface: int, color: Color) -> void:
	var base := part.mesh.surface_get_material(surface) as StandardMaterial3D
	var mat := base.duplicate() as StandardMaterial3D
	mat.albedo_color = color
	part.set_surface_override_material(surface, mat)


func dress(style: String, palette: Dictionary) -> bool:
	var fitted := catalog != null and catalog.wear(style)
	if palette == gear:
		return fitted
	gear = palette.duplicate()
	if catalog:
		catalog.color_outfit(palette)
		return fitted
	if female:
		for finish in heroine_finishes:
			for name in ["cloth", "pants", "hem"]:
				finish.set_shader_parameter("%s_color" % name, palette.get(name, Color.TRANSPARENT))
		return false
	for name in ["cloth", "hem", "pants", "belt", "boots"]:
		var surface: int = surfaces[name]
		if palette.has(name):
			_tint(mesh, surface, palette[name])
		else:
			mesh.set_surface_override_material(surface, null)
	return false


func _rotate(name: String, rotation: Vector3, phase: float = 0, weight: float = 0) -> void:
	var index: int = bones[name]
	var rest := skeleton.get_bone_global_rest(index).basis.get_rotation_quaternion()
	var world := Quaternion.from_euler(rotation)
	if weight > 0.001:
		var frames: Array = walk[name]
		var sample := phase * frames.size()
		var frame := int(sample) % frames.size()
		var next := (frame + 1) % frames.size()
		var first: Array = frames[frame]
		var second: Array = frames[next]
		var a := Quaternion(first[0], first[1], first[2], first[3]).normalized()
		var b := Quaternion(second[0], second[1], second[2], second[3]).normalized()
		world = world.slerp(a.slerp(b, fposmod(sample, 1.0)), weight)
	var local := rest.inverse() * world * rest
	skeleton.set_bone_pose_rotation(index, skeleton.get_bone_rest(index).basis.get_rotation_quaternion()
		* local)


static func _leg_length(rig: Skeleton3D) -> float:
	var hip := rig.get_bone_global_rest(rig.find_bone("thigh.R")).origin
	var knee := rig.get_bone_global_rest(rig.find_bone("shin.R")).origin
	var ankle := rig.get_bone_global_rest(rig.find_bone("foot.R")).origin
	return hip.distance_to(knee) + knee.distance_to(ankle)


static func _load_reference() -> bool:
	if not _reference_rests.is_empty():
		return true
	var scene := load(CatalogHero.model_path("male", 0, CatalogHero.directory_for("male", 0, false))) as PackedScene
	if not scene:
		return false
	var root := scene.instantiate()
	var rigs := root.find_children("*", "Skeleton3D", true, false)
	if rigs.size() != 1:
		root.free()
		return false
	var rig := rigs[0] as Skeleton3D
	for index in rig.get_bone_count():
		_reference_rests[String(rig.get_bone_name(index))] = rig.get_bone_global_rest(index).basis.get_rotation_quaternion()
	_reference_hips = rig.get_bone_rest(rig.find_bone("hips")).origin
	_reference_leg = _leg_length(rig)
	root.free()
	return true


func enable_mix(seed: int) -> bool:
	if _mix_attempted:
		return mixer != null
	_mix_attempted = true
	if not catalog:
		return false
	var player := catalog.animation
	var candidate := PoseMixer.new()
	var available := player.has_animation_library(PoseMixer.LIBRARY_NAME) or ResourceLoader.exists(PoseMixer.LIBRARY_PATH)
	if not available or not _load_reference() or not candidate.configure(player, null, seed):
		if not _mix_warning:
			push_warning("Библиотека анимаций недоступна. Используются прежние позы персонажей.")
			_mix_warning = true
		return false
	mixer = candidate
	var deltas: Array[Quaternion] = []
	for index in skeleton.get_bone_count():
		var name := String(skeleton.get_bone_name(index))
		var actual := skeleton.get_bone_global_rest(index).basis.get_rotation_quaternion()
		var reference: Quaternion = _reference_rests.get(name, actual)
		_body_rests.append(actual)
		_rest_inverses.append(actual.inverse())
		deltas.append((reference.inverse() * actual).normalized())
	for index in skeleton.get_bone_count():
		var parent := skeleton.get_bone_parent(index)
		var left := deltas[parent].inverse() if parent >= 0 else Quaternion.IDENTITY
		var right := deltas[index]
		if not left.is_equal_approx(Quaternion.IDENTITY) or not right.is_equal_approx(Quaternion.IDENTITY):
			_rest_bones.append(index)
			_rest_parents.append(left)
			_rest_factors.append(right)
	_hip_index = skeleton.find_bone("hips")
	_hip_origin = skeleton.get_bone_rest(_hip_index).origin
	_leg_ratio = _leg_length(skeleton) / _reference_leg if _reference_leg > 0.0 else 1.0
	for side in ["R", "L"]:
		_mix_hand_indices.append(bones["hand." + side])
		var sign_x: float = AnimationSet.HAND_ROLL_SIGN[side]
		_mix_hand_rolls.append(Quaternion(Vector3.UP, sign_x * AnimationSet.HAND_ROLL))
	return true


func mix_model_scale() -> float:
	return skeleton.global_basis.x.length()


func mix_anchor() -> Vector3:
	return _hip_origin + mixer.stance_anchor() * _leg_ratio


func apply_mix(source: Node3D, joints: Dictionary, delta: float, arm_pose: Dictionary = {},
		arm_weight := 0.0, hold_bow := false, carry_shield := false, two_handed := false, relaxed := false) -> void:
	transform = source.transform
	mixer.advance(delta)
	for slot in _rest_bones.size():
		var index := _rest_bones[slot]
		var local := skeleton.get_bone_pose_rotation(index)
		skeleton.set_bone_pose_rotation(index, (_rest_parents[slot] * local * _rest_factors[slot]).normalized())
	if not is_equal_approx(_leg_ratio, 1.0) or not _hip_origin.is_equal_approx(_reference_hips):
		var shift := skeleton.get_bone_pose_position(_hip_index) - _reference_hips
		skeleton.set_bone_pose_position(_hip_index, _hip_origin + shift * _leg_ratio)
	for slot in _mix_hand_indices.size():
		var index := _mix_hand_indices[slot]
		skeleton.set_bone_pose_rotation(index, (skeleton.get_bone_pose_rotation(index) * _mix_hand_rolls[slot]).normalized())
	if arm_weight > 0.0:
		var round_active := mixer.overlay_priority() == PoseMixer.Priority.ROUND
		if (hold_bow and mixer.active_overlay() == &"shoot") or (carry_shield and round_active):
			arm_weight = 0.0
		elif two_handed and round_active:
			arm_weight *= AnimationSet.TWO_HANDED_ROUND_WEIGHT
	if arm_weight > 0.0:
		for name in arm_pose:
			var index: int = bones[name]
			var parent := skeleton.get_bone_parent(index)
			var parent_rest := _body_rests[parent] if parent >= 0 else Quaternion.IDENTITY
			var bone_rest := _body_rests[index]
			var preserved := (parent_rest * skeleton.get_bone_pose_rotation(index) * _rest_inverses[index]).normalized()
			var replacement := Quaternion.from_euler(arm_pose[name])
			var delta_pose := preserved.slerp(replacement, arm_weight)
			var inverse_parent := _rest_inverses[parent] if parent >= 0 else Quaternion.IDENTITY
			skeleton.set_bone_pose_rotation(index, (inverse_parent * delta_pose * bone_rest).normalized())
	if relaxed and mixer.active_overlay() == &"":
		var width := 0.14
		if catalog and catalog.fitted_build == 1:
			width = 0.25
		elif catalog and (catalog.garment or catalog.fitted_build == 2):
			width = 0.18
		for side in ["R", "L"]:
			var index: int = bones["upper_arm." + side]
			var parent := skeleton.get_bone_parent(index)
			var outward := signf(skeleton.get_bone_global_rest(index).origin.x)
			var spread := Quaternion(Vector3.BACK, outward * width * mixer.idle_weight())
			var in_parent := _rest_inverses[parent] * spread * _body_rests[parent]
			var rotation := skeleton.get_bone_pose_rotation(index)
			skeleton.set_bone_pose_rotation(index, (in_parent * rotation).normalized())
	_sync_sockets(source, joints)


func pose(source: Node3D, joints: Dictionary, phase: float, walking: float, time: float) -> void:
	transform = source.transform
	var stride := sin(phase * TAU) * walking
	_rotate("spine", Vector3(0.014 * sin(time * 2.3), 0.025 * stride, 0.012 * stride))
	for limb in [["R", -1.0], ["L", 1.0]]:
		var side: String = limb[0]
		var sign_x: float = limb[1]
		var arm: Node3D = joints["Arm" + side][0]
		var leg: Node3D = joints["Leg" + side][0]
		var arm_rest := 0.23 if catalog else (0.31 if female else 0.49)
		_rotate("upper_arm." + side, Vector3(arm.rotation.x * 0.72, 0, -sign_x * arm_rest + arm.rotation.z))
		_rotate("forearm." + side, Vector3(-0.12 - maxf(0.0, -arm.rotation.x) * 0.31, 0, 0))
		if catalog:
			var hand_index: int = bones["hand." + side]
			var base := skeleton.get_bone_rest(hand_index).basis.get_rotation_quaternion()
			skeleton.set_bone_pose_rotation(hand_index, base * Quaternion(Vector3.UP, sign_x * 1.10))
		var foot_swing := clampf(leg.rotation.x, -0.75, 0.75)
		var knee := maxf(0.0, -foot_swing) * 0.55
		_rotate("thigh." + side, Vector3(foot_swing, 0, 0), phase, walking)
		_rotate("shin." + side, Vector3(knee, 0, 0), phase, walking)
		_rotate("foot." + side, Vector3(-foot_swing * 0.64 - knee, 0, 0), phase, walking)
	_sync_sockets(source, joints)


func _sync_sockets(source: Node3D, joints: Dictionary) -> void:
	skeleton.force_update_all_bone_transforms()
	for side in ["R", "L"]:
		var arm: Node3D = joints["Arm" + side][0]
		var palm := arm.find_child("Palm*", false, false) as Node3D
		var hand := skeleton.get_bone_global_pose(bones["hand." + side])
		var grip: Node3D = hand_sockets[side]
		grip.get_parent_node_3d().transform = hand
		# Held gear keeps its own size whatever the rig is scaled to.
		grip.basis = grip.basis.orthonormalized().scaled(Vector3.ONE / _rig_scale())
		var handle := hand * grip.position
		arm.position = source.to_local(skeleton.to_global(handle)) - arm.basis * palm.position
