extends RefCounted

# Placement corrections saved from the admin fitting room. A missing entry leaves the coded placement.
static var entries := {}


static func load_saved() -> void:
	if not OS.has_feature("web"):
		return
	var raw: Variant = JavaScriptBridge.eval("window.parent.heroRemoteFit || ''")
	var doc: Variant = JSON.parse_string(raw) if raw is String and not raw.is_empty() else null
	entries = doc.get("entries", {}) if doc is Dictionary else {}


static func item_key(gender: String, slot: String, shape: String, asset: String = "", stowed := false) -> String:
	return "%s/%s/%s%s%s" % [gender, slot, shape, "/" + asset if not asset.is_empty() and asset != shape else "",
		"/stowed" if stowed else ""]


static func garment_key(gender: String, build: int, garment: String) -> String:
	return "%s/%d/outfit/%s" % [gender, build, garment]


static func grip_key(gender: String, side: String) -> String:
	return gender + "/hand." + side


static func correction(key: String, fallback := "") -> Dictionary:
	# An item with a model of its own may carry its own correction; otherwise the shape's applies.
	var entry: Dictionary = entries.get(key, {})
	return entry if not entry.is_empty() or fallback.is_empty() else entries.get(fallback, {})


static func settle(node: Node3D, key: String, fallback := "") -> void:
	# The coded transform stays in "fit_base", so a new correction replaces the previous one.
	node.set_meta("fit_key", key)
	node.set_meta("fit_fallback", fallback)
	node.set_meta("fit", correction(key, fallback))
	place(node, node.get_meta("fit"), node.get_meta("fit_base"))


static func place(node: Node3D, fit: Dictionary, base: Transform3D) -> void:
	node.transform = base
	node.position += offset(fit)
	node.basis *= Basis.from_euler(angles(fit))
	node.basis *= Basis.from_scale(scaling(fit))


static func offset(fit: Dictionary) -> Vector3:
	return _vector(fit.get("offset"), Vector3.ZERO)


static func angles(fit: Dictionary) -> Vector3:
	# Euler angles read in the order YXZ, as Basis.from_euler does.
	return _vector(fit.get("rotate"), Vector3.ZERO) * (PI / 180.0)


static func scaling(fit: Dictionary) -> Vector3:
	return _vector(fit.get("scale"), Vector3.ONE)


static func shape(part: MeshInstance3D, rig: Skeleton3D, bones: Dictionary, key: String, units: float,
		fallback := "") -> void:
	# Skinned cloth follows the bones, so both corrections go into the bind space,
	# where the skeleton has not deformed anything yet: each bone's region is scaled
	# around its joint, and the garment is moved around its own centre.
	var original: Skin = part.get_meta("fit_skin") if part.has_meta("fit_skin") else part.skin
	if original == null:
		return
	var fit := correction(key, fallback)
	var change := Transform3D()
	if not fit.is_empty():
		var center := part.get_aabb().get_center()
		change = Transform3D(Basis.from_euler(angles(fit)).scaled_local(scaling(fit)),
			center + offset(fit) / units) * Transform3D(Basis(), -center)
	var shaped := not fit.is_empty()
	var scales: Array[Vector3] = []
	for index in original.get_bind_count():
		var scale: Vector3 = bones.get(_bound_bone(rig, original, index), Vector3.ONE)
		scales.append(scale)
		shaped = shaped or scale != Vector3.ONE
	if not shaped:
		if part.has_meta("fit_skin"):
			part.skin = original
			part.remove_meta("fit_skin")
		return
	if not part.has_meta("fit_skin"):
		part.set_meta("fit_skin", original)
		part.skin = original.duplicate() as Skin
	for index in original.get_bind_count():
		(part.skin as Skin).set_bind_pose(index,
			Transform3D(Basis.from_scale(scales[index]), Vector3.ZERO) * original.get_bind_pose(index) * change)


static func unchanged(entry: Dictionary) -> bool:
	return offset(entry).is_zero_approx() and angles(entry).is_zero_approx() and scaling(entry).is_equal_approx(Vector3.ONE)


static func body(gender: String) -> Dictionary:
	return entries.get(gender + "/body", {})


static func body_size(gender: String) -> float:
	return float(body(gender).get("size", 1.0))


static func _bound_bone(rig: Skeleton3D, skin: Skin, index: int) -> String:
	var bone := skin.get_bind_bone(index)
	return skin.get_bind_name(index) if bone < 0 else rig.get_bone_name(bone)


static func _vector(value: Variant, fallback: Vector3) -> Vector3:
	if value is Array and value.size() == 3:
		return Vector3(float(value[0]), float(value[1]), float(value[2]))
	return fallback
