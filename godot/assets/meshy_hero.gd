extends Node3D

const MODEL := preload("res://assets/avatar_meshy.glb")
const FACE_PAINT := preload("res://assets/meshy_face.tres")
const EXPRESSIONS := {
	3: preload("res://assets/meshy_face_stern.png"),
	5: preload("res://assets/meshy_face_kind.png"),
}
const SKIN := [Color("#d19774"), Color("#e8ad86"), Color("#a56643"), Color("#764831")]
const HAIR := [Color("#332318"), Color("#7c482d"), Color("#9c452b"), Color("#c89451")]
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

var skeleton: Skeleton3D
var mesh: MeshInstance3D
var bones := {}
var surfaces := {}
var gear := {}
static var walk: Dictionary


func configure(appearance: Dictionary) -> void:
	if walk.is_empty():
		walk = JSON.parse_string(FileAccess.get_file_as_string("res://assets/meshy_walk.json"))
	var model := MODEL.instantiate()
	add_child(model)
	skeleton = model.find_children("*", "Skeleton3D", true, false)[0] as Skeleton3D
	mesh = model.find_child("MeshyBody", true, false) as MeshInstance3D
	var geometry := mesh.mesh as ArrayMesh
	for name in DRIVEN + ["hand.R", "hand.L"]:
		bones[name] = skeleton.find_bone(name)
	for index in geometry.get_blend_shape_count():
		var shape_name := geometry.get_blend_shape_name(index)
		var option: Array = SHAPES[shape_name]
		mesh.set_blend_shape_value(index, float(int(appearance.get(option[0], 0)) == option[1]))
	for index in mesh.mesh.get_surface_count():
		var original := mesh.mesh.surface_get_material(index) as StandardMaterial3D
		if original:
			surfaces[original.resource_name] = index
	var paint := FACE_PAINT.duplicate() as ShaderMaterial
	paint.set_shader_parameter("skin_tint", SKIN[clampi(int(appearance.get("skin", 0)), 0, SKIN.size() - 1)])
	var expression := int(appearance.get("face", 0))
	if EXPRESSIONS.has(expression):
		paint.set_shader_parameter("face_colors", EXPRESSIONS[expression])
	mesh.set_surface_override_material(surfaces["skin"], paint)
	for style in [0, 2, 8]:
		var hair := model.find_child("Hair%s" % style, true, false) as MeshInstance3D
		hair.visible = style == int(appearance.get("hair", 0))
		if int(appearance.get("head", 0)) == 2:
			hair.scale.x = 1.15
		if hair.visible:
			_tint(hair, 0, HAIR[clampi(int(appearance.get("hair_color", 1)), 0, HAIR.size() - 1)])


func _tint(part: MeshInstance3D, surface: int, color: Color) -> void:
	var base := part.mesh.surface_get_material(surface) as StandardMaterial3D
	var mat := base.duplicate() as StandardMaterial3D
	mat.albedo_color = color
	part.set_surface_override_material(surface, mat)


func color_outfit(palette: Dictionary) -> void:
	if palette == gear:
		return
	gear = palette.duplicate()
	for name in ["cloth", "hem", "pants", "belt", "boots"]:
		var surface: int = surfaces[name]
		if palette.has(name):
			_tint(mesh, surface, palette[name])
		else:
			mesh.set_surface_override_material(surface, null)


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


func pose(source: Node3D, joints: Dictionary, phase: float, walking: float, time: float) -> void:
	transform = source.transform
	var stride := sin(phase * TAU) * walking
	_rotate("spine", Vector3(0.014 * sin(time * 2.3), 0.025 * stride, 0.012 * stride))
	for limb in [["R", -1.0], ["L", 1.0]]:
		var side: String = limb[0]
		var sign_x: float = limb[1]
		var arm: Node3D = joints["Arm" + side][0]
		var leg: Node3D = joints["Leg" + side][0]
		_rotate("upper_arm." + side, Vector3(arm.rotation.x * 0.72, 0, -sign_x * 0.49 + arm.rotation.z))
		_rotate("forearm." + side, Vector3(-0.12 - maxf(0.0, -arm.rotation.x) * 0.31, 0, 0))
		var foot_swing := clampf(leg.rotation.x, -0.75, 0.75)
		var knee := maxf(0.0, -foot_swing) * 0.55
		_rotate("thigh." + side, Vector3(foot_swing, 0, 0), phase, walking)
		_rotate("shin." + side, Vector3(knee, 0, 0), phase, walking)
		_rotate("foot." + side, Vector3(-foot_swing * 0.64 - knee, 0, 0), phase, walking)
	skeleton.force_update_all_bone_transforms()
	for side in ["R", "L"]:
		var arm: Node3D = joints["Arm" + side][0]
		var palm := arm.find_child("Palm*", false, false) as Node3D
		var hand := skeleton.get_bone_global_pose(bones["hand." + side])
		var handle := hand.origin - 0.056 * hand.basis.y
		arm.position = source.to_local(skeleton.to_global(handle)) - arm.basis * palm.position
