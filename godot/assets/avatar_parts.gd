extends RefCounted

# Width and depth vary at fixed joint and equipment attachment points.
const TORSO := [
	Vector2(1, 1), Vector2(0.77, 0.89), Vector2(1.29, 1.05), Vector2(0.96, 1.31),
	Vector2(1.07, 0.78), Vector2(0.84, 1.13), Vector2(1.19, 1.24), Vector2(0.89, 0.76),
	Vector2(1.31, 0.88), Vector2(0.91, 1.03),
]
const ARMS := [
	Vector2(1, 1), Vector2(0.74, 0.83), Vector2(1.22, 0.96), Vector2(0.86, 1.18),
	Vector2(0.95, 1.29), Vector2(1.25, 1.18), Vector2(0.91, 0.74), Vector2(0.76, 1.11),
	Vector2(1.13, 0.86), Vector2(0.98, 0.84),
]
const LEGS := [
	Vector2(1, 1), Vector2(0.79, 0.92), Vector2(1.16, 0.82), Vector2(0.91, 1.20),
	Vector2(0.78, 1.06), Vector2(1.23, 1.14), Vector2(0.95, 0.83), Vector2(1.02, 1.23),
	Vector2(1.17, 0.99), Vector2(0.87, 1.10),
]
const STATURE := [1.0, 1.12, 0.89, 1.07, 0.94, 0.88, 1.11, 0.97, 0.92, 1.05]
const HEADS := [
	Vector3.ONE, Vector3(0.83, 1.21, 0.96), Vector3(1.20, 0.87, 1.06),
	Vector3(0.89, 1.07, 1.16), Vector3(1.12, 1.11, 0.88), Vector3(0.84, 0.91, 1.06),
	Vector3(1.14, 0.96, 0.85), Vector3(0.91, 1.20, 0.91),
	Vector3(1.18, 0.88, 1.11), Vector3(0.98, 0.97, 1.18),
]
# Brow lift, eye height, nose width, nose projection and mouth width.
const FACES := [
	[0.0, 1.0, 1.0, 1.0, 1.0], [0.025, 0.69, 0.74, 1.46, 0.99],
	[-0.015, 1.18, 1.44, 0.69, 0.82], [0.031, 1.29, 0.84, 1.12, 1.25],
	[-0.022, 0.72, 1.18, 1.27, 1.19], [0.009, 0.83, 1.38, 0.84, 0.94],
	[0.016, 1.22, 0.77, 0.87, 0.78], [-0.019, 0.85, 1.27, 1.29, 1.26],
	[0.021, 1.04, 1.02, 0.72, 1.18], [-0.012, 1.12, 0.86, 1.23, 0.91],
]
const HAIR_PALETTES := [
	[Color("#472a20"), Color("#392823"), Color("#1d1c22"), Color("#79502d"), Color("#534237"),
		Color("#8a4025"), Color("#37312e"), Color("#786e63"), Color("#25202a"), Color("#603629")],
	[Color("#945131"), Color("#64402d"), Color("#974328"), Color("#5c3430"), Color("#26202a"),
		Color("#b88d53"), Color("#703634"), Color("#635548"), Color("#3b2926"), Color("#ae633b")],
]
const SKIN_TONES := [Color.TRANSPARENT, Color("#e8ad86"), Color("#a56643"), Color("#764831")]
const HAIR_COLORS := [Color("#332318"), Color("#7c482d"), Color("#9c452b"), Color("#c89451")]

const HAIR_LOCK := preload("res://assets/work/fallback-hair-lock.glb")


static func clothing_fit(appearance: Dictionary) -> Vector3:
	var torso: Vector2 = TORSO[_part(appearance, "torso")]
	return Vector3(torso.x, 1.0, torso.y)


