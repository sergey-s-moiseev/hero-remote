extends Node3D

const CatalogHero = preload("res://assets/catalog_hero.gd")
const HeroAvatar = preload("res://assets/hero_avatar.gd")
const COTTAGE := preload("res://assets/village/cottage-teal.glb")
const RED_COTTAGE := preload("res://assets/village/cottage-red.glb")
const WELL := preload("res://assets/village/square-well.glb")
const TREE := preload("res://assets/village/tree.glb")
const BARREL := preload("res://assets/village/barrel.glb")
const PAVING := preload("res://assets/environment/paving-grain.png")
const PINE := preload("res://assets/environment/pine.glb")
const START_ANGLE := -0.32
const BODY_CENTER := 0.94
const BODY_SIZE := 2.36
const FACE_CENTER := 1.61
const FACE_SIZE := 0.78
const HEROINE_FACE_CENTER := 1.69
const HEROINE_FACE_SIZE := 0.55

var avatar := HeroAvatar.new()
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
var frame_height := BODY_SIZE
var camera_pitch := 0.13
var target_pitch := 0.13
var still := false
var close_up := false
var look_around_in := 0.6
var portrait_revision := -1
var portrait_view: SubViewport
var portrait_model: CatalogHero


func _ready() -> void:
	HeroAvatar.ANIMATION = "mixamo"
	var lighting := WorldEnvironment.new()
	environment.background_mode = Environment.BG_SKY
	var sky_material := ProceduralSkyMaterial.new()
	sky_material.sky_top_color = Color("#6d949b")
	sky_material.sky_horizon_color = Color("#aeb5a3")
	sky_material.ground_horizon_color = sky_material.sky_horizon_color
	sky_material.ground_bottom_color = sky_material.sky_horizon_color
	environment.sky = Sky.new()
	environment.sky.sky_material = sky_material
	environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	environment.fog_enabled = true
	environment.fog_mode = Environment.FOG_MODE_DEPTH
	environment.fog_light_color = sky_material.sky_horizon_color
	environment.fog_depth_begin = 8.0
	environment.fog_depth_end = 34.0
	lighting.environment = environment
	add_child(lighting)

	key.rotation_degrees = Vector3(-34, -22, 0)
	key.shadow_enabled = true
	add_child(key)
	rim.position = Vector3(1.2, 2.3, -1.4)
	rim.omni_range = 4.0
	add_child(rim)
	_light_avatar(false)

	_build_square()

	add_child(avatar)
	avatar.motion_frozen = true
	avatar.rotation.y = target_angle
	camera.projection = Camera3D.PROJECTION_PERSPECTIVE
	camera.keep_aspect = Camera3D.KEEP_HEIGHT
	camera.fov = 34.0
	add_child(camera)
	_aim(BODY_CENTER)
	camera.make_current()
	if OS.has_feature("web"):
		await RenderingServer.frame_post_draw
		JavaScriptBridge.eval("window.parent.postMessage('hero-remote-creator-ready', window.location.origin)")


func _build_square() -> void:
	var floor := MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = Vector2(65, 65)
	var material := StandardMaterial3D.new()
	material.albedo_texture = PAVING
	material.albedo_color = Color("#777166")
	material.uv1_scale = Vector3(38, 38, 1)
	material.roughness = 0.96
	floor.mesh = plane
	floor.material_override = material
	floor.position = Vector3(0, -0.025, -4)
	add_child(floor)

	_place(COTTAGE, Vector3(-3.6, 0, -6.8), -0.27, 2.6)
	_place(WELL, Vector3(2.35, 0, -3.65), 0.45, 0.73)
	_place(TREE, Vector3(4.0, 0, -6.8), -0.29, 1.8)
	_place(TREE, Vector3(-2.0, 0, -11.0), 0.7, 1.4)
	_place(BARREL, Vector3(-1.85, 0, -2.75), 0.37, 0.75)
	_place(RED_COTTAGE, Vector3(1.8, 0, -12.8), .35, 2.6)
	_place(PINE, Vector3(-6.4, 0, -15.0), .1, 1.4)
	_place(PINE, Vector3(-3.7, 0, -18.5), .8, 1.1)
	_place(PINE, Vector3(5.3, 0, -15.6), .3, 1.2)
	_place(PINE, Vector3(2.6, 0, -21.5), .0, 1.4)


func _place(model: PackedScene, at: Vector3, yaw: float, factor: float) -> void:
	var prop := model.instantiate() as Node3D
	prop.position = at
	prop.rotation.y = yaw
	prop.scale *= factor
	add_child(prop)


func _aim(center: float) -> void:
	var distance := frame_height * 0.5 / tan(deg_to_rad(camera.fov * 0.5))
	camera.position = Vector3(0, center + camera_pitch * distance, distance)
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
	var raw: Variant = JavaScriptBridge.eval("window.parent.heroRemoteCreator || ''") if OS.has_feature("web") else ""
	if raw is String and not raw.is_empty() and raw != last_request:
		last_request = raw
		var request: Variant = JSON.parse_string(raw)
		if request is Dictionary:
			_update_preview(request)

	var blend := 1.0 if still else 1.0 - exp(-delta * 12.0)
	avatar.rotation.y = lerp_angle(avatar.rotation.y, target_angle, blend)
	frame_height = lerpf(frame_height, target_size, blend)
	camera_center = lerpf(camera_center, target_center, blend)
	camera_pitch = lerpf(camera_pitch, target_pitch, blend)
	_aim(camera_center)

	if avatar.fit_profile.is_empty():
		return
	avatar.animate(0.0 if still else delta, 0, 0, "idle", 1)
	if not still and not close_up:
		look_around_in -= delta
		if look_around_in <= 0.0:
			avatar.play_presentation_clip(&"look_around")
			look_around_in = 9.0


func _update_preview(request: Dictionary) -> void:
	var appearance: Dictionary = request.appearance
	var profile := str(request.get("gender", "male"))
	var female := profile == "female"
	var use_catalog: bool = appearance.get("model") == "catalog" and CatalogHero.available(profile)
	var current := avatar.fit_profile
	if profile != current:
		_light_avatar(female)
		look_around_in = 0.6
	if appearance != last_appearance or profile != current:
		last_appearance = appearance
		var gear := {"outfit": "starter_outfit", "main_hand": null, "off_hand": null}
		avatar.configure(profile, gear, {}, false, appearance)

	var revision := int(request.get("portraitRevision", -1))
	if use_catalog and revision >= 0 and revision != portrait_revision:
		portrait_revision = revision
		_publish_portrait.call_deferred(revision)
	still = bool(request.still)
	avatar.motion_frozen = still
	target_angle = float(request.angle)
	var face := bool(request.close)
	if face != close_up:
		avatar.set_activity("idle", {"idle_variations": not face})
		if face:
			avatar.clear_presentation_clip()
	close_up = face
	var stature := 1.0 if use_catalog else avatar.body.scale.y
	var face_center := 1.62 if use_catalog else (HEROINE_FACE_CENTER if female else FACE_CENTER)
	var face_size := 0.94 if use_catalog else (HEROINE_FACE_SIZE if female else FACE_SIZE)
	target_center = (face_center if face else BODY_CENTER) * stature
	target_size = (face_size if face else BODY_SIZE) * stature
	target_pitch = 0.035 if face else 0.13


func _publish_portrait(revision: int) -> void:
	if not OS.has_feature("web") or revision != portrait_revision or last_appearance.get("model") != "catalog":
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

	portrait_model.configure(avatar.fit_profile, last_appearance)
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
