extends "res://hero_equipment.gd"

# The admin fitting room: the equipment preview, driven by the admin page instead of the game.
const EquipmentFit = preload("res://equipment_fit.gd")

const ACTIONS := ["attack", "strike", "magic", "shoot", "defend", "talk", "potion", "flee"]
const ITEM_TARGETS := ["hand.R", "hand.L", "head", "accessory", "main_hand", "off_hand", "back"]
const HOME_FOCUS := Vector3(0, .94, 0)
const CAMERA_OFFSET := Vector3(0, .46, 4.5)
const MARKER_RADIUS := .022

var pose := "idle"
var pose_clock := 0.0
var zoom := 1.0
var target := ""
var dragging := false
var focus := HOME_FOCUS
var look := ""
var keys := {}
var key_fallbacks := {}
var keys_seen := ""
var last_input := ""
var input_seq := -1
var markers := {}


func _ready() -> void:
	super()
	# The avatar poses the hands first, so a drag is read against this frame's grip, not the last one.
	avatar.process_priority = -1
	var sphere := SphereMesh.new()
	sphere.radius = MARKER_RADIUS
	sphere.height = MARKER_RADIUS * 2
	var paint := StandardMaterial3D.new()
	paint.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	paint.no_depth_test = true  # the grip stays visible behind what the hand holds
	paint.albedo_color = Color("#ffd27a")
	for side in ["R", "L"]:
		var marker := MeshInstance3D.new()
		marker.mesh = sphere
		marker.material_override = paint
		marker.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(marker)
		markers[side] = marker


func _process(delta: float) -> void:
	var raw := _read("heroRemoteFitting")
	if not raw.is_empty() and raw != last_request:
		var request: Variant = JSON.parse_string(raw)
		if request is Dictionary:
			last_request = raw
			_apply(request)
	_handle_input()
	if avatar.fit_profile.is_empty():
		avatar.hide()
		return
	avatar.show()
	var blend := 1.0 if still else 1.0 - exp(-delta * 15.0)
	avatar.rotation.y = lerp_angle(avatar.rotation.y, target_angle, blend)
	_pose(delta)
	camera.position = camera.position.lerp(focus + CAMERA_OFFSET, blend)
	camera.size = lerpf(camera.size, 2.13 / zoom, blend)
	_mark()
	if not ready_sent:
		ready_sent = true
		_notify_ready.call_deferred()


func _apply(request: Dictionary) -> void:
	# The look is rebuilt only when it changes, so turning the character stays cheap.
	var seen := JSON.stringify([request.get("gender"), request.get("appearance"),
		request.get("equipment"), request.get("details")])
	if seen != look:
		look = seen
		apply_look(request)
		focus = _refocus()
	var next_pose: String = request.get("pose", "idle")
	if next_pose != pose:
		pose = next_pose
		pose_clock = 0.0
		focus = _refocus()
	target_angle = float(request.get("angle", -0.30))
	still = bool(request.get("still", false))
	zoom = clampf(float(request.get("zoom", 1.0)), .4, 6.0)
	var next: String = request.get("target", "")
	if next != target:
		target = next
		focus = _refocus()
	var entries: Dictionary = request.get("fit", {}).get("entries", {})
	# The page echoes what the drag has just changed; only somebody else's edit rebuilds the avatar.
	if entries != EquipmentFit.entries:
		EquipmentFit.entries = entries.duplicate(true)
		avatar.refit()
	_publish_keys()


func _handle_input() -> void:
	# The page queues its intents until they are acknowledged: nothing is lost between two frames.
	var raw := _read("heroRemoteFittingInput")
	if raw.is_empty() or raw == last_input:
		return
	last_input = raw
	var intents: Variant = JSON.parse_string(raw)
	if not intents is Array or intents.is_empty():
		return
	for intent in intents:
		if int(intent.get("seq", 0)) > input_seq:
			_run(intent)
	_post({"type": "hero-remote-fitting-ack", "seq": input_seq})


func _run(intent: Dictionary) -> void:
	input_seq = int(intent.get("seq", 0))
	var view := get_viewport().get_visible_rect().size
	match String(intent.get("kind", "")):
		"pick":
			_post({"type": "hero-remote-fitting-pick", "target": _pick(intent)})
		"drag":
			dragging = true
			# Fractions of the view, turned into metres along the camera's own axes.
			_move((camera.global_basis.x * (float(intent.get("dx", 0)) * view.x)
				+ camera.global_basis.y * (-float(intent.get("dy", 0)) * view.y)
				+ camera.global_basis.z * (float(intent.get("depth", 0)) * view.y)) * camera.size / view.y)
		"nudge":
			dragging = true
			# Metres to the right, up and towards the viewer, along the camera's axes.
			var step := Vector3(float(intent.get("x", 0)), float(intent.get("y", 0)), float(intent.get("depth", 0)))
			_move(camera.global_basis * step)
		"release":
			dragging = false


func _pick(intent: Dictionary) -> String:
	var view := get_viewport().get_visible_rect().size
	var at := Vector2(float(intent.get("x", 0)) * view.x, float(intent.get("y", 0)) * view.y)
	var candidates: Array = ITEM_TARGETS.duplicate()
	if keys.has("off_hand/stowed"):
		candidates[candidates.find("off_hand")] = "off_hand/stowed"
	if is_instance_valid(avatar.meshy) and avatar.meshy.catalog:
		candidates.append_array(avatar.meshy.catalog.pick_order())
	for candidate in candidates:
		var node := _target(candidate)
		if node == null or not node.is_visible_in_tree():
			continue
		if candidate.begins_with("hand."):
			var reach := camera.unproject_position(node.global_position).distance_to(at)
			if reach <= .03 * view.y:
				return candidate
		elif _covers(node, at):
			return candidate
	return ""