static func apply(body: Node3D, outfit: Node3D, appearance: Dictionary, female: bool) -> void:
	var torso: Vector2 = TORSO[_part(appearance, "torso")]
	var arms: Vector2 = ARMS[_part(appearance, "arms")]
	var leg_index := _part(appearance, "legs")
	var legs: Vector2 = LEGS[leg_index]
	body.scale.y = STATURE[leg_index]
	outfit.scale.y = body.scale.y
	_fit_meshes(body, ["Chest", "Pelvis", "Bust*"], torso)
	_fit_meshes(outfit, ["Shirt", "Fitted*Shirt*Front", "TrouserWaist", "Belt"], torso)
	var buckle := outfit.find_child("Buckle", true, false) as Node3D
	buckle.position.z *= torso.y
	for joint_name in ["ArmR", "ArmL"]:
		var joint := body.find_child(joint_name, true, false) as Node3D
		var sleeve := outfit.find_child(joint_name, true, false) as Node3D
		joint.position.x *= torso.x
		sleeve.position.x = joint.position.x
	_fit_meshes(body, ["BareArm*", "Palm*"], arms)
	_fit_meshes(outfit, ["Sleeve*", "Cuff*"], arms)
	_fit_meshes(body, ["BareLeg*", "BareFoot*"], legs)
	_fit_meshes(outfit, ["TrouserLeg*", "Boot*"], legs)

	var head := body.find_child("HeadRig", true, false) as Node3D
	head.scale = HEADS[_part(appearance, "head")]
	head.position = Vector3.UP * 1.41 * (1.0 - head.scale.y)
	var hair_id := _part(appearance, "hair")
	var face := body.find_child("FaceFeatures", true, false) as Node3D
	var hair := body.find_child("HairStyle", true, false) as Node3D
	var tint: Color = HAIR_PALETTES[1 if female else 0][hair_id]
	if appearance.has("hair_color"):
		tint = HAIR_COLORS[_part(appearance, "hair_color", HAIR_COLORS.size() - 1)]
		var hair_material := _mat(tint)
		for mesh in face.find_children("Brow*", "MeshInstance3D", false, false):
			mesh.material_override = hair_material
		if hair_id == 0:
			for mesh in hair.find_children("*", "MeshInstance3D", false, false):
				mesh.material_override = hair_material
	var skin_id := _part(appearance, "skin", SKIN_TONES.size() - 1)
	if skin_id != 0:
		var skin_material := _mat(SKIN_TONES[skin_id])
		var nose_material := _mat(SKIN_TONES[skin_id].lerp(Color("#b94f38"), 0.17))
		for mesh in body.find_children("*", "MeshInstance3D", true, false):
			var material: Material = mesh.mesh.surface_get_material(0)
			if material != null and material.resource_name == "skin":
				mesh.material_override = skin_material
			elif material != null and material.resource_name == "nose":
				mesh.material_override = nose_material
	_shape_face(face, _part(appearance, "face"), tint, female)
	_style_hair(hair, hair_id, tint)


static func _shape_face(face: Node3D, id: int, tint: Color, female: bool) -> void:
	if id == 0:
		return
	var traits: Array = FACES[id]
	for node in face.get_children():
		var mesh := node as MeshInstance3D
		if mesh.name.begins_with("Brow"):
			mesh.position.y += traits[0]
			mesh.rotation.z += signf(mesh.position.x) * (0.24 if id in [4, 7, 9] else -0.16)
		elif mesh.name.begins_with("Eye") or mesh.name.begins_with("Pupil"):
			mesh.scale.y *= traits[1]
		elif mesh.name == &"Nose":
			mesh.scale.x *= traits[2]
			mesh.scale.z *= traits[3]
		elif mesh.name == &"Mouth":
			mesh.scale.x *= traits[4]
		elif mesh.name == &"Stubble":
			mesh.visible = id in [1, 7]
	var pigment := _mat(tint.darkened(0.2))
	if not female and id in [3, 6, 8]:
		if id == 3:
			_volume(face, pigment, Vector3(0, 1.403, 0.088), Vector3(0.307, 0.202, 0.24))
		elif id == 8:
			_volume(face, pigment, Vector3(0, 1.414, 0.15), Vector3(0.111, 0.14, 0.136))
		for side in [-1.0, 1.0]:
			var whisker := _volume(face, pigment,
				Vector3(0.065 * side, 1.486, 0.17), Vector3(0.16, 0.046, 0.054))
			whisker.rotation.z = side * (0.3 if id == 6 else -0.22)
	elif id in [2, 5, 8]:
		var accent := _mat(Color("#86513e"))
		for side in [-1.0, 1.0]:
			for dot in range(3 if id == 5 else 1):
				_volume(face, accent, Vector3((0.11 + 0.026 * dot) * side, 1.544 - 0.012 * dot,
					0.151 - 0.014 * dot), Vector3.ONE * 0.021)


