extends SubViewport

const HeroAvatar = preload("res://assets/hero_avatar.gd")

var avatar := HeroAvatar.new()
var camera := Camera3D.new()
var last_request := ""
var last_target := ""
var drawing := false
var make_actor: Callable


func _init(actor_factory: Callable) -> void:
	make_actor = actor_factory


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
	camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	camera.size = 2.48
	add_child(camera)
	camera.make_current()
	add_child(avatar)
	avatar.rotation.y = 0.22


func _process(_delta: float) -> void:
	if drawing:
		return
	var raw: Variant = JavaScriptBridge.eval("window.parent.heroRemoteEquipmentPreview || ''")
	if raw is String and not raw.is_empty() and raw != last_request:
		var request: Variant = JSON.parse_string(raw)
		if request is Dictionary:
			last_request = raw
			_draw_hero(request)
		return
	var target: Variant = JavaScriptBridge.eval("window.parent.heroRemoteTargetPreview || ''")
	if target is String and not target.is_empty() and target != last_target:
		last_target = target
		_draw_target(target)


func _draw_hero(request: Dictionary) -> void:
	avatar.show()
	camera.size = 2.48
	camera.position = Vector3(-0.36, 1.27, 4)
	camera.look_at(Vector3(0, 1.13, 0))
	avatar.configure(str(request.get("gender", "male")), request.get("equipment", {}),
		request.get("details", {}), false, request.get("appearance", {}))
	avatar.pose_for_preview()
	drawing = true
	render_target_update_mode = SubViewport.UPDATE_ONCE
	await RenderingServer.frame_post_draw
	drawing = false
	var image := get_texture().get_image()
	if image == null or image.is_empty():
		return
	var head := avatar.body.find_child("HeadRig", true, false) as Node3D
	var center := Vector2i(camera.unproject_position(head.to_global(Vector3(0, 1.65, 0))))
	var crop_size := Vector2i(106, 106)
	var origin := (center - crop_size / 2).clamp(Vector2i.ZERO, size - crop_size)
	var portrait := image.get_region(Rect2i(origin, crop_size))
	var message := JSON.stringify({
		"type": "hero-remote-equipment-preview",
		"request": last_request,
		"image": "data:image/png;base64," + Marshalls.raw_to_base64(image.save_png_to_buffer()),
		"portrait": "data:image/png;base64," + Marshalls.raw_to_base64(portrait.save_png_to_buffer()),
	})
	JavaScriptBridge.eval("window.parent.postMessage(%s, window.location.origin)" % message)


func _draw_target(kind: String) -> void:
	var model: Node3D = make_actor.call(kind)
	if model == null:
		return
	avatar.hide()
	add_child(model)
	model.rotation.y = 0.28
	var bounds := AABB()
	for child in model.find_children("*", "MeshInstance3D", true, false):
		var part := child as MeshInstance3D
		var box := part.global_transform * part.get_aabb()
		bounds = box if not bounds.has_volume() else bounds.merge(box)
	var center := bounds.get_center()
	camera.size = maxf(0.8, maxf(bounds.size.x, maxf(bounds.size.y, bounds.size.z)) * 1.22)
	camera.position = center + Vector3(-0.40, 1.40, 4.1)
	camera.look_at(center)
	drawing = true
	render_target_update_mode = SubViewport.UPDATE_ONCE
	await RenderingServer.frame_post_draw
	drawing = false
	model.hide()
	model.queue_free()
	var image := get_texture().get_image()
	if image == null or image.is_empty():
		return
	var portrait := image.get_region(Rect2i(0, 10, 300, 300))
	portrait.resize(104, 104, Image.INTERPOLATE_LANCZOS)
	var message := JSON.stringify({
		"type": "hero-remote-target-preview",
		"target": kind,
		"image": "data:image/png;base64," + Marshalls.raw_to_base64(portrait.save_png_to_buffer()),
	})
	JavaScriptBridge.eval("window.parent.postMessage(%s, window.location.origin)" % message)
