extends Node3D

const HeroAvatar = preload("res://assets/hero_avatar.gd")
const EquipmentVisual = preload("res://equipment_visuals.gd")
const EquipmentFit = preload("res://equipment_fit.gd")
const GUILD_HALL = preload("res://assets/profile/guild-hall.webp")
const STONE_TERRACE = preload("res://assets/profile/stone-terrace.webp")
const MIN_FRAME_HEIGHT := 2.35

var avatar := HeroAvatar.new()
var camera := Camera3D.new()
var last_request := ""
var target_angle := -0.30
var still := false
var request_revision := -1
var ready_revision := -2
var ready_sent := false
var request_property: String


func _init(property := "heroRemoteEquipment") -> void:
	request_property = property


func _ready() -> void:
	var backdrop := STONE_TERRACE
	if OS.has_feature("web"):
		EquipmentFit.load_saved()
		var panel: Variant = JavaScriptBridge.eval("location.search")
		if panel == "?honor":
			request_property = "heroRemoteHonor"
		if panel in ["?honor", "?party"]:
			backdrop = GUILD_HALL
	else:
		set_process(false)
	var backdrop_layer := CanvasLayer.new()
	backdrop_layer.layer = -1
	add_child(backdrop_layer)
	var plate := TextureRect.new()
	plate.texture = backdrop
	plate.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	plate.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
	plate.mouse_filter = Control.MOUSE_FILTER_IGNORE
	backdrop_layer.add_child(plate)
	plate.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	var lighting := WorldEnvironment.new()
	var environment := Environment.new()
	environment.background_mode = Environment.BG_CANVAS
	environment.background_canvas_max_layer = -1
	environment.background_color = Color("#30271c")
	environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	environment.ambient_light_color = Color("#f1e4d3")
	environment.ambient_light_energy = 0.60
	lighting.environment = environment
	add_child(lighting)
	var key := DirectionalLight3D.new()
	key.rotation_degrees = Vector3(-30, 26, 0)
	key.light_color = Color("#fff0d8")
	key.light_energy = 1.05
	add_child(key)
	var rim := DirectionalLight3D.new()
	rim.rotation_degrees = Vector3(-30, 155, 0)
	rim.light_color = Color("#cad9ff")
	rim.light_energy = 0.47
	add_child(rim)

	avatar.hide()
	avatar.rotation.y = target_angle
	add_child(avatar)
	camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	camera.size = MIN_FRAME_HEIGHT
	camera.position = Vector3(0, 1.40, 4.5)
	add_child(camera)
	camera.look_at(Vector3(0, .94, 0))
	camera.make_current()


func _process(delta: float) -> void:
	var raw: Variant = JavaScriptBridge.eval("window.parent.%s || ''" % request_property)
	if raw is not String or raw.is_empty():
		avatar.hide()
		return
	if raw != last_request:
		var request: Variant = JSON.parse_string(raw)
		if request is not Dictionary:
			return
		last_request = raw
		request_revision = int(request.get("revision", -1))
		apply_look(request)
	if advance_preview(delta) and ready_revision != request_revision:
		ready_revision = request_revision
		_notify_ready.call_deferred(request_revision)


func advance_preview(delta: float) -> bool:
	if avatar.fit_profile.is_empty():
		return false
	avatar.show()
	var blend := 1.0 if still else 1.0 - exp(-delta * 15.0)
	avatar.rotation.y = lerp_angle(avatar.rotation.y, target_angle, blend)
	avatar.animate(0.0 if still else delta, 0.0, 0.0, "idle", 1.0)
	_frame_equipment(blend)
	return true


func apply_look(request: Dictionary) -> void:
	EquipmentVisual.set_less_motion(bool(request.get("less_motion", false)))
	avatar.configure(request.get("gender", "male"), request.get("equipment", {}),
		request.get("details", {}), false, request.get("appearance", {}))
	target_angle = float(request.get("angle", -0.30))
	still = bool(request.get("still", false))


func _frame_equipment(blend: float) -> void:
	var frame := get_viewport().get_visible_rect().size
	var aspect := frame.x / maxf(frame.y, 1.0)
	var left := -.45
	var right := .45
	var up := camera.global_basis.y
	var bottom := -0.05
	var top := 2.12
	for slot in ["main_hand", "off_hand", "head", "back"]:
		var item: Node3D = avatar.generated.get(slot)
		if not item or not item.visible:
			continue
		for child in item.find_children("*", "MeshInstance3D", true, false):
			var mesh := child as MeshInstance3D
			if mesh.has_meta("rarity_effect"):
				continue
			var bounds := mesh.global_transform * mesh.get_aabb()
			left = minf(left, bounds.position.x)
			right = maxf(right, bounds.end.x)
			var center_height := bounds.get_center().dot(up)
			var half_height := bounds.size.dot(up.abs()) * .5
			bottom = minf(bottom, center_height - half_height)
			top = maxf(top, center_height + half_height)
	var center := Vector3.RIGHT * ((left + right) * .5)
	center += up * ((top + bottom) * .5 - .94 * up.y)
	var size := maxf(MIN_FRAME_HEIGHT, maxf(top - bottom + .20, (right - left + .18) / maxf(aspect, .01)))
	camera.position = camera.position.lerp(Vector3(0, 1.40, 4.5) + center, blend)
	camera.size = lerpf(camera.size, size, blend)


func _notify_ready(revision: int) -> void:
	await RenderingServer.frame_post_draw
	var message: Variant = "hero-remote-equipment-ready"
	if revision >= 0:
		message = {"type": "hero-remote-honor-ready", "revision": revision}
	JavaScriptBridge.eval("window.parent.postMessage(%s, window.location.origin)" % JSON.stringify(message))
