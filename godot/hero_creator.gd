extends Node3D

const HeroAvatar = preload("res://assets/hero_avatar.gd")
const START_ANGLE := -0.32
const BODY_CENTER := 0.94
const BODY_SIZE := 2.36
const FACE_CENTER := 1.61
const FACE_SIZE := 0.78

var avatar := HeroAvatar.new()
var camera := Camera3D.new()
var last_request := ""
var last_appearance := {}
var target_angle := START_ANGLE
var target_center := BODY_CENTER
var target_size := BODY_SIZE
var still := false


func _ready() -> void:
	var lighting := WorldEnvironment.new()
	var environment := Environment.new()
	environment.background_mode = Environment.BG_COLOR
	environment.background_color = Color("#241c17")
	environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	environment.ambient_light_color = Color("#d8bd9d")
	environment.ambient_light_energy = 0.56
	lighting.environment = environment
	add_child(lighting)

	var key := DirectionalLight3D.new()
	key.rotation_degrees = Vector3(-34, -22, 0)
	key.light_color = Color("#ffe2ba")
	key.light_energy = 0.74
	key.shadow_enabled = true
	add_child(key)
	var rim := OmniLight3D.new()
	rim.position = Vector3(1.2, 2.3, -1.4)
	rim.light_color = Color("#f3ae60")
	rim.light_energy = 1.4
	rim.omni_range = 4.0
	add_child(rim)

	_backdrop()
	_disc(0.87, 0.15, -0.09, Color("#594537"))
	_disc(0.88, 0.026, -0.086, Color("#8d6337"))
	_disc(0.83, 0.04, -0.023, Color("#725542"))

	add_child(avatar)
	avatar.rotation.y = target_angle
	camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	camera.size = BODY_SIZE
	add_child(camera)
	_aim(BODY_CENTER)
	camera.make_current()
	JavaScriptBridge.eval("window.parent.postMessage('hero-remote-creator-ready', window.location.origin)")


func _backdrop() -> void:
	var panel := MeshInstance3D.new()
	var quad := QuadMesh.new()
	quad.size = Vector2(9.0, 3.8)
	var shader := Shader.new()
	shader.code = """
		shader_type spatial;
		render_mode unshaded;
		void fragment() {
			vec2 offset = (UV - vec2(0.5, 0.62)) * vec2(3.9, 1.5);
			float light = 1.0 - smoothstep(0.0, 0.74, length(offset));
			ALBEDO = mix(vec3(0.141, 0.11, 0.09), vec3(0.36, 0.243, 0.157), light);
		}
	"""
	var material := ShaderMaterial.new()
	material.shader = shader
	panel.mesh = quad
	panel.material_override = material
	panel.position = Vector3(0, 1.0, -3.0)
	panel.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(panel)


func _disc(radius: float, height: float, y: float, color: Color) -> void:
	var shape := CylinderMesh.new()
	shape.top_radius = radius
	shape.bottom_radius = radius
	shape.height = height
	shape.radial_segments = 64
	var surface := StandardMaterial3D.new()
	surface.albedo_color = color
	surface.roughness = 0.92
	var model := MeshInstance3D.new()
	model.mesh = shape
	model.material_override = surface
	model.position.y = y
	add_child(model)


func _aim(center: float) -> void:
	camera.position = Vector3(0, center + 0.48, 4.3)
	camera.look_at(Vector3(0, center, 0))


func _process(delta: float) -> void:
	var raw: Variant = JavaScriptBridge.eval("window.parent.heroRemoteCreator || ''")
	if raw is String and not raw.is_empty() and raw != last_request:
		last_request = raw
		var request: Variant = JSON.parse_string(raw)
		if request is Dictionary:
			_update_preview(request)

	var blend := 1.0 if still else 1.0 - exp(-delta * 12.0)
	avatar.rotation.y = lerp_angle(avatar.rotation.y, target_angle, blend)
	camera.size = lerpf(camera.size, target_size, blend)
	_aim(lerpf(camera.position.y - 0.48, target_center, blend))

	if avatar.fit_profile.is_empty():
		return
	avatar.animate(0.0 if still else delta, 0, 0, "idle", 1)


func _update_preview(request: Dictionary) -> void:
	var appearance: Dictionary = request.appearance
	if appearance != last_appearance or avatar.fit_profile.is_empty():
		last_appearance = appearance
		var gear := {"outfit": "starter_outfit", "main_hand": null, "off_hand": null}
		avatar.configure("male", gear, {}, false, appearance)

	still = bool(request.still)
	target_angle = float(request.angle)
	var face := bool(request.close)
	var stature: float = avatar.body.scale.y
	target_center = (FACE_CENTER if face else BODY_CENTER) * stature
	target_size = (FACE_SIZE if face else BODY_SIZE) * stature
