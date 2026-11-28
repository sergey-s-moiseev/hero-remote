extends Node3D

const HeroAvatar = preload("res://assets/hero_avatar.gd")

var avatar := HeroAvatar.new()
var camera := Camera3D.new()
var last_request := ""
var target_angle := -0.30
var still := false
var ready_sent := false


func _ready() -> void:
	var lighting := WorldEnvironment.new()
	var environment := Environment.new()
	environment.background_mode = Environment.BG_COLOR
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
	camera.position = Vector3(0, 1.40, 4.5)
	add_child(camera)
	camera.look_at(Vector3(0, .94, 0))
	camera.make_current()


func _process(delta: float) -> void:
	var raw: Variant = JavaScriptBridge.eval("window.parent.heroRemoteEquipment || ''")
	if raw is not String or raw.is_empty():
		avatar.hide()
		return
	if raw != last_request:
		var request: Variant = JSON.parse_string(raw)
		if request is not Dictionary:
			return
		last_request = raw
		apply_look(request)
	if avatar.fit_profile.is_empty():
		return
	avatar.show()
	var frame := get_viewport().get_visible_rect().size
	var aspect := frame.x / maxf(frame.y, 1.0)
	camera.size = maxf(2.13, 1.05 / maxf(aspect, 0.01))
	var blend := 1.0 if still else 1.0 - exp(-delta * 15.0)
	avatar.rotation.y = lerp_angle(avatar.rotation.y, target_angle, blend)
	avatar.animate(0.0 if still else delta, 0.0, 0.0, "idle", 1.0)
	if not ready_sent:
		ready_sent = true
		_notify_ready.call_deferred()


func apply_look(request: Dictionary) -> void:
	avatar.configure(request.get("gender", "male"), request.get("equipment", {}),
		request.get("details", {}), false, request.get("appearance", {}))
	target_angle = float(request.get("angle", -0.30))
	still = bool(request.get("still", false))


func _notify_ready() -> void:
	await RenderingServer.frame_post_draw
	JavaScriptBridge.eval("window.parent.postMessage('hero-remote-equipment-ready', window.location.origin)")