static func _style_hair(hair: Node3D, id: int, tint: Color) -> void:
	if id == 0:
		return
	for mesh in hair.get_children():
		mesh.hide()
	if id == 1:
		return  # Shaved head.
	var color := _mat(tint)
	var accent := _mat(tint.lightened(0.13))
	_volume(hair, color, Vector3(0, 1.694, -0.042), Vector3(0.465, 0.251, 0.381))
	match id:
		2: # Side-swept forelock.
			_volume(hair, accent, Vector3(-0.073, 1.784, 0.094), Vector3(0.34, 0.188, 0.257)).rotation.z = 0.36
		3: # Bob tucked behind the ears.
			for side in [-1.0, 1.0]:
				_volume(hair, color, Vector3(side * 0.172, 1.59, -0.053), Vector3(0.189, 0.351, 0.324))
		4: # High bun.
			_volume(hair, accent, Vector3(0, 1.899, -0.096), Vector3(0.263, 0.235, 0.246))
		5: # Twin buns.
			for side in [-1.0, 1.0]:
				_volume(hair, accent, Vector3(side * 0.221, 1.75, -0.022), Vector3.ONE * 0.237)
		6: # Raised crest.
			for index in range(3):
				_volume(hair, accent, Vector3(0, 1.817 + 0.025 * index, -0.133 + 0.086 * index),
					Vector3(0.154, 0.244, 0.142)).rotation.x = -0.26
		7: # Low ponytail.
			for index in range(3):
				_volume(hair, color, Vector3(0.043, 1.63 - 0.13 * index, -0.22 - 0.045 * index),
					Vector3(0.181 - 0.028 * index, 0.248, 0.183 - 0.025 * index)).rotation.x = 0.34
		8: # Tight curls.
			for index in range(9):
				var angle := TAU * index / 9.0
				var position := Vector3(cos(angle) * 0.18, 1.728 + 0.033 * (index % 2), sin(angle) * 0.14 - 0.027)
				_volume(hair, accent if index % 3 == 0 else color, position, Vector3.ONE * 0.181)
		9: # Side braid.
			for index in range(5):
				var position := Vector3(0.192 + 0.012 * (index % 2), 1.656 - 0.082 * index,
					-0.041 + 0.034 * index)
				_volume(hair, accent if index % 2 else color, position,
					Vector3(0.157 - 0.014 * index, 0.131, 0.152 - 0.013 * index))


static func _mat(color: Color) -> StandardMaterial3D:
	var material := StandardMaterial3D.new()
	material.albedo_color = color
	material.roughness = 0.88
	return material


static func _volume(parent: Node3D, material: StandardMaterial3D, offset: Vector3, size: Vector3) -> Node3D:
	var lock := HAIR_LOCK.instantiate() as Node3D
	parent.add_child(lock)
	lock.position = offset
	lock.scale = size
	for part: MeshInstance3D in lock.find_children("*", "MeshInstance3D", true, false):
		var source := part.get_active_material(0) as StandardMaterial3D
		var finish := source.duplicate() as StandardMaterial3D
		finish.albedo_color *= material.albedo_color
		part.material_override = finish
	return lock


static func _part(appearance: Dictionary, category: String, maximum: int = 9) -> int:
	return clampi(int(appearance.get(category, 0)), 0, maximum)


static func _fit_meshes(model: Node3D, names: Array, dimensions: Vector2) -> void:
	for mesh_name in names:
		for mesh in model.find_children(mesh_name, "MeshInstance3D", true, false):
			mesh.scale *= Vector3(dimensions.x, 1.0, dimensions.y)
