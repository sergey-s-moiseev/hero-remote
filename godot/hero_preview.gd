extends SubViewport

const HeroAvatar = preload("res://assets/hero_avatar.gd")

var avatar := HeroAvatar.new()
var last_request := ""
var drawing := false


func _ready() -> void:
	size = Vector2i(300, 320)
	own_world_3d = true
	transparent_bg = true
	render_target_update_mode = SubViewport.UPDATE_DISABLED
	msaa_3d = Viewport.MSAA_2X

	var lighting := WorldEnvironment.new()
	var environment := Environment.new()
	environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	environment.ambient_light_color = Color("#fff4db")
	environment.ambient_light_energy = 0.66
	lighting.environment = environment
	add_child(lighting)
	var light := DirectionalLight3D.new()
	light.rotation_degrees = Vector3(-38, 25, 0)
	light.light_color = Color("#fff2dd")
	light.light_energy = 0.9
	add_child(light)
	var camera := Camera3D.new()
	camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	camera.size = 2.12
	add_child(camera)
	camera.position = Vector3(-0.36, 1.27, 4)
	camera.look_at(Vector3(0, 0.88, 0))
	camera.make_current()
	add_child(avatar)
	avatar.rotation.y = 0.22


func _process(_delta: float) -> void:
	if drawing:
		return
	var raw: Variant = JavaScriptBridge.eval("window.parent.heroRemoteEquipmentPreview || ''")
	if raw is not String or raw.is_empty() or raw == last_request:
		return
	var request: Variant = JSON.parse_string(raw)
	if request is not Dictionary:
		return
	last_request = raw
	avatar.configure(str(request.get("gender", "male")), request.get("equipment", {}), request.get("details", {}))
	avatar.pose_for_preview()
	drawing = true
	render_target_update_mode = SubViewport.UPDATE_ONCE
	await RenderingServer.frame_post_draw
	drawing = false
	var image := get_texture().get_image()
	if image == null or image.is_empty():
		return
	var message := JSON.stringify({
		"type": "hero-remote-equipment-preview",
		"request": last_request,
		"image": "data:image/png;base64," + Marshalls.raw_to_base64(image.save_png_to_buffer()),
	})
	JavaScriptBridge.eval("window.parent.postMessage(%s, window.location.origin)" % message)
