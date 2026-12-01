extends Node3D

const CatalogHero = preload("res://assets/catalog_hero.gd")
const HeroAvatar = preload("res://assets/hero_avatar.gd")
const START_ANGLE := -0.32
const BODY_CENTER := 0.94
const BODY_SIZE := 2.36
const FACE_CENTER := 1.61
const FACE_SIZE := 0.78
const HEROINE_FACE_CENTER := 1.69
const HEROINE_FACE_SIZE := 0.55

var avatar := HeroAvatar.new()
var catalog := CatalogHero.new()
var camera := Camera3D.new()
var environment := Environment.new()
var key := DirectionalLight3D.new()
var rim := OmniLight3D.new()
var last_request := ""
var last_appearance := {}
var target_angle := START_ANGLE
var target_center := BODY_CENTER
var target_size := BODY_SIZE
var camera_center := BODY_CENTER
var camera_lift := 0.48
var target_lift := 0.48
var still := false
var face_closeup := false
var portrait_revision := -1
var portrait_view: SubViewport
var portrait_model: CatalogHero


func _ready() -> void:
	var lighting := WorldEnvironment.new()
	environment.background_mode = Environment.BG_COLOR
	environment.background_color = Color("#241c17")
	environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	lighting.environment = environment
	add_child(lighting)

	key.rotation_degrees = Vector3(-34, -22, 0)
	key.shadow_enabled = true
	add_child(key)
	rim.position = Vector3(1.2, 2.3, -1.4)
	rim.omni_range = 4.0
	add_child(rim)
	_light_avatar(false)

	_backdrop()
	_disc(0.87, 0.15, -0.09, Color("#594537"))
	_disc(0.88, 0.026, -0.086, Color("#8d6337"))
	_disc(0.83, 0.04, -0.023, Color("#725542"))

	add_child(avatar)
	add_child(catalog)
	catalog.hide()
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
	camera.position = Vector3(0, center + camera_lift, 4.3)
	camera.look_at(Vector3(0, center, 0))


func _light_avatar(female: bool) -> void:
	environment.ambient_light_color = Color("#e9dcd3") if female else Color("#d8bd9d")
	environment.ambient_light_energy = 0.57 if female else 0.56
	key.light_color = Color("#fff1e4") if female else Color("#ffe2ba")
	key.light_energy = 0.56 if female else 0.74
	key.shadow_enabled = not female
	rim.light_color = Color("#efc2ab") if female else Color("#f3ae60")
	rim.light_energy = 0.70 if female else 1.40


func _process(delta: float) -> void:
	var raw: Variant = JavaScriptBridge.eval("window.parent.heroRemoteCreator || ''")
	if raw is String and not raw.is_empty() and raw != last_request:
		last_request = raw
		var request: Variant = JSON.parse_string(raw)
		if request is Dictionary:
			_update_preview(request)

	var blend := 1.0 if still else 1.0 - exp(-delta * 12.0)
	avatar.rotation.y = lerp_angle(avatar.rotation.y, target_angle, blend)
	catalog.rotation.y = avatar.rotation.y
	camera.size = lerpf(camera.size, target_size, blend)
	camera_center = lerpf(camera_center, target_center, blend)
	camera_lift = lerpf(camera_lift, target_lift, blend)
	_aim(camera_center)

	if catalog.visible:
		catalog.play_idle(still)
		catalog.animate_face(0.0 if still else delta, false, "", false, face_closeup)
		return
	if avatar.fit_profile.is_empty():
		return
	avatar.animate(0.0 if still else delta, 0, 0, "idle", 1)


func _update_preview(request: Dictionary) -> void:
	var appearance: Dictionary = request.appearance
	var profile := str(request.get("gender", "male"))
	var female := profile == "female"
	var use_catalog: bool = appearance.get("model") == "catalog" and CatalogHero.available(profile)
	var current := catalog.fitted_profile if use_catalog else avatar.fit_profile
	if profile != current:
		_light_avatar(female)
	if appearance != last_appearance or profile != current:
		last_appearance = appearance
		if use_catalog:
			catalog.configure(profile, appearance)
		else:
			var gear := {"outfit": "starter_outfit", "main_hand": null, "off_hand": null}
			avatar.configure(profile, gear, {}, false, appearance)
	catalog.visible = use_catalog
	avatar.visible = not use_catalog

	var revision := int(request.get("portraitRevision", -1))
	if use_catalog and revision >= 0 and revision != portrait_revision:
		portrait_revision = revision
		_publish_portrait.call_deferred(revision)
	still = bool(request.still)
	target_angle = float(request.angle)
	var face := bool(request.close)
	face_closeup = face
	var stature := 1.0 if use_catalog else avatar.body.scale.y
	var face_center := 1.73 if use_catalog else (HEROINE_FACE_CENTER if female else FACE_CENTER)
	var face_size := 0.94 if use_catalog else (HEROINE_FACE_SIZE if female else FACE_SIZE)
	target_center = (face_center if face else BODY_CENTER) * stature
	target_size = (face_size if face else BODY_SIZE) * stature
	target_lift = (0.09 if face else 0.20) if female else 0.48


func _publish_portrait(revision: int) -> void:
	if not OS.has_feature("web") or revision != portrait_revision or not catalog.visible:
		return
	if not portrait_view:
		portrait_view = SubViewport.new()
		portrait_view.size = Vector2i(144, 144)
		portrait_view.own_world_3d = true
		portrait_view.render_target_update_mode = SubViewport.UPDATE_DISABLED
		add_child(portrait_view)
		var lighting := WorldEnvironment.new()
		lighting.environment = environment
		portrait_view.add_child(lighting)
		portrait_view.add_child(key.duplicate())
		portrait_view.add_child(rim.duplicate())
		portrait_model = CatalogHero.new()
		portrait_view.add_child(portrait_model)
		var lens := Camera3D.new()
		lens.projection = Camera3D.PROJECTION_ORTHOGONAL
		lens.size = .72
		lens.position = Vector3(0, 1.68, 3.5)
		portrait_view.add_child(lens)
		lens.look_at(Vector3(0, 1.71, 0))
		lens.make_current()

	portrait_model.configure(catalog.fitted_profile, last_appearance)
	portrait_model.rotation.y = -.27
	portrait_model.play_idle(true)
	portrait_model.animation.advance(0)
	portrait_view.render_target_update_mode = SubViewport.UPDATE_ONCE
	await RenderingServer.frame_post_draw
	if revision != portrait_revision:
		return
	var image := portrait_view.get_texture().get_image()
	if image.is_empty():
		return
	var foreground := image.get_pixel(72, 72)
	var background := image.get_pixel(4, 4)
	if Vector3(foreground.r - background.r, foreground.g - background.g, foreground.b - background.b).length() < .07:
		return
	var message := {
		"type": "hero-remote-creator-portrait",
		"revision": revision,
		"image": "data:image/png;base64," + Marshalls.raw_to_base64(image.save_png_to_buffer()),
	}
	JavaScriptBridge.eval("window.parent.postMessage(%s, window.location.origin)" % JSON.stringify(message))