func _covers(node: Node3D, at: Vector2) -> bool:
	var meshes: Array = [node] if node is MeshInstance3D else node.find_children("*", "MeshInstance3D", true, false)
	for child in meshes:
		var mesh := child as MeshInstance3D
		var box := mesh.global_transform * mesh.get_aabb()
		var rect := Rect2(camera.unproject_position(box.position), Vector2.ZERO)
		for corner in 8:
			rect = rect.expand(camera.unproject_position(box.get_endpoint(corner)))
		if rect.has_point(at):
			return true
	return false


func _move(world: Vector3) -> void:
	var node := _target(target)
	var key: String = keys.get(target, "")
	if node == null or key.is_empty():
		return
	var local: Vector3
	if node is MeshInstance3D:
		# Cloth is corrected around the character in metres, whatever pose it is in.
		local = avatar.basis.inverse() * world
	else:
		var parent := node.get_parent() as Node3D
		local = parent.to_local(parent.global_position + world) - parent.to_local(parent.global_position)
	var entry := EquipmentFit.correction(key, key_fallbacks.get(target, "")).duplicate(true)
	var moved := EquipmentFit.offset(entry) + local
	entry["offset"] = [snappedf(moved.x, .0001), snappedf(moved.y, .0001), snappedf(moved.z, .0001)]
	_store(entry)


func _store(entry: Dictionary) -> void:
	var key: String = keys.get(target, "")
	if EquipmentFit.unchanged(entry):
		EquipmentFit.entries.erase(key)
	else:
		EquipmentFit.entries[key] = entry
	avatar.refit(target)
	_post({"type": "hero-remote-fitting-entry", "target": target, "key": key, "entry": entry})


func _target(name: String) -> Node3D:
	if not is_instance_valid(avatar.meshy):
		return null
	if name.begins_with("hand."):
		return avatar.meshy.hand_sockets.get(name.trim_prefix("hand."))
	if name.trim_suffix("/stowed") in ITEM_TARGETS:
		return avatar.generated.get(name.trim_suffix("/stowed"))
	return avatar.meshy.catalog.layer(name) if avatar.meshy.catalog else null


func _refocus() -> Vector3:
	var node := _target(target)
	return _center(node) if node else HOME_FOCUS


func _center(node: Node3D) -> Vector3:
	var meshes: Array = [node] if node is MeshInstance3D else node.find_children("*", "MeshInstance3D", true, false)
	if meshes.is_empty():
		return node.global_position
	var box := (meshes[0] as MeshInstance3D).global_transform * (meshes[0] as MeshInstance3D).get_aabb()
	for child in meshes.slice(1):
		var mesh := child as MeshInstance3D
		box = box.merge(mesh.global_transform * mesh.get_aabb())
	return box.get_center()


func _pose(delta: float) -> void:
	avatar.set_seated(pose == "sit")
	var clock := 0.0 if still or dragging else delta
	if pose == "walk":
		avatar.animate(delta, clock * 1.42, 1.45, "idle", 1.0)
	elif pose in ACTIONS:
		avatar.animate(delta, 0.0, 0.0, pose, pose_clock)
	else:
		avatar.animate(clock, 0.0, 0.0, "idle", 1.0)
		if pose == "sit":
			avatar.sit_at_table(pose_clock, Vector3.ZERO)
		elif pose == "prayer":
			avatar.prayer_pose(1.0, pose_clock)
	pose_clock = fposmod(pose_clock + clock, 1.1)


func _mark() -> void:
	for side in ["R", "L"]:
		var marker: MeshInstance3D = markers[side]
		var grip: Node3D = _target("hand." + side)
		var shown := grip != null and grip.is_visible_in_tree()
		marker.visible = shown
		if shown:
			marker.global_position = grip.global_position
			marker.scale = Vector3.ONE * (1.6 if target == "hand." + side else 1.0)


func _publish_keys() -> void:
	# The scene owns the rules of the keys; the page only stores what it is told.
	var seen := {}
	var fallbacks := {}
	if is_instance_valid(avatar.meshy):
		if avatar.meshy.catalog:
			seen.merge(avatar.meshy.catalog.fit_keys())
			fallbacks.merge(avatar.meshy.catalog.fit_fallbacks())
		for side in ["R", "L"]:
			seen["hand." + side] = EquipmentFit.grip_key(avatar.fit_profile, side)
	for slot in ["main_hand", "off_hand", "accessory"]:
		var model: Node3D = avatar.generated.get(slot)
		if model and model.has_meta("fit_key"):
			var key: String = model.get_meta("fit_key")
			var item_target: String = slot + "/stowed" if key.ends_with("/stowed") else slot
			seen[item_target] = key
			var fallback: String = model.get_meta("fit_fallback", "")
			if fallback != key and not fallback.is_empty():
				fallbacks[item_target] = fallback
	seen["body"] = avatar.fit_profile + "/body"
	var text := JSON.stringify([seen, fallbacks])
	if text != keys_seen:
		keys_seen = text
		keys = seen
		key_fallbacks = fallbacks
		_post({"type": "hero-remote-fitting-keys", "keys": seen, "fallbacks": fallbacks})


func _read(name: String) -> String:
	if not OS.has_feature("web"):
		return ""
	var raw: Variant = JavaScriptBridge.eval("window.parent.%s || ''" % name)
	return raw if raw is String else ""


func _post(message: Dictionary) -> void:
	if OS.has_feature("web"):
		JavaScriptBridge.eval("window.parent.postMessage(%s, window.location.origin)" % JSON.stringify(message))
